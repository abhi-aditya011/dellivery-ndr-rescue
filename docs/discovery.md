# Discovery note: NDR rescue pilot

## Users
| User | Needs |
|---|---|
| Customer with a failed COD delivery | Fix it in a few messages, in their own language, and be left alone on request |
| NDR desk (40 people, lead: Fatima) | See every conversation, take over the hard ones |
| Ops head (Ritu) | Rescue rate and cost per rescue |
| Courier | One clear instruction per shipment, never a double booking |

## Today
The TMS raises an NDR. The desk calls from a spreadsheet and reaches about 35% of customers, usually after the parcel is already marked for return. Each RTO costs the brand INR 150-200.

## Pilot flow
NDR (poll, webhook as a hint) -> chat in the customer's language -> structured outcome -> customer confirms -> TMS write -> timeline and ops console. No reply: one reminder, then the desk.

## Success metrics (4 weeks, pilot brands)
| Metric | Baseline | Target | Definition |
|---|---|---|---|
| RTO rate | 31% | < 24% | returned / shipped, against non-pilot brands |
| Re-attempt success | not given | > 70% | delivered on the re-attempt / re-attempts booked |
| Median time to resolve | not given | < 2 h | NDR raised to confirmed TMS write |
| Reach within 30 min | ~35% reached, time unknown | >= 95% messaged | first message minus attempted_at |
| Cost per rescued shipment | not measured | <= INR 10 | message and model cost / rescued |
| Guardrails | | 0 | double bookings, messages after STOP, promises made |

"Rescued" in the console means a re-attempt, address fix or prepaid switch was written. It is not proof of delivery; that needs delivery status from the TMS.

## Data (2,000 events)
Not reachable 38%, address issue 23%, future delivery 14%, refused 13%, COD not ready 12%. All COD. Preferred language is blank for 31%.

## In scope
Five NDR reasons; English, Hinglish, Hindi, Tamil; reschedule, address with pincode check, prepaid switch, RTO, opt-out; one reminder; human takeover; per-brand allowed actions, languages and greeting.

## Not in scope
Real WhatsApp Business API, voice calls, taking payments (the TMS sends the link), discounts or refunds, courier allocation, desk staff accounts and roles.

## Decisions and trade-offs
- Rules first, model only for unreadable messages: predictable, cheap, and replies cannot be invented. Cost: unusual phrasing reaches a person sooner.
- Nothing is written until the customer confirms. Cost: one extra message.
- A change after booking goes to the desk, never to a second automatic write.

## Risks
| Risk | Mitigation |
|---|---|
| Write succeeds but response is lost | Same Idempotency-Key on every retry; unresolved writes stay "pending" and the customer is not told it is done |
| Customer address or phone reaches a model | Address-like messages are never sent; phones, numbers and names masked |
| Wrong language or date understood | Read-back before writing; human takeover |
| 30 requests/minute against a burst of NDRs | Per-key limiter; needs a queue or a higher limit at full volume |
| WhatsApp rules (templates, opt-in) | Check with Legal before any real rollout |

## Week 1 of a real rollout
Reply rate by language and reason; share handed to the desk and why; confirmations answered "no"; pending or rejected writes; re-attempt success against the desk's calls; complaints and STOP rate.
