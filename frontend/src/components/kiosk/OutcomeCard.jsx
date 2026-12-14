import {
  ArrowRightLeft,
  CheckCircle2,
  Clock,
  Crown,
  ExternalLink,
  Maximize2,
  QrCode,
  ShieldCheck,
  Ticket,
} from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';
import { useState } from 'react';
import QRDeflectionModal from './QRDeflectionModal';

const DECISION_STYLES = {
  DIGITAL_DEFLECT: {
    label: 'DIGITAL SELF-SERVICE',
    badgeClass: 'bg-green-50 text-[#15803D] border-green-200',
    borderClass: 'border-l-4 border-l-[#15803D]',
    Icon: QrCode,
  },
  VIP_FAST_TRACK: {
    label: 'VIP FAST-TRACK',
    badgeClass: 'bg-orange-50 text-[#EA580C] border-orange-200',
    borderClass: 'border-l-4 border-l-[#EA580C]',
    Icon: Crown,
  },
  REDIRECT_BRANCH: {
    label: 'NEARBY BRANCH REDIRECT',
    badgeClass: 'bg-amber-50 text-[#B45309] border-amber-200',
    borderClass: 'border-l-4 border-l-[#B45309]',
    Icon: ArrowRightLeft,
  },
  STANDARD_QUEUE: {
    label: 'STANDARD QUEUE TOKEN',
    badgeClass: 'bg-slate-100 text-slate-800 border-slate-300',
    borderClass: 'border-l-4 border-l-[#0F172A]',
    Icon: Ticket,
  },
};

export default function OutcomeCard({ result }) {
  const [qrModalOpen, setQrModalOpen] = useState(false);

  if (!result) {
    return (
      <div className="flex h-full min-h-[260px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center">
        <ShieldCheck className="h-9 w-9 text-slate-300" />
        <h3 className="mt-3 text-base font-semibold text-slate-700">Awaiting Customer Request</h3>
        <p className="mt-1 max-w-sm text-sm text-slate-500">
          Submit a request or choose a quick-fill scenario to view the AI triage decision, token assignment, and explainable reasoning.
        </p>
      </div>
    );
  }

  const meta = DECISION_STYLES[result.decision] || DECISION_STYLES.STANDARD_QUEUE;
  const DecisionIcon = meta.Icon;

  return (
    <div className={`rounded-xl border border-slate-200 bg-white p-6 shadow-xs space-y-5 ${meta.borderClass}`}>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
        <span
          className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-bold tracking-wide ${meta.badgeClass}`}
        >
          <DecisionIcon className="h-3.5 w-3.5" />
          <span>{meta.label}</span>
        </span>
        <div className="flex items-center gap-3 text-xs text-slate-500 tabular-nums">
          <span>Ref: {result.triage_id}</span>
          <span>Service: {result.detected_service}</span>
        </div>
      </div>

      <div>
        <h3 className="text-xl font-bold text-slate-900">{result.headline}</h3>
        <p className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
          <span className="font-semibold text-slate-900">AI Reasoning: </span>
          {result.reasoning}
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Token</div>
          <div className="mt-1 text-lg font-bold text-slate-900 tabular-nums">
            {result.token_number || 'Self-Service'}
          </div>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Counter</div>
          <div className="mt-1 text-lg font-bold text-slate-900 tabular-nums">
            {result.assigned_counter_id || 'Mobile QR'}
          </div>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Branch Wait</div>
          <div className="mt-1 flex items-center gap-1 text-lg font-bold text-slate-900 tabular-nums">
            <Clock className="h-4 w-4 text-slate-400" />
            <span>{result.current_branch_wait_mins}m</span>
          </div>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Est. Resolution</div>
          <div className="mt-1 text-lg font-bold text-[#15803D] tabular-nums">
            {result.estimated_resolution_mins}m
          </div>
        </div>
      </div>

      {result.qr_payload && (
        <div className="flex flex-col items-center justify-between gap-4 rounded-xl border border-green-200 bg-green-50/60 p-4 sm:flex-row">
          <div className="flex items-center gap-4">
            <div className="rounded-lg border border-slate-200 bg-white p-2">
              <QRCodeSVG value={result.qr_payload} size={88} level="M" />
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                <CheckCircle2 className="h-4 w-4 text-[#15803D]" />
                <span>Physical Queue Bypassed</span>
              </div>
              <p className="text-xs text-slate-600">
                Scan QR code or open the self-service link on your mobile device. No branch queue slot was added.
              </p>
              <a
                href={result.qr_payload}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs font-semibold text-[#15803D] hover:underline"
              >
                <span>Launch Mobile Flow</span>
                <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setQrModalOpen(true)}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Maximize2 className="h-3.5 w-3.5" />
            <span>Enlarge QR</span>
          </button>
        </div>
      )}

      {result.redirect_branch && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-xs font-bold uppercase tracking-wider text-[#B45309]">
                Recommended Nearby Branch
              </div>
              <div className="mt-1 text-base font-bold text-slate-900">
                {result.redirect_branch.branch_name} ({result.redirect_branch.branch_id})
              </div>
            </div>
            <div className="flex items-center gap-4 text-sm font-semibold tabular-nums">
              <span className="text-slate-700">{result.redirect_branch.distance_km} km away</span>
              <span className="rounded-md bg-green-100 px-2.5 py-1 text-[#15803D]">
                {result.redirect_branch.wait_mins} min wait
              </span>
            </div>
          </div>
        </div>
      )}

      <div className="flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-500">
        <span>
          Queue state updated: <strong className="text-slate-700">{result.queue_updated ? 'Yes (Token Issued)' : 'No (Deflected)'}</strong>
        </span>
        <span>
          Digitally resolvable: <strong className="text-slate-700">{result.digitally_resolvable ? 'Yes' : 'No'}</strong>
        </span>
      </div>

      <QRDeflectionModal
        open={qrModalOpen}
        onClose={() => setQrModalOpen(false)}
        qrPayload={result.qr_payload}
        serviceName={result.detected_service}
        triageId={result.triage_id}
      />
    </div>
  );
}
