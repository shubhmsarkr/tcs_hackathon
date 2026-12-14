import { Activity, AlertTriangle, Cpu, Flame, Loader2, RotateCcw, UserMinus } from 'lucide-react';

const SCENARIOS = [
  { id: 'LUNCH_SURGE', label: 'Lunch Surge (+15)', Icon: Flame },
  { id: 'STAFF_SHORTAGE', label: 'Staff Shortage (-1)', Icon: UserMinus },
  { id: 'SCANNER_SLOWDOWN', label: 'Scanner Slowdown (1.4x)', Icon: Cpu },
  { id: 'RESET', label: 'Reset Baseline', Icon: RotateCcw },
];

export default function SimulatorBar({
  activeScenarios,
  recentEvents,
  simulatingScenario,
  onSimulate,
}) {
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4 lg:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-[#EA580C]" />
            <h2 className="text-base font-semibold text-slate-900">Disruption Simulator</h2>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            {(activeScenarios || []).length === 0 ? (
              <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                Baseline State
              </span>
            ) : (
              activeScenarios.map((sc) => (
                <span
                  key={sc}
                  className="rounded border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-bold text-[#B45309]"
                >
                  {sc}
                </span>
              ))
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          {SCENARIOS.map(({ id, label, Icon }) => {
            const isBusy = simulatingScenario === id;
            const isReset = id === 'RESET';
            return (
              <button
                key={id}
                type="button"
                disabled={Boolean(simulatingScenario)}
                onClick={() => onSimulate(id)}
                className={`inline-flex items-center justify-center gap-1.5 rounded-lg border px-3 py-2.5 text-xs font-semibold transition disabled:opacity-50 ${
                  isReset
                    ? 'border-slate-300 bg-slate-900 text-white hover:bg-slate-800'
                    : 'border-slate-200 bg-slate-50 text-slate-800 hover:border-[#EA580C] hover:bg-orange-50'
                }`}
              >
                {isBusy ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Icon className="h-3.5 w-3.5" />
                )}
                <span>{label}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-3 lg:col-span-5">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-[#0F172A]" />
            <h2 className="text-base font-semibold text-slate-900">Recent Kiosk Events</h2>
          </div>
          <span className="text-xs text-slate-500 tabular-nums">
            {(recentEvents || []).length} events
          </span>
        </div>

        {!recentEvents || recentEvents.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
            No live kiosk triage events recorded yet. Submit a check-in from Customer Kiosk.
          </div>
        ) : (
          <div className="max-h-44 space-y-2 overflow-y-auto pr-1">
            {recentEvents.map((ev) => (
              <div
                key={ev.triage_id}
                className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
              >
                <div className="space-y-0.5">
                  <div className="font-semibold text-slate-800">{ev.decision}</div>
                  <div className="text-[11px] text-slate-500">
                    {ev.detected_service} • {ev.timestamp}
                  </div>
                </div>
                <span className="rounded bg-white px-2 py-0.5 font-bold text-slate-700 border border-slate-200 tabular-nums">
                  {ev.token_number || 'QR'}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
