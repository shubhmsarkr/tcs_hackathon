import { Monitor, Smartphone, Users } from 'lucide-react';

const STATUS_BADGE = {
  GREEN: 'bg-green-50 text-[#15803D] border-green-200',
  YELLOW: 'bg-amber-50 text-[#B45309] border-amber-200',
  RED: 'bg-red-50 text-[#B91C1C] border-red-200',
};

const BORDER_ACCENT = {
  GREEN: 'border-t-4 border-t-[#15803D]',
  YELLOW: 'border-t-4 border-t-[#B45309]',
  RED: 'border-t-4 border-t-[#B91C1C]',
};

export default function CounterGrid({ counters }) {
  if (!counters || counters.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-500">
        No counter telemetry available for this branch.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {counters.map((counter) => {
        const badgeStyle = STATUS_BADGE[counter.status] || STATUS_BADGE.GREEN;
        const borderStyle = BORDER_ACCENT[counter.status] || BORDER_ACCENT.GREEN;
        return (
          <div
            key={counter.counter_id}
            className={`rounded-xl border border-slate-200 bg-white p-4 shadow-xs ${borderStyle}`}
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  {counter.counter_id}
                </div>
                <h3 className="text-sm font-semibold text-slate-900">{counter.counter_name}</h3>
              </div>
              <span className={`rounded border px-2 py-0.5 text-[11px] font-bold ${badgeStyle}`}>
                {counter.status}
              </span>
            </div>

            <div className="mt-4 flex items-baseline justify-between">
              <div>
                <div className="text-2xl font-bold text-slate-900 tabular-nums">
                  {counter.estimated_wait_mins}m
                </div>
                <div className="text-[11px] text-slate-500">Est. Wait Time</div>
              </div>
              <div className="text-right">
                <div className="text-lg font-bold text-slate-800 tabular-nums">
                  {counter.queue_length}
                </div>
                <div className="text-[11px] text-slate-500">In Queue</div>
              </div>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-600 tabular-nums">
              <span className="inline-flex items-center gap-1">
                <Users className="h-3.5 w-3.5 text-slate-400" />
                <span>{counter.active_staff} Staff</span>
              </span>
              <span className="inline-flex items-center gap-1">
                {counter.digitally_resolvable_count > 0 ? (
                  <>
                    <Smartphone className="h-3.5 w-3.5 text-[#EA580C]" />
                    <span className="font-medium text-slate-700">
                      {counter.digitally_resolvable_count} Routine
                    </span>
                  </>
                ) : (
                  <>
                    <Monitor className="h-3.5 w-3.5 text-slate-400" />
                    <span>Specialist</span>
                  </>
                )}
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
