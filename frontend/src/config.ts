declare global {
  interface Window {
    __APP_CONFIG__?: {
      API_BASE_URL?: string;
    };
  }
}

const rawBase =
  window.__APP_CONFIG__?.API_BASE_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  "/api/v1";

export const APP_CONFIG = {
  apiBaseUrl: rawBase.replace(/\/+$/, ""),
};
