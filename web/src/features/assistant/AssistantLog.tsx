import { useAppSelector } from '@/store/hooks';
import { utc } from '../tasks/types';
import type { Entry } from './assistantSlice';

function summary(entry: Entry) {
  if (entry.intent.action === 'unsupported') return 'Unsupported request';
  if (entry.intent.action === 'find') return 'Search only';
  if (!entry.proposed_ids.length) return 'No tasks eligible for requeue';
  const label = entry.intent.item_keyword ? 'Candidates' : 'Proposed for requeue';
  return label + ' · Task IDs ' + entry.proposed_ids.join(', ');
}

export default function AssistantLog() {
  const { log, logError } = useAppSelector(s => s.assistant);
  return <details className="log">
    <summary>Recent activity</summary>
    {logError ? <p role="alert">Could not load the log.</p> :
      !log.length && <p>No questions yet.</p>}
    {log.map(entry => <div className="entry" key={entry.log_id}>
      <time>{utc(entry.created_at)}</time> · <b>{entry.question}</b>
      <div>{summary(entry)}</div>
      {entry.confirmed_at && <div>Requeued task IDs {entry.confirmed_ids.join(', ') || 'None'}</div>}
    </div>)}
  </details>;
}
