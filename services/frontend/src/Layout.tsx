import { NavLink, Navigate, Outlet, useLocation } from "react-router-dom";
import {
  Activity, AlertTriangle, BrainCircuit, Database, FlaskConical,
  LayoutDashboard, ListOrdered, LogOut, ScrollText, Server, Settings, ShieldCheck,
} from "lucide-react";
import { useAuth } from "./auth";

const NAV = [
  { to: "/", label: "Operations Overview", icon: LayoutDashboard },
  { to: "/incidents", label: "Incident Management", icon: AlertTriangle },
  { to: "/investigation", label: "Investigation & RCA", icon: BrainCircuit },
  { to: "/logs", label: "Live Logs", icon: ScrollText },
  { to: "/infrastructure", label: "Infrastructure Health", icon: Server },
  { to: "/remediation", label: "Remediation & Audit", icon: ShieldCheck },
  { to: "/demo", label: "Controlled Demo Lab", icon: FlaskConical },
  { to: "/config", label: "System Configuration", icon: Settings },
];

export default function Layout() {
  const { username, role, logout } = useAuth();
  const location = useLocation();
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">BP</div>
          <div>
            <div className="name">BasisPulse AI</div>
            <span className="tag">Monitor · Investigate · Diagnose · Recover</span>
          </div>
        </div>
        {NAV.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.to === "/"} className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}>
            <n.icon /> {n.label}
          </NavLink>
        ))}
        <div className="footer">
          <div>Signed in: <strong>{username}</strong> ({role})</div>
          <div style={{ marginTop: 8 }}>
            <button className="btn secondary" style={{ width: "100%" }} onClick={logout}>
              <LogOut size={14} style={{ marginRight: 6, verticalAlign: "-2px" }} /> Sign out
            </button>
          </div>
          <div style={{ marginTop: 10 }}>Local-first · ₹0 · No paid APIs</div>
        </div>
      </aside>
      <main className="main" key={location.pathname}>
        <Outlet />
      </main>
    </div>
  );
}

export function RequireAuth() {
  const { token } = useAuth();
  const location = useLocation();
  if (!token) return <Navigate to="/login" state={{ from: location }} replace />;
  return <Layout />;
}

export function Badges() {
  return null;
}

export { Activity, Database, ListOrdered };
