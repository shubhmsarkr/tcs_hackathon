import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 8000,
});

export const triageCustomer = (payload) => api.post('/triage-customer', payload);
export const getLoadForecast = (branchId) => api.get(`/predict-load?branch_id=${branchId}`);
export const getAiRecommendations = (branchId) => api.get(`/ai-recommendations?branch_id=${branchId}`);
export const simulateAction = (payload) => api.post('/simulate-action', payload);

export default api;