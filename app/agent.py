"""Conversation state machine. Every TMS write goes through `_write`."""
import collections, datetime as dt, hashlib, json, logging, os, pathlib, re, threading, time, uuid
from . import llm, nlu, pii, replies
from .tms import TMSClient, TMSError, TMSUnavailable, idempotency_key

log = logging.getLogger("agent")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
BRANDS = json.loads((pathlib.Path(__file__).parent / "brands.json").read_text())
TAMIL_CITIES = {"Chennai", "Coimbatore"}
DONE = ("resolved", "closed", "opted_out")


def today_ist():
    if fixed := os.getenv("FAKE_TODAY"):
        return dt.date.fromisoformat(fixed)
    return dt.datetime.now(IST).date()


def deliverable(d, today):
    return 0 <= (d - today).days <= 3 and d.weekday() != 6


def next_deliverable(d, today):
    options = [today + dt.timedelta(i) for i in range(1, 4) if (today + dt.timedelta(i)).weekday() != 6]
    later = [o for o in options if o >= d]
    return later[0] if later else options[-1]


def error_code(body):
    try:
        return json.loads(body)["error"]["code"]
    except (ValueError, KeyError, TypeError):
        return None


def tenant_of(key):
    return hashlib.sha256(key.encode()).hexdigest()[:12]


class Agent:
    def __init__(self, db, client_factory=None):
        self.db = db
        self.base = os.getenv("TMS_BASE_URL", "https://d2fx6o52qv8n2b.cloudfront.net")
        self.factory = client_factory or (lambda key: TMSClient(self.base, key))
        self.clients = {}
        self.last = {}  # write key -> (error code, payment link) from the latest send
        self.locks = collections.defaultdict(threading.RLock)

    def client(self, tenant, key=None):
        if key:
            self.db.q("INSERT OR REPLACE INTO tenants VALUES(?,?)", tenant, key)
        if tenant not in self.clients:
            self.clients[tenant] = self.factory(key or self.db.one("SELECT api_key FROM tenants WHERE tenant=?", tenant)["api_key"])
        return self.clients[tenant]

    def policy(self, brand):
        return {**BRANDS["default"], **BRANDS.get(brand, {})}

    # ---------- start ----------
    def start(self, key, awb=None, ndr=None):
        tenant = tenant_of(key)
        tms = self.client(tenant, key)
        ndr = ndr or tms.get_ndr(awb)
        if not ndr:
            raise KeyError("unknown awb")
        awb = ndr["awb"]
        with self.locks[f"{tenant}:{awb}"]:
            old = self.db.one("SELECT id FROM conversations WHERE tenant=? AND ndr_id=?", tenant, ndr["ndr_id"])
            if old:
                return old["id"], [m["text"] for m in self.db.q("SELECT text FROM messages WHERE conv=? AND sender='agent' ORDER BY id LIMIT 1", old["id"])]
            cust, brand = ndr.get("customer") or {}, ndr.get("brand", "")
            phone_hash = hashlib.sha256(str(cust.get("phone", awb)).encode()).hexdigest()[:16]
            pref = cust.get("preferred_language")
            lang = pref if pref in ("en", "hi", "ta", "hinglish") else ("ta" if (ndr.get("address") or {}).get("city") in TAMIL_CITIES else "en")
            if lang not in self.policy(brand)["languages"]:
                lang = "en"
            opted = self.db.one("SELECT 1 x FROM optouts WHERE tenant=? AND phone_hash=?", tenant, phone_hash) \
                or tms.shipment(awb).get("opted_out")
            cid, now = uuid.uuid4().hex, time.time()
            ctx = {"name": (cust.get("name") or "").split(" ")[0], "cod": ndr.get("cod_amount"), "city": (ndr.get("address") or {}).get("city")}
            self.db.q("INSERT INTO conversations(id,tenant,awb,ndr_id,brand,reason,lang,status,state,ctx,phone_hash,created,updated) "
                      "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", cid, tenant, awb, ndr["ndr_id"], brand, ndr.get("reason_code"), lang,
                      "opted_out" if opted else "awaiting_reply", "open", json.dumps(ctx), phone_hash, now, now)
            self.db.event(tenant, awb, "ndr_received", reason=ndr.get("reason_code"), remark=pii.mask(ndr.get("courier_remark", "")))
            if opted:
                self.db.event(tenant, awb, "not_contacted", why="customer opted out")
                return cid, []
            reason = ndr.get("reason_code") if f"open_{ndr.get('reason_code')}" in replies.T else "CUSTOMER_NOT_REACHABLE"
            name = ctx["name"] if self.policy(brand)["greeting_name"] else ""
            text = replies.say("greet", lang, name=name, brand=brand).replace(" ,", ",") + replies.say("open_" + reason, lang, cod=ctx["cod"])
            self.db.message(cid, "agent", text)
            self.db.event(tenant, awb, "contacted", language=lang)
            return cid, [text]

    # ---------- customer message ----------
    def handle(self, cid, text):
        with self.locks[cid]:
            conv = self.db.one("SELECT * FROM conversations WHERE id=?", cid)
            if not conv:
                raise KeyError("unknown conversation")
            text = text.strip()[:2000]
            self.db.message(cid, "customer", text)
            self.db.event(conv["tenant"], conv["awb"], "customer_message", text=pii.mask(text))
            ctx = json.loads(conv["ctx"])
            out = self._respond(conv, ctx, text)
            conv["ctx"] = json.dumps(ctx, ensure_ascii=False)
            self.db.save(conv)
            for t in out:
                self.db.message(cid, "agent", t)
            return out

    def _understand(self, conv, ctx, text):
        u = nlu.understand(text, today_ist(), conv["state"] if conv["state"] != "open" or conv["reason"] != "ADDRESS_ISSUE" else "address")
        if u["intent"] == "unknown":
            res, tokens = llm.classify(text, today_ist(), conv["state"], [ctx.get("name")])
            conv["tokens"] += tokens
            if res:
                u["intent"] = res["intent"]
                if isinstance(res.get("day_offset"), int):
                    u["date"] = today_ist() + dt.timedelta(res["day_offset"])
                if res.get("slot") in nlu.SLOTS:
                    u["slot"] = res["slot"]
        return u

    def _respond(self, conv, ctx, text):
        u = self._understand(conv, ctx, text)
        intent = u["intent"]
        lang = nlu.language(text, conv["lang"])
        if lang in self.policy(conv["brand"])["languages"]:
            conv["lang"] = lang
        L = conv["lang"]
        if conv["status"] == "opted_out":
            return []
        if intent == "opt_out":  # honoured in every state, even during human takeover
            return self._opt_out(conv, ctx)
        if conv["status"] == "human":
            return []
        if intent == "abuse":
            if conv["status"] not in DONE:
                conv.update(status="closed", state="closed", outcome="closed_politely")
                self.db.event(conv["tenant"], conv["awb"], "closed", why="abuse or anger")
            return [replies.say("close", L)]
        if conv["status"] == "resolved":
            # never write twice on one NDR; a change of mind goes to a person
            if intent in ("yes", "unknown"):
                return []
            return self._handoff(conv, "change requested after resolution")
        if conv["status"] == "needs_human" and conv["outcome"]:
            return []  # something is already written for this NDR; the desk owns what happens next
        if conv["status"] == "closed":
            if intent not in ("schedule", "address", "prepaid", "rto"):
                return []
        conv["status"] = "in_progress"
        conv["reminded"] = 0
        allowed = self.policy(conv["brand"])["actions"]

        if intent == "promise":
            return [replies.say("no_promise", L)]
        if intent == "offtopic":
            return [replies.say("redirect", L)]

        pending = ctx.get("pending")
        if conv["state"] == "confirm" and pending:
            changed = intent in ("address", "rto", "prepaid", "schedule")
            if intent == "yes" or (intent == "schedule" and nlu.YES.search(text) and self._same(pending, u)):
                return self._execute(conv, ctx)
            if intent == "no" and not changed:
                ctx.pop("pending")
                conv["state"] = "open"
                return [replies.say("ask_address" if pending["action"] == "address" else "ask_when", L)]

        if intent in ("address", "prepaid", "rto") and intent not in allowed:
            return self._handoff(conv, f"{intent} not allowed for this brand")
        if intent == "address":
            return self._address(conv, ctx, u["address"])
        if intent == "rto":
            return self._confirm(conv, ctx, {"action": "rto", "reason": "customer declined"}, "confirm_rto")
        if intent == "prepaid" or (intent == "no_cash" and "prepaid" in allowed):
            return self._confirm(conv, ctx, {"action": "prepaid"}, "confirm_prepaid")
        if intent == "schedule" or (intent == "yes" and ctx.get("date")):
            return self._schedule(conv, ctx, u)
        if conv["state"] == "address":
            return self._address(conv, ctx, None)
        ctx["misses"] = ctx.get("misses", 0) + (intent == "unknown")
        if ctx["misses"] >= 3:
            return self._handoff(conv, "could not understand after 3 tries")
        return [replies.say("ask_address" if conv["reason"] == "ADDRESS_ISSUE" else "ask_when", L)]

    def _same(self, pending, u):
        return (pending["action"] == "reattempt" and (not u["date"] or u["date"].isoformat() == pending["date"])
                and (not u["slot"] or u["slot"] == pending["slot"]))

    def _confirm(self, conv, ctx, pending, key, **kw):
        ctx["pending"], conv["state"] = pending, "confirm"
        return [replies.say(key, conv["lang"], **kw)]

    def _schedule(self, conv, ctx, u):
        today, L = today_ist(), conv["lang"]
        date = u["date"] or (dt.date.fromisoformat(ctx["date"]) if ctx.get("date") else None)
        slot = u["slot"] or ctx.get("slot")
        if not date:
            ctx["slot"] = slot
            conv["state"] = "slot"
            return [replies.say("ask_when", L)]
        if not deliverable(date, today):
            alt, slot = next_deliverable(date, today), slot or "morning"
            ctx.pop("date", None)
            return self._confirm(conv, ctx, {"action": "reattempt", "date": alt.isoformat(), "slot": slot}, "bad_date",
                                 asked=replies.day(L, date), date=replies.day(L, alt), slot=replies.SLOT[L][slot])
        ctx["date"] = date.isoformat()
        if not slot:
            conv["state"] = "slot"
            return [replies.say("ask_slot", L, date=replies.day(L, date))]
        ctx["slot"] = slot
        return self._confirm(conv, ctx, {"action": "reattempt", "date": date.isoformat(), "slot": slot}, "confirm_reattempt",
                             date=replies.day(L, date), slot=replies.SLOT[L][slot])

    def _address(self, conv, ctx, new):
        L = conv["lang"]
        a = ctx.setdefault("address", {})
        if new:
            a.update({k: v for k, v in new.items() if v and k in ("line1", "landmark", "pincode")})
        conv["state"] = "address"
        ctx.pop("pending", None)
        if new and new["bad_pincode"]:
            a.pop("pincode", None)
            return [replies.say("bad_pincode", L, pin=new["bad_pincode"])]
        if not a.get("line1") or not a.get("pincode"):
            return [replies.say("ask_address", L)]
        try:
            info = self.client(conv["tenant"]).pincode(a["pincode"])
        except (TMSUnavailable, TMSError):
            return [replies.say("pin_unchecked", L)]
        if info.get("serviceable", info.get("is_serviceable", True)) is False:
            pin = a.pop("pincode")
            self.db.event(conv["tenant"], conv["awb"], "pincode_rejected")
            return [replies.say("bad_pincode", L, pin=pin)]
        payload = {"action": "address", "line1": a["line1"], "landmark": a.get("landmark", ""),
                   "city": info.get("city") or ctx.get("city"), "pincode": a["pincode"]}
        shown = ", ".join(x for x in (payload["line1"], payload["landmark"], payload["city"], payload["pincode"]) if x)
        return self._confirm(conv, ctx, payload, "confirm_address", address=shown)

    def _execute(self, conv, ctx):
        p, L = dict(ctx["pending"]), conv["lang"]
        action = p.pop("action")
        if action == "reattempt":
            date = dt.date.fromisoformat(p["date"])
            if not deliverable(date, today_ist()):  # confirmed too late
                ctx.pop("pending"), ctx.pop("date", None)
                conv["state"] = "slot"
                return [replies.say("ask_when", L)]
            p["note"] = "Booked by customer on chat"
        body = {"mode": "prepaid"} if action == "prepaid" else p
        status = self._write(conv, "payment" if action == "prepaid" else action, body)
        key = idempotency_key(f"{conv['tenant']}:{conv['ndr_id']}", "payment" if action == "prepaid" else action, body)
        code, link = self.last.get(key, (None, None))
        if status == "rejected" and code == "NOT_SERVICEABLE":
            ctx.pop("pending")
            conv["state"] = "address"
            return [replies.say("bad_pincode", L, pin=ctx["address"].pop("pincode"))]
        if status == "rejected" and code == "BAD_DATE":
            ctx.pop("pending"), ctx.pop("date", None)
            conv["state"] = "slot"
            return [replies.say("ask_when", L)]
        if status == "rejected":
            return self._handoff(conv, f"TMS rejected {action}")
        ctx.pop("pending")
        outcome = {"reattempt": "reattempt", "address": "address_update", "prepaid": "prepaid", "rto": "rto"}[action]
        conv.update(status="resolved" if status == "ok" else "pending_tms", state="done", outcome=outcome,
                    resolved=time.time() if status == "ok" else None)
        ctx["result"] = p
        if status != "ok":
            return [replies.say("pending", L)]
        kw = {"date": replies.day(L, date), "slot": replies.SLOT[L][p["slot"]]} if action == "reattempt" else {}
        text = replies.say("done_" + action, L, **kw)
        if action == "prepaid" and str(link or "").startswith("https://"):
            text += " " + link
        return [text]

    def _write(self, conv, action, body):
        tenant, ndr_id = conv["tenant"], conv["ndr_id"]
        key = idempotency_key(f"{tenant}:{ndr_id}", action, body)
        prior = self.db.one("SELECT key,status FROM writes WHERE tenant=? AND ndr_id=? AND action=? AND status!='rejected'", tenant, ndr_id, action)
        if prior and prior["key"] != key:
            return "rejected"  # a different booking already exists or may exist: a person decides
        if prior and prior["status"] == "ok":
            return "ok"
        self.db.q("INSERT OR REPLACE INTO writes VALUES(?,?,?,?,?,?,?,?,?)", key, tenant, ndr_id, conv["awb"], conv["id"], action,
                  json.dumps(body, ensure_ascii=False), "pending", time.time())
        return self._send(key)

    def _send(self, key):
        w = self.db.one("SELECT * FROM writes WHERE key=?", key)
        tms, body, code, link = self.client(w["tenant"]), json.loads(w["payload"]), None, None
        try:
            booked = None
            if w["action"] == "reattempt":
                ship = tms.shipment(w["awb"])
                if ship.get("status") == "REATTEMPT_SCHEDULED":
                    booked = ship.get("next_attempt") or {}
            if booked is None:
                link = tms.write(w["awb"], w["action"], body, key).get("payment_link")
                status = "ok"
            elif (booked.get("date"), booked.get("slot")) == (body["date"], body["slot"]):
                status = "ok"  # already there, do not post again
            else:
                status, code = "rejected", "ALREADY_BOOKED"
        except TMSError as e:
            status, code = "rejected", error_code(e.body)
        except TMSUnavailable:
            status = "pending"
        self.last[key] = (code, link)
        self.db.q("UPDATE writes SET status=? WHERE key=?", status, key)
        self.db.event(w["tenant"], w["awb"], "tms_write", action=w["action"], status=status)
        return status

    def _opt_out(self, conv, ctx):
        first = self.db.one("SELECT 1 x FROM optouts WHERE tenant=? AND phone_hash=?", conv["tenant"], conv["phone_hash"]) is None
        self.db.q("INSERT OR IGNORE INTO optouts VALUES(?,?,?)", conv["tenant"], conv["phone_hash"], time.time())
        self._write(conv, "opt_out", {})
        ctx.pop("pending", None)
        conv.update(status="opted_out", state="closed", outcome=conv["outcome"] or "opted_out")
        self.db.event(conv["tenant"], conv["awb"], "opted_out")
        return [replies.say("opted_out", conv["lang"])] if first else []

    def _handoff(self, conv, why):
        conv.update(status="needs_human")
        self.db.event(conv["tenant"], conv["awb"], "handoff", why=why)
        return [replies.say("handoff", conv["lang"])]

    # ---------- background ----------
    def retry_pending(self):
        for w in self.db.q("SELECT key,conv FROM writes WHERE status='pending' AND ts<?", time.time() - 20):
            with self.locks[w["conv"]]:
                status = self._send(w["key"])
                conv = self.db.one("SELECT * FROM conversations WHERE id=?", w["conv"])
                if conv["status"] != "pending_tms":
                    continue
                if status == "ok":
                    conv.update(status="resolved", resolved=time.time())
                    ctx = json.loads(conv["ctx"])
                    action = {"address_update": "address"}.get(conv["outcome"], conv["outcome"])
                    kw = {}
                    if action == "reattempt":
                        r = ctx["result"]
                        kw = {"date": replies.day(conv["lang"], dt.date.fromisoformat(r["date"])), "slot": replies.SLOT[conv["lang"]][r["slot"]]}
                    self.db.message(conv["id"], "agent", replies.say("done_" + action, conv["lang"], **kw))
                elif status == "rejected":
                    conv.update(status="needs_human")
                self.db.save(conv)

    def remind(self, after_seconds, now=None):
        """One reminder, then hand to the ops desk."""
        now = now or time.time()
        for row in self.db.q("SELECT id FROM conversations WHERE status IN ('awaiting_reply','in_progress') AND updated<?", now - after_seconds):
            with self.locks[row["id"]]:
                conv = self.db.one("SELECT * FROM conversations WHERE id=?", row["id"])
                if not conv["reminded"]:
                    conv["reminded"] = 1
                    self.db.message(conv["id"], "agent", replies.say("reminder", conv["lang"]))
                    self.db.event(conv["tenant"], conv["awb"], "reminder_sent")
                else:
                    conv["status"] = "needs_human"
                    self.db.event(conv["tenant"], conv["awb"], "handoff", why="no reply after one reminder")
                self.db.save(conv)
