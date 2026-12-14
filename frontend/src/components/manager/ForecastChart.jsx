import { TrendingUp } from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const PRESSURE_STYLES = {
  NORMAL: 'bg-green-50 text-[#15803D] border-green-200',
  ELEVATED: 'bg-amber-50 text-[#B45309] border-amber-200',
  CRITICAL: 'bg-red-50 text-[#B91C1C] border-red-200',
};

export default function ForecastChart({ forecast }) {
  if (!forecast || forecast.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-500">
        2-hour load forecast data is not available yet.
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
        <div className="flex items-center gap-2">
          <TrendingUp className="h-4 w-4 text-[#EA580C]" />
          <h2 className="text-base font-semibold text-slate-900">
            2-Hour Load &amp; Wait-Time Forecast
          </h2>
        </div>
        <span className="text-xs text-slate-500">RandomForest 30-min Intervals</span>
      </div>

      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={forecast} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
            <defs>
              <linearGradient id="waitGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#EA580C" stopOpacity={0.28} />
                <stop offset="95%" stopColor="#EA580C" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
            <XAxis dataKey="time_label" tick={{ fontSize: 12, fill: '#475569' }} />
            <YAxis tick={{ fontSize: 12, fill: '#475569' }} unit="m" />
            <Tooltip
              contentStyle={{
                backgroundColor: '#FFFFFF',
                borderColor: '#E2E8F0',
                borderRadius: '8px',
                fontSize: '12px',
              }}
              formatter={(value, name) => [
                name === 'predicted_wait_mins' ? `${value} mins` : `${value} visitors`,
                name === 'predicted_wait_mins' ? 'Predicted Wait' : 'Predicted Visitors',
              ]}
            />
            <Area
              type="monotone"
              dataKey="predicted_wait_mins"
              stroke="#EA580C"
              strokeWidth={2.5}
              fill="url(#waitGradient)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        {forecast.map((slot) => {
          const badge = PRESSURE_STYLES[slot.pressure_level] || PRESSURE_STYLES.NORMAL;
          return (
            <div
              key={slot.time_label}
              className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-1"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-700">{slot.time_label}</span>
                <span className={`rounded border px-1.5 py-0.5 text-[10px] font-bold ${badge}`}>
                  {slot.pressure_level}
                </span>
              </div>
              <div className="text-base font-bold text-slate-900 tabular-nums">
                {slot.predicted_wait_mins}m wait
              </div>
              <div className="text-xs text-slate-500 tabular-nums">
                {slot.predicted_visitors} visitors
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
