import axios from 'axios';

const baseURL = import.meta.env.VITE_API_URL || '/';

const client = axios.create({
  baseURL,
  timeout: 120000,
});

client.interceptors.request.use((config) => {
  if (import.meta.env.DEV) {
    console.info('API Request:', config.method, config.url);
  }
  return config;
});

client.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message =
      error?.response?.data?.error ||
      error?.response?.data?.detail ||
      error?.message ||
      'Unexpected API error';
    return Promise.reject(new Error(message));
  }
);

export async function personalizeContent(formData) {
  const payload = await client.post('/api/personalize', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  });

  if (!payload?.success) {
    throw new Error(payload?.error || 'Personalization failed');
  }
  return payload.data;
}

export default client;
