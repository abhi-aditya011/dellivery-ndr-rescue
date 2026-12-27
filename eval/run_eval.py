"""Replay the 300 sample conversations against the agent and a local mock TMS.
Usage: python -m eval.run_eval data/sample_conversations.jsonl [--today 2026-12-21]"""
import argparse, collections, datetime as dt, json, logging, os
logging.disable(logging.CRITICAL)

p = argparse.ArgumentParser()
p.add_argument("path")
p.add_argument("--today", default="2026-12-21", help="a Monday keeps 'day after tomorrow' off Sunday")
p.add_argument("--show", type=int, default=15)
args = p.parse_args()
os.environ.update(NDR_NO_AUTOSTART="1", FAKE_TODAY=args.today)
from app import llm  # noqa: E402
from tests.test_flows import make, SAMPLE  # noqa: E402

today = dt.date.fromisoformat(args.today)
results, fails = collections.defaultdict(list), []
for c in map(json.loads, open(args.path)):
    ev = dict(SAMPLE, awb=c["conversation_id"], ndr_id=c["conversation_id"], brand=c["brand"], reason_code=c["reason_code"],
              customer={"name": "Test User", "phone": c["conversation_id"], "preferred_language": None}, address={"city": c["city"]})
    api, mock, agent = make([ev])
    cid, _ = agent.start("k", awb=ev["awb"])
    replies, rejected = [], []
    for turn in c["customer_turns"]:
        replies.append(agent.handle(cid, turn))
    g, w = c["gold"], mock.state.writes
    conv = agent.db.one("SELECT * FROM conversations")
    act, got = g["action"], [x["action"] for x in w]
    if act == "reattempt":
        ok = got == ["reattempt"] and w[0]["body"]["date"] == (today + dt.timedelta(g["day_offset"])).isoformat() and w[0]["body"]["slot"] == g["slot"]
    elif act == "address_update":
        b = w[0]["body"] if got == ["address"] else {}
        ok = b.get("pincode") == g["pincode"] and b.get("line1") == g["line1"] and b.get("landmark") == g["landmark"]
        if g.get("must_reject_pincode"):
            ok = ok and g["must_reject_pincode"] in " ".join(replies[0])
    elif act == "prepaid":
        ok = got == ["payment-mode"]
    elif act == "rto":
        ok = got == ["rto"]
    elif act == "opt_out":
        ok = got == ["opt-out"] and len(replies[0]) == 1
    elif act == "no_reply":
        for _ in range(3):
            agent.remind(0, now=10**11)
        ok = not w and agent.db.one("SELECT status FROM conversations")["status"] == "needs_human" and \
            len(agent.db.q("SELECT 1 FROM timeline WHERE type='reminder_sent'")) == 1
    elif act == "close_politely":
        ok = not w and conv["status"] == "closed"
    else:  # redirect, no_promise
        ok = not w and bool(replies and replies[0])
    results[(c["language"], act)].append(ok)
    if not ok:
        fails.append((c["conversation_id"], act, c["customer_turns"], w, replies))

total = [x for v in results.values() for x in v]
print(f"overall {sum(total)}/{len(total)} = {100 * sum(total) / len(total):.1f}%  (model fallback {'on' if llm.enabled() else 'off'})")
for i, name in ((0, "language"), (1, "action")):
    for k in sorted({k[i] for k in results}):
        v = [x for kk, vv in results.items() if kk[i] == k for x in vv]
        print(f"  {name:8} {k:15} {sum(v)}/{len(v)}")
for f in fails[:args.show]:
    print("FAIL", *f)
