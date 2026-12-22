import { Route, Routes } from 'react-router';
import { Layout } from './layouts/Layout';
import { HomePage } from './home/HomePage';
import { NotFoundPage } from './home/NotFoundPage';

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
