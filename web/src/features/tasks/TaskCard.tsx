import { useState } from 'react';
import Icon from '@/Icon';
import { explain } from '@/api/messages';
import { useAppDispatch } from '@/store/hooks';
import { changeTask } from './tasksSlice';
import { utc, type Task } from './types';

export default function TaskCard({ task, updated }: { task: Task; updated: string }) {
  const dispatch = useAppDispatch();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  // Compare UTC timestamps without the Z to keep fractional seconds in order.
  const delayed = task.status === 'QUEUED' && task.available_at.slice(0, -1) > updated.slice(0, -1);

  async function requeue() {
    setBusy(true);
    setError('');
    const result = await dispatch(changeTask({ path: '/' + task.task_id + '/requeue' }));
    if (changeTask.rejected.match(result)) setError(explain(result.error.message));
    setBusy(false);
  }

  return <article className="panel">
    <div className="row"><strong>#{task.order_id}</strong>
      <span className={'priority ' + task.priority}>{task.priority === 'URGENT' ? 'Urgent' : 'Normal'}</span>
    </div>
    <p className="row"><Icon name="pin" />{task.location}</p>
    <div>Task ID <b>{task.task_id}</b></div>
    <div>Attempts <b>{task.attempts} / 4</b></div>
    <div>Picker <b>{task.claimed_by ?? '—'}</b></div>
    {task.lease_expires_at && <small>Expires {utc(task.lease_expires_at)}</small>}
    {delayed && <small>Retry after {utc(task.available_at)}</small>}
    {task.status === 'NEEDS_SUPERVISOR' &&
      <button disabled={busy} onClick={requeue}>Put back in queue</button>}
    {error && <p role="alert">{error}</p>}
  </article>;
}
