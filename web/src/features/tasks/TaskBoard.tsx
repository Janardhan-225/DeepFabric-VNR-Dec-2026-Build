import { useState } from 'react';
import Icon from '@/Icon';
import { useAppSelector } from '@/store/hooks';
import { labels, type Status } from './types';
import TaskCard from './TaskCard';

const statuses = Object.keys(labels) as Status[];
const empty = {
  QUEUED: 'No waiting tasks', CLAIMED: 'No active claims',
  DONE: 'No completed tasks', NEEDS_SUPERVISOR: 'No tasks to review',
};

export default function TaskBoard() {
  const { items, updated, error } = useAppSelector(s => s.tasks);
  const [picker, setPicker] = useState('');
  const names = new Set<string>();
  if (picker) names.add(picker);
  for (const task of items) {
    if (task.claimed_by) names.add(task.claimed_by);
  }
  const visible = picker ? items.filter(t => t.claimed_by === picker) : items;
  const columns = statuses.map(status => ({
    status, tasks: visible.filter(t => t.status === status),
  }));

  return <>
    <section className="stats" aria-label="Task counts">
      {columns.map(({ status, tasks }) =>
        <div className={'panel stat ' + status} key={status}>
          <span className="symbol"><Icon name={status} /></span>
          <div>{labels[status]}<strong>{updated ? tasks.length : '–'}</strong></div>
        </div>)}
    </section>
    <section className="board">
      <div className="row tools">
        <h2><Icon name="board" />Task board</h2>
        <label className="row"><Icon name="filter" />Picker
          <select value={picker} onChange={e => setPicker(e.target.value)}>
            <option value="">All pickers</option>
            {[...names].sort().map(name => <option key={name}>{name}</option>)}
          </select>
        </label>
        <button className="link" disabled={!picker} onClick={() => setPicker('')}>Clear</button>
      </div>
      {error && <p role="alert">Could not refresh tasks. Retrying automatically.</p>}
      {!updated && !error && <p role="status">Loading tasks…</p>}
      {updated && <div className="lanes">
        {columns.map(({ status, tasks }) =>
          <section className={'lane ' + status} key={status}>
            <h3><i />{labels[status]}<span>{tasks.length}</span></h3>
            {!tasks.length && <div className="empty">
              <Icon name={status} />{empty[status]}
            </div>}
            {tasks.map(task => <TaskCard key={task.task_id} task={task} updated={updated} />)}
          </section>)}
      </div>}
    </section>
  </>;
}
