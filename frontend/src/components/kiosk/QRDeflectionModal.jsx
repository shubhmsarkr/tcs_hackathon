import { ExternalLink, QrCode, X } from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';

export default function QRDeflectionModal({ open, onClose, qrPayload, serviceName, triageId }) {
  if (!open || !qrPayload) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
        <div className="flex items-start justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <QrCode className="h-5 w-5 text-[#15803D]" />
            <h3 className="text-base font-semibold text-slate-900">Mobile Self-Service Pass</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close QR modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-5 flex flex-col items-center text-center">
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <QRCodeSVG value={qrPayload} size={184} level="M" />
          </div>
          <p className="mt-4 text-sm font-medium text-slate-800">
            Scan with your phone camera to complete {serviceName?.replaceAll('_', ' ')} in ~2 minutes.
          </p>
          <p className="mt-1 text-xs text-slate-500">Reference ID: {triageId}</p>
          <a
            href={qrPayload}
            target="_blank"
            rel="noreferrer"
            className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <span>Open Self-Service Link</span>
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>
    </div>
  );
}
