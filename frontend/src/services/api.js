import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
});

export const processDocument = async (file, customColumns = null) => {
  const formData = new FormData();
  formData.append('file', file);
  if (customColumns) {
    formData.append('custom_columns', customColumns);
  }

  const response = await api.post('/process-document', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const saveEditedData = async (sessionId, data) => {
  const formData = new FormData();
  formData.append('session_id', sessionId);
  formData.append('data', JSON.stringify(data));

  const response = await api.post('/save-edited-data', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const exportEditedData = async (data) => {
  const formData = new FormData();
  formData.append('data', JSON.stringify(data));

  const response = await api.post('/export-edited-data', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const getHistory = async () => {
  const response = await api.get('/history');
  return response.data;
};

export const checkHealth = async () => {
  const response = await api.get('/health');
  return response.data;
};

export const checkLicense = async (licenseKey) => {
  const response = await api.post('/license-check', { license_key: licenseKey });
  return response.data;
};

export default api;
