const trimTrailingSlash = (value) => {
  if (!value) {
    return value;
  }
  return value.endsWith('/') ? value.slice(0, -1) : value;
};

const resolveApiBaseUrl = () => {
  // For production builds (not on localhost), always use a relative path
  // to ensure the Nginx proxy is used.
  if (typeof window !== 'undefined' && window.location.hostname !== 'localhost') {
    return '/api';
  }

  // For local development, allow overriding with an environment variable.
  if (process.env.REACT_APP_API_URL) {
    return trimTrailingSlash(process.env.REACT_APP_API_URL);
  }

  // Fallback for local development if no env var is set.
  return 'http://localhost:8000/api';
};

export const API_BASE_URL = resolveApiBaseUrl();
export const CHAT_API_URL = `${API_BASE_URL}/chat/v2`;
export const CHAT_V4_API_URL = `${API_BASE_URL}/chat/v4`;
export const GEMINI_API_URL = `${API_BASE_URL}/gemini`;


