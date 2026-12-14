import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export function extractApiError(error, fallbackMessage = 'Request failed. Please try again.') {
  const detail = error?.response?.data;
  if (detail?.message) {
    return detail.message;
  }
  if (typeof detail?.detail === 'string') {
    return detail.detail;
  }
  if (error?.message) {
    return error.message;
  }
  return fallbackMessage;
}

export const getHealth = async () => {
  const { data } = await api.get('/api/v1/health');
  return data;
};

export const getBranches = async () => {
  const { data } = await api.get('/api/v1/branches');
  return data;
};

export const triageCustomer = async (payload) => {
  const { data } = await api.post('/api/v1/kiosk/triage', payload);
  return data;
};

export const getManagerDashboard = async (branchId) => {
  const { data } = await api.get(`/api/v1/manager/dashboard/${branchId}`);
  return data;
};

export const applyManagerAction = async (payload) => {
  const { data } = await api.post('/api/v1/manager/apply-action', payload);
  return data;
};

export const simulateDisruption = async (payload) => {
  const { data } = await api.post('/api/v1/manager/simulate', payload);
  return data;
};

export default api;
