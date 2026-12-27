# Dellivery NDR Rescue
Chat agent that contacts customers after a failed delivery and writes the outcome back to the TMS.

`TMS (poll / webhook) -> agent -> web chat -> TMS write-back -> ops console`

Live ops console: https://dellivery-ndr-rescue-o8ob.onrender.com/ops (password required)

## Run locally
    pip install -r requirements.txt -r requirements-dev.txt
    uvicorn mock_tms.server:app --port 9000 &
    TMS_BASE_URL=http://127.0.0.1:9000 TMS_API_KEY=demo OPS_PASSWORD=change-me ENABLE_EVAL_HOOKS=1 uvicorn app.main:app --port 8000
Open http://127.0.0.1:8000/ops (any username), start `DLVTEST1`, then "Open customer chat".

## Test
    python -m pytest
    python -m eval.run_eval data/sample_conversations.jsonl   # pilot pack goes in data/ (not committed)

## Deploy
`render.yaml` / `Dockerfile`. Settings are in `.env.example`. Run a single process: the rate limiter and locks live in memory.

## Status
- Response shapes match a probe of the real sandbox (`scripts/probe_tms.py`). One reschedule has run end to end on the deployed app against the real sandbox.
- The sandbox books a second re-attempt for a new Idempotency-Key, so the shipment is read before every re-attempt. Two app instances writing at the same moment could still collide: run one.
- Sample conversations: 300/300 on rules alone. The rules were tuned on this same set, so expect lower on unseen messages.
- The model fallback is tested for masking, not yet with a live model.
- SQLite on a free host is wiped on restart; use a persistent disk for a pilot.
- A second start for the same NDR returns the existing conversation, to avoid messaging a customer twice.

## Safety
Template-only replies; PII masked in logs, timeline and model calls; STOP honoured in every state and remembered; no automatic second booking.
