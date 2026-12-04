import { createContext, useContext, useState, ReactNode } from "react";
import api from "./api";

interface AuthState {
  token: string | null;
  username: string | null;
  role: string | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(localStorage.getItem("basispulse_token"));
  const [username, setUsername] = useState<string | null>(localStorage.getItem("basispulse_username"));
  const [role, setRole] = useState<string | null>(localStorage.getItem("basispulse_role"));

  const login = async (u: string, p: string) => {
    const { data } = await api.post("/auth/login", { username: u, password: p });
    localStorage.setItem("basispulse_token", data.access_token);
    localStorage.setItem("basispulse_username", data.username);
    localStorage.setItem("basispulse_role", data.role);
    setToken(data.access_token);
    setUsername(data.username);
    setRole(data.role);
  };

  const logout = () => {
    localStorage.removeItem("basispulse_token");
    localStorage.removeItem("basispulse_username");
    localStorage.removeItem("basispulse_role");
    setToken(null);
    setUsername(null);
    setRole(null);
  };

  return (
    <AuthContext.Provider value={{ token, username, role, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth outside provider");
  return ctx;
}
