import base64, json, logging, os, secrets, threading, time
from fastapi import Body, Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel
from . import pii
from .agent import Agent, tenant_of
from .db import DB
from .tms import TMSError, TMSUnavailable

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
for h in logging.getLogger().handlers:
    h.addFilter(pii.MaskingFilter())
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("app")
STATIC = os.path.join(os.path.dirname(__file__), "static")


class Start(BaseModel):
    awb: str
    tms_api_key: str


class Text(BaseModel):
    text: str


def ops_auth(request: Request):
    password = os.getenv("OPS_PASSWORD")
    if not password:
        raise HTTPException(503, "Set OPS_PASSWORD to enable the ops console")
    try:
        given = base64.b64decode(request.headers.get("authorization", "")[6:]).decode().split(":", 1)[1]
    except Exception:
        given = ""
    if not secrets.compare_digest(given.encode(), password.encode()):
        raise HTTPException(401, "login required", {"WWW-Authenticate": "Basic realm=ops"})


def background(agent, stop):
    key = os.getenv("TMS_API_KEY")
    last_poll = 0.0
    while not stop.wait(10):
        try:
            agent.retry_pending()
            agent.remind(float(os.getenv("REMINDER_AFTER_MIN", "30")) * 60)
            if key and os.getenv("ENABLE_POLLER") == "1" and time.time() - last_poll > float(os.getenv("POLL_SECONDS", "300")):
                last_poll, started = time.time(), 0
                for ndr in agent.client(tenant_of(key), key).iter_ndr():
                    if not agent.db.one("SELECT 1 x FROM conversations WHERE tenant=? AND ndr_id=?", tenant_of(key), ndr["ndr_id"]):
                        agent.start(key, ndr=ndr)
                        started += 1
                    if started >= int(os.getenv("MAX_STARTS_PER_POLL", "100")):
                        break
        except Exception as e:
            log.warning("background task failed: %s %s", type(e).__name__, e)


def create_app(agent=None):
    agent = agent or Agent(DB())
    stop = threading.Event()

    async def lifespan(app):
        t = threading.Thread(target=background, args=(agent, stop), daemon=True)
        t.start()
        yield
        stop.set()

    app = FastAPI(title="Dellivery NDR Rescue", lifespan=lifespan)
    app.state.agent = agent
    db = agent.db

    def guard(fn):
        try:
            return fn()
        except KeyError:
            raise HTTPException(404, "not found")
        except TMSError as e:
            raise HTTPException(502, f"TMS rejected the request ({e.status})")
        except TMSUnavailable:
            raise HTTPException(503, "TMS unavailable, try again")

    def start_conv(b: Start):
        cid, msgs = guard(lambda: agent.start(b.tms_api_key, awb=b.awb))
        return {"conversation_id": cid, "messages": [{"text": t} for t in msgs]}

    def customer_says(cid: str, b: Text):
        return {"messages": [{"text": t} for t in guard(lambda: agent.handle(cid, b.text))]}

    if os.getenv("ENABLE_EVAL_HOOKS") == "1":
        app.post("/api/eval/conversations")(start_conv)
        app.post("/api/eval/conversations/{cid}/messages")(customer_says)

    # customer chat: the unguessable conversation id is the access token
    @app.get("/api/chat/{cid}")
    def chat(cid: str):
        if not db.one("SELECT 1 x FROM conversations WHERE id=?", cid):
            raise HTTPException(404)
        return db.q("SELECT sender,text,ts FROM messages WHERE conv=? ORDER BY id", cid)

    app.post("/api/chat/{cid}")(customer_says)

    @app.get("/chat")
    def chat_page():
        return FileResponse(os.path.join(STATIC, "chat.html"))

    @app.post("/api/webhooks/tms")
    def webhook(token: str = "", payload: dict = Body(...)):
        key, secret = os.getenv("TMS_API_KEY"), os.getenv("WEBHOOK_TOKEN")
        if not key or not secret or not secrets.compare_digest(token.encode(), secret.encode()):
            raise HTTPException(403)
        ev = payload.get("data") or payload.get("event_data") or payload
        awb = ev.get("awb") if isinstance(ev, dict) else None
        if not awb:
            raise HTTPException(422, "no awb")
        guard(lambda: agent.start(key, awb=awb))  # duplicate deliveries are ignored by ndr_id
        return {"ok": True}

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/")
    def root():
        return RedirectResponse("/ops")

    # ---------- ops console ----------
    auth = [Depends(ops_auth)]

    @app.get("/ops", dependencies=auth)
    def ops_page():
        return FileResponse(os.path.join(STATIC, "ops.html"))

    @app.get("/api/ops/conversations", dependencies=auth)
    def list_convs(status: str = "", reason: str = "", lang: str = "", brand: str = "", q: str = ""):
        where, args = ["1=1"], []
        for col, val in (("status", status), ("reason", reason), ("lang", lang), ("brand", brand)):
            if val:
                where.append(f"{col}=?")
                args.append(val)
        if q:
            where.append("awb LIKE ?")
            args.append(f"%{q}%")
        return db.q(f"SELECT id,awb,brand,reason,lang,status,outcome,created,updated FROM conversations WHERE {' AND '.join(where)} "
                    "ORDER BY updated DESC LIMIT 500", *args)

    @app.get("/api/ops/metrics", dependencies=auth)
    def metrics():
        rows = db.q("SELECT c.status,c.outcome,c.created,c.resolved,c.tokens,"
                    "(SELECT COUNT(*) FROM messages m WHERE m.conv=c.id AND m.sender!='customer') sent,"
                    "(SELECT COUNT(*) FROM messages m WHERE m.conv=c.id AND m.sender='customer') got FROM conversations c")
        contacted = [r for r in rows if r["sent"]]
        resolved = [r for r in contacted if r["status"] == "resolved" or r["outcome"] in ("reattempt", "address_update", "prepaid", "rto")]
        rescued = [r for r in resolved if r["outcome"] in ("reattempt", "address_update", "prepaid")]
        times = sorted(r["resolved"] - r["created"] for r in resolved if r["resolved"])
        cost = (sum(r["sent"] for r in contacted) * float(os.getenv("COST_PER_MESSAGE_INR", "0.15"))
                + sum(r["tokens"] for r in rows) / 1e6 * float(os.getenv("COST_PER_MTOK_INR", "8")))
        return {"total": len(rows), "contacted": len(contacted), "replied": sum(1 for r in contacted if r["got"]),
                "resolved": len(resolved), "rescued": len(rescued),
                "rescued_pct": round(100 * len(rescued) / len(contacted), 1) if contacted else 0,
                "median_resolve_min": round(times[len(times) // 2] / 60, 1) if times else None,
                "needs_human": sum(1 for r in rows if r["status"] == "needs_human"),
                "cost_per_rescue_inr": round(cost / len(rescued), 2) if rescued else None}

    def conv_or_404(cid):
        c = db.one("SELECT * FROM conversations WHERE id=?", cid)
        if not c:
            raise HTTPException(404)
        return c

    @app.get("/api/ops/conversations/{cid}", dependencies=auth)
    def detail(cid: str):
        c = conv_or_404(cid)
        for k in ("ctx", "phone_hash", "tenant"):
            c_val = c.pop(k)
            if k == "tenant":
                tenant = c_val
        return {"conversation": c, "messages": db.q("SELECT sender,text,ts FROM messages WHERE conv=? ORDER BY id", cid),
                "timeline": db.q("SELECT ts,type,detail FROM timeline WHERE tenant=? AND awb=? ORDER BY id", tenant, c["awb"])}

    def set_status(cid, status, event):
        with agent.locks[cid]:
            c = conv_or_404(cid)
            if c["status"] == "opted_out":
                raise HTTPException(409, "customer opted out")
            c["status"] = status
            db.save(c)
            db.event(c["tenant"], c["awb"], event)
        return {"ok": True}

    @app.post("/api/ops/conversations/{cid}/takeover", dependencies=auth)
    def takeover(cid: str):
        return set_status(cid, "human", "human_takeover")

    @app.post("/api/ops/conversations/{cid}/release", dependencies=auth)
    def release(cid: str):
        return set_status(cid, "in_progress", "returned_to_agent")

    @app.post("/api/ops/conversations/{cid}/reply", dependencies=auth)
    def reply(cid: str, b: Text):
        with agent.locks[cid]:
            c = conv_or_404(cid)
            if c["status"] != "human":
                raise HTTPException(409, "take over first; opted-out customers cannot be messaged")
            db.message(cid, "ops", b.text[:2000])
            db.event(c["tenant"], c["awb"], "ops_message", text=pii.mask(b.text))
        return {"ok": True}

    @app.post("/api/ops/start", dependencies=auth)
    def ops_start(b: dict = Body(...)):
        key = b.get("tms_api_key") or os.getenv("TMS_API_KEY")
        if not key:
            raise HTTPException(422, "no TMS key")
        return start_conv(Start(awb=b.get("awb", ""), tms_api_key=key))

    return app


app = create_app() if os.getenv("NDR_NO_AUTOSTART") != "1" else None
