import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import AgentSetup from './pages/AgentSetup';
import KnowledgePage from './pages/knowledgePage';
import CallLogsPage from './pages/CallLogsPage';
import Sidebar from './components/SideBar';
import SetupWizard from './pages/SetUpWizard';
import './index.css';

export default function App() {
  const [company, setCompany] = useState(null);

  useEffect(() => {
    const saved = localStorage.getItem('company');
    if (saved) setCompany(JSON.parse(saved));
  }, []);

  if (!company) {
    return <SetupWizard onComplete={(c) => {
      localStorage.setItem('company', JSON.stringify(c));
      setCompany(c);
    }} />;
  }

  return (
    <BrowserRouter>
      <div className="app-shell">
        <Sidebar company={company} onLogout={() => {
          localStorage.removeItem('company');
          setCompany(null);
        }} />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<Dashboard company={company} />} />
            <Route path="/agents" element={<AgentSetup company={company} />} />
            <Route path="/knowledge" element={<KnowledgePage company={company} />} />
            <Route path="/calls" element={<CallLogsPage company={company} />} />
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
