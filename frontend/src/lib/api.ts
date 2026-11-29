import axios from "axios";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const DEMO_TOKEN_KEY = "edtech:demo_token";

export function getDemoToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(DEMO_TOKEN_KEY);
}

export function setDemoToken(token: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(DEMO_TOKEN_KEY, token);
}

export function getAuthHeaders(): Record<string, string> {
  const token = getDemoToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

const api = axios.create({
  baseURL: API_BASE,
});

api.interceptors.request.use((config) => {
  const headers = getAuthHeaders();
  for (const [key, value] of Object.entries(headers)) {
    config.headers.set(key, value);
  }
  return config;
});

export default api;
