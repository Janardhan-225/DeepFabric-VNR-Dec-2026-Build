# Dispatcher decisions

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
| Picker spelling in assistant searches | Prefer the exact ID, otherwise accept a single case-insensitive match for lookup only | Example questions can use different capitalization. Distinct pickers must stay separate |
| Assistant asked about "rice tasks" | Says tasks store no item name; shows candidates, supervisor ticks which | Guessing could requeue the wrong stock |
