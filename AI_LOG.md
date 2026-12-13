## Tools used
I used OpenAI Codex to understand the requirements, develop the backend and frontend, identify bugs, write test cases and improve the documentation. I also used it to understand concurrency and edge cases.

## What I kept
I kept the database locking approach, task priority and retry logic, automatic lease expiry, Redux-based dashboard and confirmation-based shift assistant. These solutions matched the project requirements and passed the tests.

## What I threw away
I removed the unnecessary late-completion section from the scanner interface. I also replaced the initial assistant implementation that supported only limited example questions with a more flexible version that handles different task-related queries.

## Where I disagreed and why
I disagreed with the initial implementation of the shift assistant because it treated “Bina” and “bina” differently during searches, which made it difficult for supervisors to find tasks. I requested a more user-friendly search while keeping scanner ownership checks case-sensitive to prevent incorrect task assignments.
