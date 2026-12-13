const messages: Record<string, string> = {
  ALREADY_HOLDING_TASK: 'This picker already has a task.',
  NOT_YOUR_TASK: 'This task does not belong to this picker.',
  CLAIM_EXPIRED: 'The claim has expired.',
  ALREADY_DONE: 'Another picker already completed this task.',
  NOT_NEEDS_SUPERVISOR: 'This task no longer needs a supervisor.',
  TASK_NOT_FOUND: 'This task no longer exists.',
  VALIDATION_ERROR: 'Check your entries and try again.',
  ASSISTANT_UNAVAILABLE: 'The assistant is unavailable. Try again later.',
  ALREADY_CONFIRMED: 'This request was already confirmed.',
  LOG_NOT_FOUND: 'This request no longer exists.',
};

export function explain(code?: string) {
  return messages[code ?? ''] ?? 'Could not reach the service. Please try again.';
}
