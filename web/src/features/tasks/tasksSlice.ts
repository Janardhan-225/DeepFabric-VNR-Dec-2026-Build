import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';
import { api } from '@/api/client';
import type { Task } from './types';

type State = { items: Task[]; updated: string; error: boolean; request: string };

export const fetchTasks = createAsyncThunk('tasks/list', async (_mode: 'poll' | void) => {
  let updated = '';
  const items = await api.get<Task[]>('/tasks', response => {
    updated = response.headers.get('X-Dispatch-Time') ?? '';
  });
  return { items, updated };
}, {
  condition(mode, { getState }) {
    const { tasks } = getState() as { tasks: State };
    return mode !== 'poll' || !tasks.request;
  },
});

type Change = { path: string; body?: Record<string, string> };
export const changeTask = createAsyncThunk('tasks/change', async ({ path, body }: Change, { dispatch }) => {
  try {
    return await api.post<Task | undefined>('/tasks' + path, body);
  } finally {
    dispatch(fetchTasks());
  }
});

const slice = createSlice({
  name: 'tasks',
  initialState: { items: [], updated: '', error: false, request: '' } as State,
  reducers: {},
  extraReducers: b => {
    b.addCase(fetchTasks.pending, (s, a) => { s.request = a.meta.requestId; })
      .addCase(fetchTasks.fulfilled, (s, a) => {
        if (s.request !== a.meta.requestId) return;
        s.request = '';
        s.items = a.payload.items;
        s.updated = a.payload.updated;
        s.error = false;
      })
      .addCase(fetchTasks.rejected, (s, a) => {
        if (s.request !== a.meta.requestId) return;
        s.request = '';
        s.error = true;
      });
  },
});

export default slice.reducer;
