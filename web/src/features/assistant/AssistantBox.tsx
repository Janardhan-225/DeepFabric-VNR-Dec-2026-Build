import { useEffect, useState } from 'react';
import Icon from '@/Icon';
import { useAppDispatch, useAppSelector } from '@/store/hooks';
import { labels, utc } from '../tasks/types';
import { ask, clearAnswer, confirmSelection, history } from './assistantSlice';
import AssistantLog from './AssistantLog';

const examples = [
  ['Show waiting tasks', 'Show waiting tasks'],
  ['Stuck with Bina?', 'Anything stuck with Bina?'],
  ['Empty shelf', 'Requeue everything that failed for an empty shelf'],
  ['Rice tasks', 'Requeue all the rice tasks that failed for an empty shelf'],
];

export default function AssistantBox() {
  const dispatch = useAppDispatch();
  const { answer, receipt, busy, error } = useAppSelector(s => s.assistant);
  const [message, setMessage] = useState('');
  const [selected, setSelected] = useState<string[]>([]);
  const canRequeue = answer && (answer.needs_selection || answer.proposed_task_ids.length > 0);

  useEffect(() => { dispatch(history()); }, [dispatch]);

  function edit(text: string) {
    dispatch(clearAnswer());
    setMessage(text);
    setSelected([]);
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    const result = await dispatch(ask(message));
    if (ask.fulfilled.match(result)) setSelected(result.payload.proposed_task_ids);
  }

  function toggle(id: string) {
    if (selected.includes(id)) setSelected(selected.filter(item => item !== id));
    else setSelected([...selected, id]);
  }

  return <section className="panel assistant">
    <h2><Icon name="sparkle" />Shift assistant</h2>
    <p>Ask about a picker, order, location, priority or status. Requeues need confirmation.</p>
    <form onSubmit={submit}>
      <fieldset disabled={busy}>
        <div className="row">
          <input aria-label="Question" value={message} maxLength={1000} placeholder="Ask about a picker or task…"
            onChange={e => edit(e.target.value)} />
          <button className="primary" disabled={!message.trim()}>Ask</button>
        </div>
        <div className="row chips">Examples
          {examples.map(([title, text]) =>
            <button key={title} type="button" onClick={() => edit(text)}>{title}</button>)}
        </div>
      </fieldset>
    </form>
    {busy && <p role="status">Working…</p>}
    {error && <p role="alert">{error}</p>}
    {answer && <div className="results">
      <strong>{canRequeue ? 'Review before requeue' : 'Search result'}</strong>
      <p role="status">{answer.answer}</p>
      {answer.matches.map(task => <div className="match row" key={task.task_id}>
        {canRequeue && <input type="checkbox" aria-label={'Requeue task ' + task.task_id}
          checked={selected.includes(task.task_id)} disabled={busy}
          onChange={() => toggle(task.task_id)} />}
        <div>
          <b>Order #{task.order_id}</b> · {task.location} · Task {task.task_id}
          <small>{labels[task.status]} · {task.priority} · {task.attempts} / 4 attempts
            {task.claimed_by && ' · ' + task.claimed_by}
            {task.lease_expires_at && ' · Expires ' + utc(task.lease_expires_at)}
            {task.expired_picker && ' · Expired claim by ' + task.expired_picker}
            {task.delayed && ' · Retry after ' + utc(task.available_at)}
            {task.reason && ' · ' + task.reason}
          </small>
        </div>
      </div>)}
      {canRequeue && <div className="row">
        <button className="primary" disabled={busy || !selected.length}
          onClick={() => dispatch(confirmSelection({ log_id: answer.log_id, task_ids: selected }))}>
          Confirm requeue ({selected.length})
        </button>
        <button disabled={busy} onClick={() => edit('')}>Cancel</button>
      </div>}
    </div>}
    {receipt && <div role="status">
      {receipt.requeued_task_ids.length > 0 && <p>Returned to Waiting · Task IDs {receipt.requeued_task_ids.join(', ')}</p>}
      {receipt.skipped_task_ids.length > 0 && <p>Skipped because their status changed · Task IDs {receipt.skipped_task_ids.join(', ')}</p>}
    </div>}
    <AssistantLog />
  </section>;
}
