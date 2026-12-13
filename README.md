# Pick Dispatch

A floor supervisor can create warehouse picks, watch the queue, test a picker’s scanner and review failed tasks. React and Redux Toolkit run in the browser. FastAPI stores tasks in MySQL.

[Watch the 77-second walkthrough](walkthrough.mp4) · Captioned replay of the morning shift using responses from the running API. Download the MP4 if the repository viewer does not play it.

## Run locally

Start Docker Desktop. From the folder containing docker-compose.yml, run

```sh
docker compose up --build -d --wait
```

Open [the dashboard](http://localhost:3000), [API docs](http://localhost:8080/docs) or [health check](http://localhost:8080/api/v1/healthz). The web server forwards /api/v1 to the API. Alembic creates the tables on startup. Run `docker compose down` to stop. Keep the named mysql_data volume to retain data.

Compose starts in test mode with no login. Use this build locally. The mock assistant runs without a key. For OpenAI, set AI_PROVIDER to openai and supply AI_API_KEY and AI_MODEL in the environment before starting Compose. Keep secrets out of source files. The provider only parses questions. Python checks the proposed IDs again on confirmation.

## Try a shift

1. Enter order 88001, location A-12 and Normal. Click **Create task**. Create 88002 as Urgent. Check the counts and the red badge.
2. Enter Bina in **Test scanner** and click **Claim**. The urgent task moves first. Click Claim again to see the one-task limit. Click **Heartbeat** a few seconds later and check the new UTC expiry.
3. Select Bina in the board filter. Click **Clear** to see all tasks. In **Shift assistant**, click **Stuck with Bina?** and **Ask**. This lookup cannot change tasks.
4. Click **Done**, then **Claim** the remaining task. Enter Empty shelf and click **Fail**. Wait until the retry time. Repeat Claim and Fail with the same reason. The three waits are 30, 60 and 90 seconds. Failure four sends the task to **Needs supervisor**.
5. Click **Rice tasks**, then **Ask**. The assistant cannot infer items from the order ID. Tick a candidate to enable confirmation. Try **Empty shelf** and **Ask** to see the proposed selection instead. Review it and click **Confirm requeue**. Check the log and the reset attempt count. For a direct requeue, use **Put back in queue** on another supervisor card.
6. Open a second tab and create a task. Within about three seconds the first tab should update without losing an unfinished form. Times follow the server clock. The picker filter includes current holders and finishers.

### Shift assistant

Choose an example, then press **Ask**. Try **Show waiting tasks** to check the current queue. For a picker lookup, use the scanner name. The assistant prefers an exact match. If only bina exists, asking for Bina finds bina too. Scanner actions still require the exact ID. A search never changes tasks.

You can also type questions like “How many tasks are in waiting stage?”, “Who claimed task 3?”, “Show urgent tasks at A-12” or “How many tasks has Bina completed?”. Counts use the current board. Failed tasks have at least one recorded attempt since their last requeue. Expired claims refer to tasks that returned to Waiting and have not been claimed again. Priority filters use the saved priority. The offline mock supports these filters and asks you to rephrase when it cannot interpret a request.

For **Rice tasks**, only tasks in Needs supervisor with a matching empty-shelf reason appear. Tasks have no item field, so verify the order and location before selecting a candidate. **Cancel** leaves the queue unchanged. **Confirm requeue** returns the selected tasks to Waiting with zero attempts. Open **Recent activity** to see requests and proposed IDs.

## Test

The HTTP tests erase all data and set a test clock. Run them only on a disposable local stack. Close dashboards before timing tests. In PowerShell at the project root, run

```powershell
python -m pip install -r tests/requirements.txt
$env:CONTRACT = "contract.json"
python -m pytest tests/public tests/dispatch -q
docker compose exec -T api pytest -q tests
Invoke-RestMethod -Method Post http://localhost:8080/api/v1/_test/reset
```

The first suite uses HTTP and MySQL. The container tests include isolated SQLite unit tests. The final reset empties the tables and returns the clock to real time. With TEST_MODE enabled, POST a JSON body such as `{"now":"2026-12-12T09:00:00Z"}` to /api/v1/_test/clock to freeze time.

For the frontend, use Node 22.12 or later and run `npm ci` then `npm run build` in web. The build checks TypeScript and bundles the app. For local edits use `npm run dev` with the API running.

## Table layout

| Table | What it stores |
| --- | --- |
| tasks | Numeric ID exposed as a string, order ID, location, priority, status, attempts, current picker or finisher, last claimant, last failed picker and reason, and UTC creation, availability and lease times |
| dispatch_lock | One row with ID 1, recreated on the first operation after a reset |
| assistant_log | Question, parsed intent, eligible task IDs, IDs actually requeued and UTC question and confirmation times |
| example_notes | Starter example notes, separate from the queue |
| alembic_version | Current migration revision |

The queue index covers status, availability and creation time. A unique index on the generated active_worker column prevents a picker from holding two claims. It is null outside CLAIMED. Worker IDs are case-sensitive.

## Why two pickers cannot take one task

Each dispatcher transaction inserts or updates row 1 in dispatch_lock. MySQL holds an exclusive lock on that row until the transaction ends. Only then can the next picker enter. After getting the lock, the dispatcher reads the clock, releases expired claims and looks for ready tasks. It commits the claim before the next picker reads the queue. READ COMMITTED makes that change visible. A refused action still commits expiry cleanup.

Claims and board reads run one at a time. This is simple enough for one warehouse. A large queue or many scanners would spend more time waiting. The assistant parses the question before taking the lock and leaves tasks untouched until confirmation.

Urgent tasks go first. A normal task older than 20 minutes joins that group without changing its saved priority. Ties go to the oldest creation time, then lowest ID. Claims last 60 seconds. Expiry preserves attempts and the last claimant, so that picker can still report completion until someone else claims it. See [the decisions](DECISIONS.md).

## Next steps

- Use per-row locking with `FOR UPDATE SKIP LOCKED` for higher throughput while keeping the unique picker check.
- Add login and supervisor permissions.
- Paginate the task board and assistant log.
- Store item names so a supervisor can search by product.
