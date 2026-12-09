import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "",
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});

const unsafeMethods = new Set(["post", "put", "patch", "delete"]);

function readCookie(name: string) {
  const prefix = `${name}=`;
  const item = document.cookie.split("; ").find((cookie) => cookie.startsWith(prefix));
  return item ? decodeURIComponent(item.slice(prefix.length)) : "";
}

api.interceptors.request.use((config) => {
  if (unsafeMethods.has((config.method || "get").toLowerCase())) {
    const csrfToken = readCookie("csrftoken");
    if (csrfToken) config.headers.set("X-CSRFToken", csrfToken);
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      if (error.response?.status === 401) {
        window.dispatchEvent(new CustomEvent("gateway:unauthorized"));
      } else if (error.response?.status === 403) {
        window.dispatchEvent(new CustomEvent("gateway:forbidden"));
      }
    }
    return Promise.reject(error);
  },
);

export async function ensureCsrfCookie() {
  await api.get("/api/auth/csrf/");
}

export function errorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { detail?: string } | undefined;
    return data?.detail || error.message;
  }
  return error instanceof Error ? error.message : "The request failed.";
}
