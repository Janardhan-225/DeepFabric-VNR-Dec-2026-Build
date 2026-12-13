import { useState } from 'react';
import Icon from '@/Icon';
import { explain } from '@/api/messages';
import { useAppDispatch } from '@/store/hooks';
import { changeTask } from './tasksSlice';

export default function CreateTaskForm() {
  const dispatch = useAppDispatch();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = Object.fromEntries(new FormData(form)) as Record<string, string>;
    setBusy(true);
    setError('');
    setNotice('');
    const result = await dispatch(changeTask({ path: '', body }));
    if (changeTask.rejected.match(result)) setError(explain(result.error.message));
    else {
      form.reset();
      setNotice('Queued order #' + body.order_id);
    }
    setBusy(false);
  }

  return <form className="panel" onSubmit={submit}>
    <h2><Icon name="box" />Create task</h2>
    <fieldset disabled={busy}>
      <label>Order ID<input name="order_id" required maxLength={255} placeholder="e.g. 88001" /></label>
      <div className="pair">
        <label>Location<input name="location" required maxLength={255} placeholder="e.g. A-12" /></label>
        <label>Priority<select name="priority">
          <option value="NORMAL">Normal</option><option value="URGENT">Urgent</option>
        </select></label>
      </div>
      <button className="primary"><Icon name="plus" />Create task</button>
    </fieldset>
    {error && <p role="alert">{error}</p>}
    {notice && <p role="status">{notice}</p>}
  </form>;
}
