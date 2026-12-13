import { useState } from 'react';
import Icon from '@/Icon';
import { explain } from '@/api/messages';
import { useAppDispatch, useAppSelector } from '@/store/hooks';
import { changeTask } from './tasksSlice';

export default function ScannerPanel() {
  const dispatch = useAppDispatch();
  const [picker, setPicker] = useState('');
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const worker_id = picker.trim();
  const current = useAppSelector(s => s.tasks.items.find(t =>
    t.status === 'CLAIMED' && t.claimed_by === worker_id));

  async function send(action: string) {
    const path = action === 'claim' ? '/claim' : '/' + current?.task_id + '/' + action;
    const body: Record<string, string> = { worker_id };
    if (action === 'fail' && reason) body.reason = reason;
    setBusy(true);
    setError('');
    setNotice('');
    const result = await dispatch(changeTask({ path, body }));
    if (changeTask.rejected.match(result)) setError(explain(result.error.message));
    else if (!result.payload) setNotice('No tasks available.');
    else {
      const task = result.payload;
      if (action === 'heartbeat') setNotice('Lease renewed.');
      if (action === 'complete') {
        setNotice('Completed #' + task.order_id);
      }
      if (action === 'fail') {
        setNotice(task.status === 'QUEUED' ? 'Retry scheduled.' : 'Sent to supervisor.');
        setReason('');
      }
    }
    setBusy(false);
  }

  return <section className="panel">
    <h2><Icon name="scan" />Test scanner</h2>
    <fieldset disabled={busy}>
      <label>Picker name<input placeholder="e.g. Bina" value={picker} maxLength={255}
        onChange={e => { setPicker(e.target.value); setError(''); setNotice(''); }} /></label>
      {current && <strong>Picking #{current.order_id} · {current.location}</strong>}
      <button className="primary" disabled={!worker_id} onClick={() => send('claim')}>Claim</button>
      <div className="pair">
        <button disabled={!current} onClick={() => send('heartbeat')}><Icon name="pulse" />Heartbeat</button>
        <button disabled={!current} onClick={() => send('complete')}><Icon name="DONE" />Done</button>
      </div>
      <label>Failure reason<input value={reason} maxLength={255} placeholder="e.g. Empty shelf"
        onChange={e => setReason(e.target.value)} /></label>
      <button className="danger" disabled={!current} onClick={() => send('fail')}>Fail</button>
    </fieldset>
    {error && <p role="alert">{error}</p>}
    {notice && <p role="status">{notice}</p>}
  </section>;
}
