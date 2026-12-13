import { useEffect } from 'react';
import Icon from '@/Icon';
import { useAppDispatch, useAppSelector } from '@/store/hooks';
import HealthBadge from '@/features/health/HealthBadge';
import { fetchHealth } from '@/features/health/healthSlice';
import { fetchTasks } from '@/features/tasks/tasksSlice';
import { utc } from '@/features/tasks/types';
import TaskBoard from '@/features/tasks/TaskBoard';
import CreateTaskForm from '@/features/tasks/CreateTaskForm';
import ScannerPanel from '@/features/tasks/ScannerPanel';
import AssistantBox from '@/features/assistant/AssistantBox';

export default function DispatchPage() {
  const dispatch = useAppDispatch();
  const updated = useAppSelector(s => s.tasks.updated);

  useEffect(() => {
    dispatch(fetchTasks());
    const timer = window.setInterval(() => {
      dispatch(fetchTasks('poll'));
      dispatch(fetchHealth());
    }, 3000);
    return () => window.clearInterval(timer);
  }, [dispatch]);

  return <>
    <header><div className="wrap row">
      <span className="logo"><Icon name="box" /></span>
      <h1>Pick Dispatch</h1>
      <span className="subtitle">Floor supervisor</span>
      <HealthBadge />
      <span className="updated">{updated && 'Last updated ' + utc(updated)}</span>
    </div></header>
    <main className="wrap">
      <TaskBoard />
      <aside>
        <CreateTaskForm />
        <ScannerPanel />
      </aside>
      <AssistantBox />
    </main>
  </>;
}
