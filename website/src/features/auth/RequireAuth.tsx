import { Navigate, Outlet, useLocation } from 'react-router';
import { getToken } from '../../shared/api/token';

// Wraps the private routes: without a token, send the user to /login and remember where they were going.
export function RequireAuth() {
  const location = useLocation();

  if (!getToken()) return <Navigate to="/login" replace state={{ from: location }} />;

  return <Outlet />;
}
