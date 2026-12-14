import { AlertCircle, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { extractApiError, getBranches, triageCustomer } from '../api/client';
import OutcomeCard from '../components/kiosk/OutcomeCard';
import RequestForm from '../components/kiosk/RequestForm';

export default function CustomerKiosk() {
  const [branches, setBranches] = useState([]);
  const [branchesLoading, setBranchesLoading] = useState(true);
  const [branchId, setBranchId] = useState('BR_01');
  const [customerTier, setCustomerTier] = useState('REGULAR');
  const [requestText, setRequestText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const loadBranches = useCallback(async () => {
    setBranchesLoading(true);
    try {
      const data = await getBranches();
      setBranches(data?.branches || []);
    } catch {
      // RequestForm falls back to static branch IDs if backend is starting up.
    } finally {
      setBranchesLoading(false);
    }
  }, []);

  useEffect(() => {
    loadBranches();
  }, [loadBranches]);

  const handleSelectPreset = (preset) => {
    setCustomerTier(preset.tier);
    setRequestText(preset.text);
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!requestText.trim()) {
      return;
    }
    setLoading(true);
    setError('');
    try {
      const response = await triageCustomer({
        branch_id: branchId,
        customer_tier: customerTier,
        request_text: requestText.trim(),
      });
      setResult(response);
      loadBranches();
    } catch (err) {
      setError(extractApiError(err, 'Unable to process triage request.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Customer Self-Service &amp; Smart Gatekeeper Kiosk
          </h1>
          <p className="text-sm text-slate-500">
            Instant intent classification, digital self-service deflection, VIP priority routing, and cross-branch load balancing.
          </p>
        </div>
        <button
          type="button"
          onClick={loadBranches}
          disabled={branchesLoading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${branchesLoading ? 'animate-spin' : ''}`} />
          <span>Refresh Branch Waits</span>
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-[#B91C1C]">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <RequestForm
            branches={branches}
            branchId={branchId}
            onBranchChange={setBranchId}
            customerTier={customerTier}
            onTierChange={setCustomerTier}
            requestText={requestText}
            onRequestTextChange={setRequestText}
            onSelectPreset={handleSelectPreset}
            onSubmit={handleSubmit}
            loading={loading}
          />
        </div>
        <div className="lg:col-span-7">
          <OutcomeCard result={result} />
        </div>
      </div>
    </div>
  );
}
