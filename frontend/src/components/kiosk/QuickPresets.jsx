import { Zap } from 'lucide-react';

const PRESETS = [
  {
    id: 'mobile_cheque',
    label: 'Update mobile number & cheque book',
    tier: 'REGULAR',
    text: 'I want to update my mobile number and request a new cheque book',
  },
  {
    id: 'vip_loan',
    label: 'VIP 50L business loan advisory',
    tier: 'VIP',
    text: 'Need 50 Lakh business loan advisory',
  },
  {
    id: 'cash_deposit',
    label: 'Cash deposit at teller',
    tier: 'REGULAR',
    text: 'I need to deposit cash at the teller counter',
  },
  {
    id: 'passbook',
    label: 'Passbook print & statement',
    tier: 'SENIOR',
    text: 'I need a passbook update and 6-month account statement',
  },
];

export default function QuickPresets({ onSelectPreset, disabled }) {
  return (
    <div className="space-y-2">
      <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
        <Zap className="h-3.5 w-3.5 text-[#EA580C]" />
        <span>Quick-Fill Scenarios</span>
      </div>
      <div className="flex flex-wrap gap-2">
        {PRESETS.map((preset) => (
          <button
            key={preset.id}
            type="button"
            disabled={disabled}
            onClick={() => onSelectPreset(preset)}
            className="rounded-md border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-[#EA580C] hover:bg-orange-50 hover:text-slate-900 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {preset.label}
          </button>
        ))}
      </div>
    </div>
  );
}
