import { Routes, Route, Navigate } from "react-router-dom";
import { RequireAuth } from "./Layout";
import Login from "./pages/Login";
import Overview from "./pages/Overview";
import Incidents from "./pages/Incidents";
import Investigation from "./pages/Investigation";
import Logs from "./pages/Logs";
import Infrastructure from "./pages/Infrastructure";
import Remediation from "./pages/Remediation";
import DemoLab from "./pages/DemoLab";
import Config from "./pages/Config";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<RequireAuth />}>
        <Route path="/" element={<Overview />} />
        <Route path="/incidents" element={<Incidents />} />
        <Route path="/investigation" element={<Investigation />} />
        <Route path="/investigation/:id" element={<Investigation />} />
        <Route path="/logs" element={<Logs />} />
        <Route path="/infrastructure" element={<Infrastructure />} />
        <Route path="/remediation" element={<Remediation />} />
        <Route path="/demo" element={<DemoLab />} />
        <Route path="/config" element={<Config />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
