# Architecture

```mermaid
flowchart LR
  TMS[(TMS sandbox)] -- poll / webhook --> A[Agent orchestrator]
  H[Eval hooks] --> A
  C[Customer web chat] <--> A
  A -- rules first --> N[NLU: en, Hinglish, hi, ta]
  A -. unreadable and masked only .-> L[LLM classifier]
  A -- idempotent writes --> TMS
  A <--> D[(SQLite)]
  O[Ops console] <--> D
  O -- takeover / reply --> A
```

| Module | Job |
|---|---|
| `app/tms.py` | Per-key rate limit, retries with backoff, Retry-After, pagination, idempotency keys |
| `app/agent.py` | Conversation state machine, write ledger, reminders, handoff, opt-out |
| `app/nlu.py` | Intent, date, slot and address parsing |
| `app/llm.py` | Optional intent classification; never writes customer text |
| `app/replies.py` | All customer-facing templates |
| `app/pii.py` | Masking for logs, timeline and model calls |
| `app/main.py` | HTTP API, ops auth, poller and background retries |

## Data model
| Table | Key fields |
|---|---|
| conversations | id, tenant (hash of TMS key), awb, ndr_id, brand, reason, lang, status, state, ctx, outcome |
| messages | conv, sender (agent, customer, ops), text, ts |
| timeline | tenant, awb, ts, type, masked detail |
| writes | idempotency key, ndr_id, action, payload, status (pending, ok, rejected) |
| optouts | tenant, phone hash |
| tenants | tenant, TMS API key |

## No double booking
1. Key = hash of NDR, action and payload, so a retry is the same request.
2. The write ledger allows one booking per NDR and action; a change goes to a person.
3. The shipment is read before a re-attempt, because the sandbox books again for a new key.
4. A write with no answer stays `pending`, is retried, and the customer is not told it is done.

## Trade-offs
| Choice | Gain | Cost |
|---|---|---|
| Rules before model | Predictable, cheap, private | Unusual phrasing is understood less often |
| Template replies | No invented promises | Less natural |
| Confirm before writing | Fewer wrong bookings | One extra message |
| SQLite, one process | Simple to run | Lost on restart on a free host; does not scale out |
| Web chat | No external approval needed | Not real WhatsApp |

## Limits
TMS API keys are stored unencrypted in the database. The ops console has one shared password. Addresses in messages are kept unmasked in the database for the desk.
