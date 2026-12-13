import { BrowserRouter, Route, Routes } from 'react-router-dom';
import DispatchPage from '@/pages/DispatchPage';
import NotesPage from '@/pages/NotesPage';

export default function App() {
  return <BrowserRouter>
    <Routes>
      <Route path="/example" element={<NotesPage />} />
      <Route path="*" element={<DispatchPage />} />
    </Routes>
  </BrowserRouter>;
}
