#!/usr/bin/env python3
"""Records how the real sandbox answers. Needs only Python 3. Run: python3 probe_tms.py
Writes tms_probe.json (no API key in it). Uses its own fresh sandbox tenant."""
import datetime, json, time, urllib.error, urllib.request

BASE = "https://d2fx6o52qv8n2b.cloudfront.net"
out, key = [], None


def call(method, path, body=None, idem=None, label=None):
    for attempt in range(6):
        headers = {"Content-Type": "application/json", "User-Agent": "ndr-probe"}
        if key:
            headers["Authorization"] = "Bearer " + key
        if idem:
            headers["Idempotency-Key"] = idem
        req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                status, text, hdrs = r.status, r.read().decode(), dict(r.headers)
        except urllib.error.HTTPError as e:
            status, text, hdrs = e.code, e.read().decode(), dict(e.headers)
        except Exception as e:
            status, text, hdrs = 0, repr(e), {}
        if status not in (0, 429) and status < 500:
            break
        time.sleep(int(hdrs.get("Retry-After", 2 + attempt)))
    try:
        data = json.loads(text)
    except ValueError:
        data = text[:6000]
    out.append({"label": label or f"{method} {path}", "status": status, "response": data})
    print(status, label or f"{method} {path}")
    time.sleep(2.2)
    return data


call("GET", "/", label="docs page")
tenant = call("POST", "/v1/sandbox/tenants", {"name": "probe"})
if not isinstance(tenant, dict):
    raise SystemExit("Could not create a tenant; send me the output above.")
key = next(v for k, v in tenant.items() if "key" in k.lower() and isinstance(v, str))
out[-1]["response"] = {k: ("<hidden>" if "key" in k.lower() else v) for k, v in tenant.items()}

listing = call("GET", "/v1/ndr?status=open&page=1&per_page=2")
rows = listing if isinstance(listing, list) else next(v for v in listing.values() if isinstance(v, list))
awb = rows[0]["awb"]
call("GET", f"/v1/ndr?awb={awb}")
call("GET", "/v1/ndr?awb=NOPE", label="unknown awb")
call("GET", f"/v1/shipments/{awb}")
for pin in ("400001", "999999", "11001"):
    call("GET", f"/v1/pincodes/{pin}")

day = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date() + datetime.timedelta(1)
if day.weekday() == 6:
    day += datetime.timedelta(1)
re_body = {"date": day.isoformat(), "slot": "morning", "note": "probe"}
call("POST", f"/v1/shipments/{awb}/reattempt", re_body, "probe-1", "reattempt first")
call("POST", f"/v1/shipments/{awb}/reattempt", re_body, "probe-1", "reattempt same key")
call("POST", f"/v1/shipments/{awb}/reattempt", dict(re_body, slot="evening"), "probe-1", "same key, different body")
call("POST", f"/v1/shipments/{awb}/reattempt", re_body, "probe-2", "second reattempt, new key")
call("POST", f"/v1/shipments/{awb}/address", {"line1": "1 Test Road", "landmark": "Test", "city": "Mumbai", "pincode": "999999"}, "probe-3", "address bad pincode")
call("POST", f"/v1/shipments/{awb}/reattempt", {"date": "2020-01-01", "slot": "morning"}, "probe-4", "past date")
call("GET", f"/v1/shipments/{awb}", label="shipment after writes")
call("POST", "/v1/sandbox/ndr", {"reason_code": "ADDRESS_ISSUE", "language": "ta", "customer_name": "Test"})
json.dump(out, open("tms_probe.json", "w"), indent=2, ensure_ascii=False)
print("\nSaved tms_probe.json - please attach it in the chat.")
