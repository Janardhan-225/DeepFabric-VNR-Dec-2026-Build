# Pick Task Dispatcher: rules for every change in this repo

Codex: read this whole file, `contract.json` (repo root) and the starter's README files before writing code.

## Who has to understand this code
A student will explain and change it live, without AI or notes. So:
- Plain, direct code. Plain functions. No repository/factory/unit-of-work layers, no generics, no clever one-liners.
- One obvious place for each rule. All numbers (lease, backoff, attempts, aging) are named constants in one file.
- Short comments that say WHY, only where a reader would ask.
- No new dependency unless truly needed. If you add one, say why.
- Follow the starter's existing structure and style (copy the pattern of `api/app/example`).

## Must not break
- Ports: API 8080, web 3000. Prefix `/api/v1`.
- `TEST_MODE` in docker-compose.yml, `/_test/reset`, `/_test/clock`.
- The starter's response helpers and shapes. Errors: `{statusCode, message}` where message is a short code.
- Paths, fields and status codes in `contract.json`. Do not rename or reshape anything.
- Current time comes ONLY from `api/app/core/clock.py`. Never `datetime.now()`, `utcnow()`, SQL `NOW()`, `CURRENT_TIMESTAMP` or a database time default.
- Set the canary value to `halawk` in `api/app/core/config.py`. Leave the healthz canary logic as the starter has it.
- `docker compose up --build` must work from a clean clone.
- Data survives a service restart. `/_test/reset` removes all data.

## Task rules
Statuses: QUEUED, CLAIMED, DONE, NEEDS_SUPERVISOR. Priorities: URGENT, NORMAL.

Constants: LEASE = 60 s, RETRY_STEP = 30 s, MAX_ATTEMPTS = 4, AGING = 20 min.

### Order of the queue
1. Urgent before normal. A NORMAL task counts as urgent when `now - created_at > 20 min` (strictly more).
2. Then oldest `created_at`, then lowest id.
The stored `priority` never changes; aging only affects ordering.
Only tasks with `status = QUEUED` and `available_at <= now` can be handed out.

### Claim
- A picker holds at most 1 CLAIMED task. A second claim gets 409.
- Nothing available: 204 with an empty body.
- Success: status CLAIMED, lease_expires_at = now + 60 s.
- Two requests must never get the same task, and one picker must never get two.

### Lease
- Valid while `now < lease_expires_at`. At exactly the expiry second it has expired.
- An expired claim returns to QUEUED. It keeps `created_at` and `attempts` (no failed attempt counted).

### Heartbeat
- Only the holder of a live claim. New expiry = now + 60 s.
- Expired claim: always refused.

### Complete
- The holder of a live claim: DONE.
- The picker whose claim expired, if nobody has claimed the task since: DONE (accepted).
- If anyone else claimed it since: refused.

### Fail
- Only the holder of a live claim.
- attempts += 1. If attempts < 4: QUEUED, available_at = now + 30 s * attempts (30, 60, 90).
- If attempts reaches 4: NEEDS_SUPERVISOR.

### Requeue (supervisor)
- Only from NEEDS_SUPERVISOR: QUEUED, attempts = 0, available_at = now, created_at unchanged.

## Judgement calls (copy these into DECISIONS.md, one line of reason each)
| Situation | What happens | Why |
|---|---|---|
| Same picker reports done twice | 200, same task, nothing changes | Scanners retry on weak Wi-Fi |
| Another picker reports done on a DONE task | 409 ALREADY_DONE | It was not their task |
| Heartbeat at exactly the expiry second | 409 CLAIM_EXPIRED | Matches "claim runs out after 1 minute" |
| Fail after the claim expired | 409 CLAIM_EXPIRED, no attempt counted | Only done has a late-report exception |
| Same fail sent twice | Second gets 409 NOT_YOUR_TASK | An attempt must not be counted twice |
| Complete after the same picker reported fail | 409 NOT_YOUR_TASK | The failure released their claim |
| Late complete while the picker holds another task | Accepted | The pick was physically done |
| Claim while already holding (includes a retry after a lost reply) | 409 ALREADY_HOLDING_TASK | One task at a time; scanner can GET /tasks?worker_id=&status=CLAIMED |
| Normal task waiting exactly 20:00 | Still normal | Brief says "more than 20 minutes" |
| Backoff growth | 30, 60, 90 s (linear) | Simplest reading of "30, 60, and so on" |
| Age after expiry, fail or requeue | Counted from original created_at | The customer has been waiting since then |
| Same order_id created twice | Two tasks | An order has many lines |
| Picker IDs | Case-sensitive, surrounding spaces trimmed | Scanner IDs are identifiers |
| Assistant asked about "rice tasks" | Says tasks store no item name; shows candidates, supervisor ticks which | Guessing could requeue the wrong stock |

## Status and error codes
Check in this order: bad input (400), task exists (404), state rules (409).
- 400 VALIDATION_ERROR (override FastAPI's default 422; includes empty worker_id, bad enum, bad status filter)
- 404 TASK_NOT_FOUND (also for a non-numeric task_id)
- 409 ALREADY_HOLDING_TASK, NOT_YOUR_TASK, CLAIM_EXPIRED, ALREADY_DONE, NOT_NEEDS_SUPERVISOR
