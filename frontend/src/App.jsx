import { useState } from 'react';
import CustomerKiosk from './components/CustomerKiosk';
import ManagerDashboard from './components/ManagerDashboard';

export default function App() {
  const [view, setView] = useState('kiosk');

  return (
    <div style={{ fontFamily: 'sans-serif', minHeight: '100vh', background: '#f4f6f9' }}>
      <nav style={{ display: 'flex', justifyContent: 'space-between', padding: '1rem 2rem', background: '#0f172a', color: '#fff' }}>
        <strong>TCS SmartBranch AI</strong>
        <div style={{ display: 'flex', gap: '1rem' }}>
          <button onClick={() => setView('kiosk')} style={{ fontWeight: view === 'kiosk' ? 'bold' : 'normal' }}>
            Customer Token Kiosk
          </button>
          <button onClick={() => setView('manager')} style={{ fontWeight: view === 'manager' ? 'bold' : 'normal' }}>
            Manager Command Center
          </button>
        </div>
      </nav>
      <main style={{ padding: '1.5rem' }}>
        {view === 'kiosk' ? <CustomerKiosk /> : <ManagerDashboard />}
      </main>
    </div>
  );
}