"""Local stand-in for the TMS, built from the published endpoint list. Response shapes copied from a sandbox probe.
MOCK_FAIL_RATE: 500 before anything happens. MOCK_LOSE_RATE: apply the write, then return 500."""
import json, os, random, re, time, uuid
from fastapi import Body, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

SAMPLE = {"ndr_id": "NDR1", "awb": "DLVTEST1", "brand": "Plum", "reason_code": "CUSTOMER_NOT_REACHABLE", "courier_remark": "no answer",
          "attempt_no": 1, "payment_mode": "COD", "cod_amount": 499,
          "customer": {"name": "Asha Rao", "phone": "9000000001", "preferred_language": None},
          "address": {"line1": "1, MG Road", "city": "Pune", "pincode": "411001"}}


def create_mock(events=None, fail=None, lose=None, limit=30):
    fail = float(os.getenv("MOCK_FAIL_RATE", "0.1")) if fail is None else fail
    lose = float(os.getenv("MOCK_LOSE_RATE", "0.1")) if lose is None else lose
    if events is None:
        path = os.getenv("MOCK_EVENTS", "data/ndr_events.jsonl")
        events = [json.loads(x) for x in open(path)] if os.path.exists(path) else [SAMPLE]
    app = FastAPI()
    app.state.events = {e["awb"]: e for e in events}
    app.state.writes, app.state.idem, app.state.hits = [], {}, {}

    @app.middleware("http")
    async def flaky(request: Request, call_next):
        if request.url.path.startswith("/v1/sandbox"):
            return await call_next(request)
        key = request.headers.get("authorization", "")
        if not key:
            return JSONResponse({"error": "unauthorized"}, 401)
        now = time.monotonic()
        hits = app.state.hits[key] = [t for t in app.state.hits.get(key, []) if now - t < 60] + [now]
        if len(hits) > limit:
            return JSONResponse({"error": "rate limited"}, 429, {"Retry-After": "2"})
        if random.random() < fail:
            return JSONResponse({"error": "boom"}, 500)
        response = await call_next(request)
        if request.method == "POST" and response.status_code < 300 and random.random() < lose:
            return JSONResponse({"error": "response lost"}, 500)
        return response

    @app.post("/v1/sandbox/tenants")
    def tenant():
        return {"api_key": uuid.uuid4().hex}

    @app.get("/v1/ndr")
    def ndr(page: int = 1, per_page: int = 50, awb: str = "", status: str = "open"):
        rows = [app.state.events[awb]] if awb in app.state.events else [] if awb else list(app.state.events.values())
        chunk = rows[(page - 1) * per_page: page * per_page]
        return {"data": chunk, "next_page": page + 1 if page * per_page < len(rows) else None}

    def state(awb):
        done = [w for w in app.state.writes if w["awb"] == awb]
        booked = [w["body"] for w in done if w["action"] == "reattempt"]
        return {"awb": awb, "status": "REATTEMPT_SCHEDULED" if booked else "NDR",
                "next_attempt": {k: booked[-1][k] for k in ("date", "slot")} if booked else None,
                "opted_out": any(w["action"] == "opt-out" for w in done), "payment_link": None, "timeline": done}

    def serviceable(pin):
        return bool(re.fullmatch(r"[1-8]\d{5}", pin)) and not pin.startswith("99")

    @app.get("/v1/shipments/{awb}")
    def shipment(awb: str):
        return state(awb)

    @app.get("/v1/pincodes/{pin}")
    def pincode(pin: str):
        return {"pincode": pin, "valid": bool(re.fullmatch(r"\d{6}", pin)), "serviceable": serviceable(pin)}

    @app.post("/v1/shipments/{awb}/{action}")
    def write(awb: str, action: str, body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        if awb not in app.state.events:
            raise HTTPException(404)
        if idempotency_key and idempotency_key in app.state.idem:
            return app.state.idem[idempotency_key]
        if action == "address" and not serviceable(body.get("pincode", "")):
            return JSONResponse({"error": {"code": "NOT_SERVICEABLE", "message": "We do not deliver to this pincode"}}, 422)
        app.state.writes.append({"awb": awb, "action": action, "body": body})
        res = state(awb)
        if idempotency_key:
            app.state.idem[idempotency_key] = res
        return res

    return app


app = create_mock()
