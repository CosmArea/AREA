import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router';
import { tokenStore } from './api';

interface Auth {
  token: string | null;
  logIn: (token: string) => void;
  logOut: () => void;
}

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState(tokenStore.get);
  const logIn = useCallback((value: string) => {
    tokenStore.set(value);
    setToken(value);
  }, []);
  const logOut = useCallback(() => {
    tokenStore.clear();
    setToken(null);
  }, []);
  const auth = useMemo(() => ({ token, logIn, logOut }), [token, logIn, logOut]);
  return <AuthContext value={auth}>{children}</AuthContext>;
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error('useAuth outside AuthProvider');
  return auth;
}

// Sends a visitor without a token to the login page, then back where they were going.
export function RequireAuth({ children }: { children: ReactNode }) {
  const { token } = useAuth();
  const location = useLocation();
  if (!token) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return children;
}
