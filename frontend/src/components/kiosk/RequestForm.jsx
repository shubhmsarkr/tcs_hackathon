import { Building2, Loader2, Send, UserCheck } from 'lucide-react';
import QuickPresets from './QuickPresets';

const TIERS = [
  { value: 'REGULAR', label: 'Regular' },
  { value: 'SENIOR', label: 'Senior Citizen' },
  { value: 'VIP', label: 'VIP / Wealth' },
];

const FALLBACK_BRANCHES = [
  { branch_id: 'BR_01', branch_name: 'MG Road Main Branch' },
  { branch_id: 'BR_02', branch_name: 'Tech Park Express Branch' },
  { branch_id: 'BR_03', branch_name: 'West Market Branch' },
];

export default function RequestForm({
  branches,
  branchId,
  onBranchChange,
  customerTier,
  onTierChange,
  requestText,
  onRequestTextChange,
  onSelectPreset,
  onSubmit,
  loading,
}) {
  const branchOptions = branches.length > 0 ? branches : FALLBACK_BRANCHES;

  return (
    <form
      onSubmit={onSubmit}
      className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs space-y-5"
    >
      <div className="border-b border-slate-100 pb-4">
        <h2 className="text-lg font-semibold text-slate-900">Smart Gatekeeper Check-In</h2>
        <p className="mt-1 text-sm text-slate-500">
          Describe your banking request in plain language for instant routing, self-service deflection, or priority token issuance.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label
            htmlFor="kiosk-branch"
            className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-600"
          >
            <Building2 className="h-3.5 w-3.5 text-slate-500" />
            <span>Select Branch</span>
          </label>
          <select
            id="kiosk-branch"
            value={branchId}
            onChange={(e) => onBranchChange(e.target.value)}
            disabled={loading}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-[#EA580C] focus:outline-none"
          >
            {branchOptions.map((b) => (
              <option key={b.branch_id} value={b.branch_id}>
                {b.branch_id} - {b.branch_name}
                {typeof b.avg_wait_mins === 'number' ? ` (${b.avg_wait_mins}m wait)` : ''}
              </option>
            ))}
          </select>
        </div>

        <div>
          <span className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-600">
            <UserCheck className="h-3.5 w-3.5 text-slate-500" />
            <span>Customer Tier</span>
          </span>
          <div className="grid grid-cols-3 gap-2">
            {TIERS.map((tier) => {
              const active = customerTier === tier.value;
              return (
                <button
                  key={tier.value}
                  type="button"
                  disabled={loading}
                  onClick={() => onTierChange(tier.value)}
                  className={`rounded-lg border px-2.5 py-2.5 text-xs font-semibold transition ${
                    active
                      ? 'border-[#0F172A] bg-[#0F172A] text-white'
                      : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {tier.label}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      <div>
        <label
          htmlFor="kiosk-request"
          className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-600"
        >
          How can we help you today?
        </label>
        <textarea
          id="kiosk-request"
          rows={3}
          value={requestText}
          onChange={(e) => onRequestTextChange(e.target.value)}
          disabled={loading}
          placeholder="Example: I want to update my mobile number and request a new cheque book"
          className="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#EA580C] focus:outline-none"
        />
      </div>

      <QuickPresets onSelectPreset={onSelectPreset} disabled={loading} />

      <div className="flex items-center justify-end border-t border-slate-100 pt-4">
        <button
          type="submit"
          disabled={loading || !requestText.trim()}
          className="inline-flex items-center gap-2 rounded-lg bg-[#EA580C] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#C2410C] disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Routing Request...</span>
            </>
          ) : (
            <>
              <Send className="h-4 w-4" />
              <span>Route &amp; Issue Pass</span>
            </>
          )}
        </button>
      </div>
    </form>
  );
}
