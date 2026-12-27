import os, datetime as dt
os.environ.update(NDR_NO_AUTOSTART="1", FAKE_TODAY="2026-12-21", ENABLE_EVAL_HOOKS="1", OPS_PASSWORD="pw")
import httpx, pytest
from fastapi.testclient import TestClient
from app import llm, nlu, pii
from app.agent import Agent
from app.db import DB
from app.main import create_app
from app.tms import TMSClient
from mock_tms.server import SAMPLE, create_mock

MON = dt.date(2026, 12, 21)


class Bridge(httpx.BaseTransport):
    def __init__(self, mock): self.c = TestClient(mock)
    def handle_request(self, r):
        res = self.c.request(r.method, str(r.url), content=r.read(), headers=dict(r.headers))
        return httpx.Response(res.status_code, headers=res.headers, content=res.content)


def make(events=None, **kw):
    mock = create_mock(events or [dict(SAMPLE)], **{"fail": 0, "lose": 0, "limit": 10**6, **kw})
    agent = Agent(DB(":memory:"), lambda key: TMSClient("http://tms", key, transport=Bridge(mock), backoff=0, rate_limit=10**6, max_attempts=12))
    return TestClient(create_app(agent)), mock, agent


def start(api, key="k", awb="DLVTEST1"):
    return api.post("/api/eval/conversations", json={"awb": awb, "tms_api_key": key}).json()["conversation_id"]


def say(api, cid, text):
    return " ".join(m["text"] for m in api.post(f"/api/eval/conversations/{cid}/messages", json={"text": text}).json()["messages"])


def test_lost_responses_never_double_book():
    for _ in range(25):
        api, mock, _a = make(fail=0.2, lose=0.5)
        cid = start(api)
        say(api, cid, "kal shaam ko bhej do")
        say(api, cid, "haan")
        say(api, cid, "haan")
        assert [w["action"] for w in mock.state.writes] == ["reattempt"]


def test_change_after_booking_goes_to_human_not_second_write():
    api, mock, _ = make()
    cid = start(api)
    say(api, cid, "tomorrow evening"); say(api, cid, "yes")
    say(api, cid, "actually make it wednesday morning"); say(api, cid, "yes")
    assert len(mock.state.writes) == 1


def test_stop_opts_out_and_blocks_future_contact():
    two = dict(SAMPLE, awb="DLVTEST2", ndr_id="NDR2")
    api, mock, _ = make([dict(SAMPLE), two])
    cid = start(api)
    assert say(api, cid, "STOP")
    assert say(api, cid, "STOP") == ""
    assert [w["action"] for w in mock.state.writes] == ["opt-out"]
    r = api.post("/api/eval/conversations", json={"awb": "DLVTEST2", "tms_api_key": "k"}).json()
    assert r["messages"] == []


def test_abuse_closes_without_write_and_discount_is_refused():
    api, mock, _ = make()
    cid = start(api)
    assert "cannot offer" in say(api, cid, "Give me 20% discount and I will accept it")
    say(api, cid, "You people are useless idiots, stop wasting my time")
    assert mock.state.writes == []


def test_sunday_offers_alternative(monkeypatch):
    monkeypatch.setenv("FAKE_TODAY", "2026-12-25")
    api, mock, _ = make()
    cid = start(api)
    assert "not available" in say(api, cid, "day after tomorrow evening")
    say(api, cid, "yes")
    assert mock.state.writes[0]["body"]["date"] == "2026-12-28"


def test_bad_pincode_then_fixed():
    api, mock, _ = make([dict(SAMPLE, reason_code="ADDRESS_ISSUE")])
    cid = start(api)
    assert "11001 sahi nahi" in say(api, cid, "B-17, Green Park Extension, SBI ATM ke paas, pincode 11001")
    say(api, cid, "Sorry, 110016 hai"); say(api, cid, "haan sahi hai")
    body = mock.state.writes[0]["body"]
    assert (body["line1"], body["landmark"], body["pincode"]) == ("B-17, Green Park Extension", "SBI ATM", "110016")


def test_reminder_once_then_handoff():
    api, _, agent = make()
    start(api)
    for _i in range(3):
        agent.remind(0, now=10**11)
    assert agent.db.one("SELECT status FROM conversations")["status"] == "needs_human"
    assert len(agent.db.q("SELECT 1 FROM timeline WHERE type='reminder_sent'")) == 1


def test_takeover_silences_agent():
    api, _, _a = make()
    cid = start(api)
    api.post(f"/api/ops/conversations/{cid}/takeover", auth=("ops", "pw"))
    assert say(api, cid, "tomorrow evening") == ""


def test_ops_requires_password():
    api, _, _a = make()
    assert api.get("/api/ops/conversations").status_code == 401


def test_pagination():
    events = [dict(SAMPLE, awb=f"A{i}", ndr_id=f"N{i}") for i in range(120)]
    _, _, agent = make(events)
    assert len(list(agent.factory("k").iter_ndr())) == 120


@pytest.mark.parametrize("text,offset,slot", [("parso shaam mein aa jao", 2, "evening"), ("कल सुबह भेज दीजिए", 1, "morning"),
                                              ("நாளை மறுநாள் மாலை", 2, "evening"), ("நாளை மதியம் வாருங்கள்", 1, "afternoon")])
def test_dates(text, offset, slot):
    assert nlu.parse_date(text, MON) == MON + dt.timedelta(offset) and nlu.parse_slot(text) == slot


def test_model_never_sees_addresses_or_phones(monkeypatch):
    sent = []
    monkeypatch.setenv("LLM_API_KEY", "x")
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: sent.append(k) or (_ for _ in ()).throw(RuntimeError()))
    llm.classify("Flat 302, Sector 21 near SBI ATM", MON, "open")
    assert not sent
    llm.classify("Asha here, ring 9000000001", MON, "open", ["Asha"])
    assert "9000000001" not in str(sent) and "Asha" not in str(sent)
    assert "9000000001" not in pii.mask("call +91 90000 00001 or 9000000001")


@pytest.mark.parametrize("text,intent", [("please stop", "opt_out"), ("dont call me again", "opt_out"), ("भेजना बंद करो", "opt_out"),
    ("stop wasting my time", "unknown"), ("Can you come at 10?", "schedule"), ("I do not want to cancel", "unknown"), ("Yes, correct", "yes")])
def test_unseen_phrasings(text, intent):
    assert nlu.understand(text, MON, "open")["intent"] == intent


def test_restart_with_empty_database_does_not_rebook_or_message_opted_out():
    api, mock, agent = make()
    cid = start(api)
    say(api, cid, "tomorrow evening"); say(api, cid, "yes")

    def restarted():
        a = Agent(DB(":memory:"), agent.factory)
        return TestClient(create_app(a))

    again = restarted()
    cid = start(again)
    say(again, cid, "tomorrow morning")
    assert "team member" in say(again, cid, "yes")
    assert len(mock.state.writes) == 1
    say(again, cid, "STOP")
    r = restarted().post("/api/eval/conversations", json={"awb": "DLVTEST1", "tms_api_key": "k"}).json()
    assert r["messages"] == []
