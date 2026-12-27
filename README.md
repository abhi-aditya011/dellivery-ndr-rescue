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

## Test login
Ops console: https://dellivery-ndr-rescue-o8ob.onrender.com/ops
Username: `reviewer` (any name works). Password: `ndr-review-2026` (demo only, sandbox data).
The first request can be slow if the free host is asleep.

## Feature status
| Item | Status |
|---|---|
| M1 discovery note | Done: `docs/discovery.md` |
| M2 TMS client | Done |
| M3 conversation agent | Done: four languages, one reminder, polite close |
| M4 write-back and timeline | Done |
| M5 ops console | Done: filters, takeover, metrics |
| M6 safety | Done: masking, template replies, STOP |
| G1 eval and cost | Done: `eval/run_eval.py`; cost uses assumed rates |
| G2 brand config | Partial: actions, languages, greeting name; no tone setting |
| Bonus: Hindi and Tamil script replies, pincode check | Done |
| Bonus: voice call | Not built |

## AI usage log
| When | Tool | What it did | What I did |
|---|---|---|---|
| 25 Dec | Claude | Read the pilot pack; wrote the code, tests, mock TMS and documents | Gave the brief and pack |
| 27 Dec | Claude | Matched the code to the real sandbox, fixed double booking, replaced a retired model | Ran the sandbox probe, pushed to GitHub, deployed on Render, ran live tests |
| Runtime | LLM via Groq (optional) | Classifies messages the rules cannot read | Set up the key |
