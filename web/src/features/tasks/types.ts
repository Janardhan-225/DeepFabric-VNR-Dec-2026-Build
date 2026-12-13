export const labels = {
  QUEUED: 'Waiting', CLAIMED: 'Claimed', DONE: 'Done', NEEDS_SUPERVISOR: 'Needs supervisor',
};
export type Status = keyof typeof labels;
export type Task = {
  task_id: string;
  order_id: string;
  location: string;
  priority: 'NORMAL' | 'URGENT';
  status: Status;
  attempts: number;
  claimed_by: string | null;
  lease_expires_at: string | null;
  created_at: string;
  available_at: string;
};

export function utc(value: string) {
  return value.slice(11, 19) + ' UTC';
}
