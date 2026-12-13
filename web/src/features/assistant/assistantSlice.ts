import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';
import { api } from '@/api/client';
import { explain } from '@/api/messages';
import { fetchTasks } from '../tasks/tasksSlice';
import type { Task } from '../tasks/types';

type Answer = {
  log_id: number; answer: string; matches: (Task & { reason?: string | null; expired_picker?: string; delayed?: boolean })[];
  proposed_task_ids: string[]; needs_selection: boolean;
};
export type Entry = {
  log_id: number; question: string; created_at: string;
  proposed_ids: string[]; intent: { action: string; item_keyword: string | null };
  confirmed_at: string | null; confirmed_ids: string[];
};
type Selection = { log_id: number; task_ids: string[] };
type Receipt = { requeued_task_ids: string[]; skipped_task_ids: string[] };
type State = {
  answer: Answer | null; receipt: Receipt | null; log: Entry[];
  busy: boolean; error: string; logError: boolean; request: string;
};

export const history = createAsyncThunk('assistant/log', () => api.get<Entry[]>('/assistant/log'));
export const ask = createAsyncThunk('assistant/ask', async (message: string, { dispatch }) => {
  const answer = await api.post<Answer>('/assistant/ask', { message });
  dispatch(history());
  return answer;
});
export const confirmSelection = createAsyncThunk('assistant/confirm', async (body: Selection, { dispatch }) => {
  const receipt = await api.post<Receipt>('/assistant/confirm', body);
  dispatch(fetchTasks());
  dispatch(history());
  return receipt;
});

const slice = createSlice({
  name: 'assistant',
  initialState: {
    answer: null, receipt: null, log: [], busy: false, error: '', logError: false, request: '',
  } as State,
  reducers: {
    clearAnswer(s) { s.answer = null; s.receipt = null; s.error = ''; },
  },
  extraReducers: b => {
    b.addCase(history.pending, (s, a) => { s.request = a.meta.requestId; })
      .addCase(history.fulfilled, (s, a) => {
        if (a.meta.requestId !== s.request) return;
        s.log = a.payload.slice(0, 4);
        s.logError = false;
      })
      .addCase(history.rejected, s => { s.logError = true; })
      .addCase(ask.pending, s => {
        s.busy = true; s.error = ''; s.answer = null; s.receipt = null;
      })
      .addCase(ask.fulfilled, (s, a) => { s.busy = false; s.answer = a.payload; })
      .addCase(ask.rejected, (s, a) => { s.busy = false; s.error = explain(a.error.message); })
      .addCase(confirmSelection.pending, s => { s.busy = true; s.error = ''; })
      .addCase(confirmSelection.fulfilled, (s, a) => {
        s.busy = false; s.receipt = a.payload; s.answer = null;
      })
      .addCase(confirmSelection.rejected, (s, a) => {
        s.busy = false; s.error = explain(a.error.message);
      });
  },
});

export const { clearAnswer } = slice.actions;
export default slice.reducer;
