import { ArrowRight, CheckCircle2, Loader2, MessageSquareWarning, Sparkles } from 'lucide-react';

const SEVERITY_BADGE = {
  HIGH: 'bg-red-50 text-[#B91C1C] border-red-200',
  MEDIUM: 'bg-amber-50 text-[#B45309] border-amber-200',
  LOW: 'bg-slate-100 text-slate-700 border-slate-200',
};

const PRIORITY_BADGE = {
  HIGH: 'bg-orange-50 text-[#EA580C] border-orange-200',
  MEDIUM: 'bg-amber-50 text-[#B45309] border-amber-200',
  LOW: 'bg-slate-100 text-slate-700 border-slate-200',
};

export default function ActionQueue({
  feedbackInsights,
  recommendations,
  appliedActionIds,
  applyingActionId,
  onApplyAction,
}) {
  const themes = feedbackInsights?.themes || [];
  const recs = recommendations || [];

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4 lg:col-span-5">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <MessageSquareWarning className="h-4 w-4 text-[#B45309]" />
            <h2 className="text-base font-semibold text-slate-900">Customer Feedback Themes</h2>
          </div>
          <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700 tabular-nums">
            {feedbackInsights?.negative_comment_count ?? 0} Low-CSAT Logs
          </span>
        </div>

        {themes.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
            No negative feedback themes detected for this branch.
          </div>
        ) : (
          <div className="space-y-3">
            {themes.map((item, idx) => (
              <div
                key={`${item.theme}-${idx}`}
                className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 space-y-1.5"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="text-sm font-semibold text-slate-900">{item.theme}</div>
                  <span
                    className={`shrink-0 rounded border px-1.5 py-0.5 text-[10px] font-bold ${
                      SEVERITY_BADGE[item.severity] || SEVERITY_BADGE.MEDIUM
                    }`}
                  >
                    {item.severity} ({item.mentions})
                  </span>
                </div>
                <p className="text-xs italic text-slate-600">&ldquo;{item.sample_quote}&rdquo;</p>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4 lg:col-span-7">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-[#EA580C]" />
            <h2 className="text-base font-semibold text-slate-900">
              AI Recommended Interventions
            </h2>
          </div>
          <span className="text-xs text-slate-500">One-Click Operational Dispatch</span>
        </div>

        {recs.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
            All counters are operating within normal wait-time thresholds. No immediate action needed.
          </div>
        ) : (
          <div className="space-y-3">
            {recs.map((rec) => {
              const isApplied = Boolean(rec.applied) || appliedActionIds.has(rec.action_id);
              const isApplying = applyingActionId === rec.action_id;

              return (
                <div
                  key={rec.action_id}
                  className="rounded-xl border border-slate-200 bg-white p-4 transition hover:border-slate-300"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="space-y-1 flex-1 min-w-[220px]">
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded border px-1.5 py-0.5 text-[10px] font-bold ${
                            PRIORITY_BADGE[rec.priority] || PRIORITY_BADGE.MEDIUM
                          }`}
                        >
                          {rec.priority}
                        </span>
                        <span className="text-[11px] font-semibold text-slate-500">
                          {rec.action_type}
                        </span>
                      </div>
                      <h3 className="text-sm font-bold text-slate-900">{rec.title}</h3>
                      <p className="text-xs text-slate-600">{rec.plain_english_reason}</p>
                    </div>

                    <div className="flex flex-col items-end gap-2">
                      <div className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-bold tabular-nums">
                        <span className="text-[#B91C1C]">{rec.projected_wait_before_mins}m</span>
                        <ArrowRight className="h-3.5 w-3.5 text-slate-400" />
                        <span className="text-[#15803D]">{rec.projected_wait_after_mins}m</span>
                      </div>

                      <button
                        type="button"
                        disabled={isApplied || isApplying}
                        onClick={() => onApplyAction(rec)}
                        className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                          isApplied
                            ? 'border border-green-200 bg-green-50 text-[#15803D] cursor-default'
                            : 'bg-[#EA580C] text-white hover:bg-[#C2410C] disabled:opacity-60'
                        }`}
                      >
                        {isApplying ? (
                          <>
                            <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            <span>Applying...</span>
                          </>
                        ) : isApplied ? (
                          <>
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            <span>Applied</span>
                          </>
                        ) : (
                          <span>Apply Action</span>
                        )}
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
