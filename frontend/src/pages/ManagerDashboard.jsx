import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Loader2,
  RefreshCw,
  Smartphone,
  Users,
  UserCheck,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import {
  applyManagerAction,
  extractApiError,
  getBranches,
  getManagerDashboard,
  simulateDisruption,
} from '../api/client';
import ActionQueue from '../components/manager/ActionQueue';
import CounterGrid from '../components/manager/CounterGrid';
import ForecastChart from '../components/manager/ForecastChart';
import SimulatorBar from '../components/manager/SimulatorBar';

const BRANCH_STATUS_STYLE = {
  NORMAL: 'bg-green-50 text-[#15803D] border-green-200',
  ELEVATED: 'bg-amber-50 text-[#B45309] border-amber-200',
  CRITICAL: 'bg-red-50 text-[#B91C1C] border-red-200',
};

const DEFAULT_BRANCH_IDS = [
  { branch_id: 'BR_01', branch_name: 'MG Road Main Branch' },
  { branch_id: 'BR_02', branch_name: 'Tech Park Express Branch' },
  { branch_id: 'BR_03', branch_name: 'West Market Branch' },
];

export default function ManagerDashboard() {
  const [branchId, setBranchId] = useState('BR_01');
  const [branches, setBranches] = useState(DEFAULT_BRANCH_IDS);
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [bannerMessage, setBannerMessage] = useState('');
  const [applyingActionId, setApplyingActionId] = useState('');
  const [appliedActionIds, setAppliedActionIds] = useState(() => new Set());
  const [simulatingScenario, setSimulatingScenario] = useState('');

  const fetchDashboard = useCallback(
    async (silent = false) => {
      if (!silent) {
        setLoading(true);
      }
      try {
        const [dashData, branchesData] = await Promise.all([
          getManagerDashboard(branchId),
          getBranches().catch(() => null),
        ]);
        setDashboard(dashData);
        if (branchesData?.branches?.length) {
          setBranches(branchesData.branches);
        }
        setError('');
      } catch (err) {
        setError(extractApiError(err, 'Failed to load manager dashboard.'));
      } finally {
        if (!silent) {
          setLoading(false);
        }
      }
    },
    [branchId]
  );

  useEffect(() => {
    fetchDashboard(false);
    const interval = setInterval(() => {
      fetchDashboard(true);
    }, 3000);
    return () => clearInterval(interval);
  }, [fetchDashboard]);

  const handleApplyAction = async (rec) => {
    setApplyingActionId(rec.action_id);
    setError('');
    try {
      const res = await applyManagerAction({
        branch_id: branchId,
        action_id: rec.action_id,
        action_type: rec.action_type,
        params: rec.params || {},
      });
      setAppliedActionIds((prev) => {
        const next = new Set(prev);
        next.add(rec.action_id);
        return next;
      });
      setBannerMessage(
        `${res.summary} Branch avg wait: ${res.avg_wait_before_mins}m -> ${res.avg_wait_after_mins}m.`
      );
      await fetchDashboard(true);
    } catch (err) {
      setError(extractApiError(err, 'Failed to apply recommended action.'));
    } finally {
      setApplyingActionId('');
    }
  };

  const handleSimulate = async (scenario) => {
    setSimulatingScenario(scenario);
    setError('');
    try {
      const res = await simulateDisruption({
        branch_id: branchId,
        scenario,
      });
      if (scenario === 'RESET') {
        setAppliedActionIds(new Set());
      }
      setBannerMessage(`${res.message} New branch avg wait: ${res.new_avg_wait_mins}m.`);
      await fetchDashboard(true);
    } catch (err) {
      setError(extractApiError(err, 'Failed to execute simulation scenario.'));
    } finally {
      setSimulatingScenario('');
    }
  };

  const kpis = dashboard?.kpis;
  const statusStyle = BRANCH_STATUS_STYLE[kpis?.branch_status] || BRANCH_STATUS_STYLE.NORMAL;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Branch Operations Command Center
          </h1>
          <p className="text-sm text-slate-500">
            Live queue telemetry, 2-hour RandomForest load forecast, and one-click AI interventions (3s live sync).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {branches.map((b) => {
            const active = b.branch_id === branchId;
            return (
              <button
                key={b.branch_id}
                type="button"
                onClick={() => {
                  setBranchId(b.branch_id);
                  setBannerMessage('');
                }}
                className={`rounded-lg border px-3.5 py-2 text-xs font-semibold transition ${
                  active
                    ? 'border-[#0F172A] bg-[#0F172A] text-white'
                    : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                }`}
              >
                {b.branch_id} - {b.branch_name}
              </button>
            );
          })}
          <button
            type="button"
            onClick={() => fetchDashboard(false)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Sync</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-[#B91C1C]">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {bannerMessage && (
        <div className="flex items-center gap-2 rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm font-medium text-[#15803D]">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{bannerMessage}</span>
        </div>
      )}

      {loading && !dashboard ? (
        <div className="flex min-h-[320px] flex-col items-center justify-center rounded-xl border border-slate-200 bg-white p-8 text-slate-500">
          <Loader2 className="h-8 w-8 animate-spin text-[#EA580C]" />
          <p className="mt-3 text-sm font-medium">Loading live branch telemetry and AI forecast...</p>
        </div>
      ) : !dashboard ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
          No dashboard state returned for {branchId}.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Average Wait Time
                </span>
                <span className={`rounded border px-2 py-0.5 text-[10px] font-bold ${statusStyle}`}>
                  {kpis.branch_status}
                </span>
              </div>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold text-slate-900 tabular-nums">
                  {kpis.avg_wait_mins}m
                </span>
                <span className="text-xs text-slate-500 tabular-nums">
                  Peak: {kpis.predicted_peak_wait_mins}m
                </span>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Total Queue
                </span>
                <Users className="h-4 w-4 text-slate-400" />
              </div>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold text-slate-900 tabular-nums">
                  {kpis.total_waiting}
                </span>
                <span className="text-xs text-slate-500 tabular-nums">
                  VIP waiting: {kpis.vip_waiting}
                </span>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Digital Deflections Today
                </span>
                <Smartphone className="h-4 w-4 text-[#15803D]" />
              </div>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold text-[#15803D] tabular-nums">
                  {kpis.digital_deflections_today}
                </span>
                <span className="text-xs text-slate-500">Bypassed physical line</span>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Active Staff On Duty
                </span>
                <UserCheck className="h-4 w-4 text-slate-400" />
              </div>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold text-slate-900 tabular-nums">
                  {kpis.active_staff}
                </span>
                <span className="inline-flex items-center gap-1 text-xs text-slate-500 tabular-nums">
                  <Clock className="h-3 w-3" />
                  <span>Updated {dashboard.last_updated?.slice(11, 19)}Z</span>
                </span>
              </div>
            </div>
          </div>

          <CounterGrid counters={dashboard.counters} />

          <ForecastChart forecast={dashboard.forecast_2h} />

          <ActionQueue
            feedbackInsights={dashboard.feedback_insights}
            recommendations={dashboard.recommendations}
            appliedActionIds={appliedActionIds}
            applyingActionId={applyingActionId}
            onApplyAction={handleApplyAction}
          />

          <SimulatorBar
            activeScenarios={dashboard.active_scenarios}
            recentEvents={dashboard.recent_kiosk_events}
            simulatingScenario={simulatingScenario}
            onSimulate={handleSimulate}
          />
        </>
      )}
    </div>
  );
}
