import { Activity, Building, LayoutDashboard, Ticket } from 'lucide-react';
import { useEffect, useState } from 'react';
import { BrowserRouter, Navigate, NavLink, Route, Routes } from 'react-router-dom';
import { getHealth } from './api/client';
import CustomerKiosk from './pages/CustomerKiosk';
import ManagerDashboard from './pages/ManagerDashboard';

function TopNav({ health }) {
  const linkClass = ({ isActive }) =>
    `inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
      isActive
        ? 'bg-[#EA580C] text-white'
        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
    }`;

  return (
    <header className="border-b border-slate-800 bg-[#0F172A] text-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#EA580C] text-white">
            <Building className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wide text-white">SmartBranch AI</div>
            <div className="text-[11px] text-slate-400">
              Branch Service Load &amp; Experience Optimizer
            </div>
          </div>
        </div>

        <nav className="flex items-center gap-2">
          <NavLink to="/kiosk" className={linkClass}>
            <Ticket className="h-4 w-4" />
            <span>Customer Kiosk</span>
          </NavLink>
          <NavLink to="/manager" className={linkClass}>
            <LayoutDashboard className="h-4 w-4" />
            <span>Manager Command Center</span>
          </NavLink>
        </nav>

        <div className="flex items-center gap-2 text-xs">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${
              health?.status === 'ok'
                ? 'border-green-800 bg-green-950/60 text-green-300'
                : 'border-slate-700 bg-slate-800 text-slate-300'
            }`}
          >
            <Activity className="h-3.5 w-3.5" />
            <span>
              {health?.status === 'ok'
                ? health.demo_mode
                  ? 'API Connected (DEMO)'
                  : 'API Connected (LIVE)'
                : 'API Standby'}
            </span>
          </span>
        </div>
      </div>
    </header>
  );
}

export default function App() {
  const [health, setHealth] = useState(null);

  useEffect(() => {
    let active = true;
    getHealth()
      .then((data) => {
        if (active) {
          setHealth(data);
        }
      })
      .catch(() => {
        if (active) {
          setHealth(null);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
        <TopNav health={health} />
        <main className="px-4 py-6 sm:px-6">
          <Routes>
            <Route path="/kiosk" element={<CustomerKiosk />} />
            <Route path="/manager" element={<ManagerDashboard />} />
            <Route path="*" element={<Navigate to="/kiosk" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
