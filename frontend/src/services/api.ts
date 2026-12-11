import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import { useAppStore } from "../store/useAppStore";
import type { ApiErrorPayload } from "../types/api";

const BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export const api = axios.create({
  baseURL: BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

export function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `idem_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
}

export interface NormalizedApiError {
  code: string;
  message: string;
  requestId: string;
  status: number;
  details: unknown[];
}

export function normalizeApiError(err: unknown): NormalizedApiError {
  if (axios.isAxiosError(err)) {
    const axErr = err as AxiosError<{ error?: ApiErrorPayload; detail?: string }>;
    const payload = axErr.response?.data?.error;
    const headerReqId = axErr.response?.headers?.["x-request-id"] as string | undefined;
    if (payload) {
      return {
        code: payload.code,
        message: payload.message,
        requestId: payload.request_id || headerReqId || "req_unknown",
        status: axErr.response?.status || 500,
        details: payload.details || [],
      };
    }
    return {
      code: "NETWORK_ERROR",
      message: axErr.response?.data?.detail || axErr.message || "Request failed.",
      requestId: headerReqId || "req_unknown",
      status: axErr.response?.status || 0,
      details: [],
    };
  }
  return {
    code: "UNKNOWN_ERROR",
    message: err instanceof Error ? err.message : "An unexpected error occurred.",
    requestId: "req_unknown",
    status: 0,
    details: [],
  };
}

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = useAppStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let isRefreshing = false;
let failedQueue: Array<{
  resolve: (token: string) => void;
  reject: (err: unknown) => void;
}> = [];

api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.url?.includes("/auth/login") &&
      !originalRequest.url?.includes("/auth/refresh")
    ) {
      const refreshToken = useAppStore.getState().refreshToken;
      if (!refreshToken) {
        useAppStore.getState().clearAuth();
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({
            resolve: (token: string) => {
              originalRequest.headers.Authorization = `Bearer ${token}`;
              resolve(api(originalRequest));
            },
            reject,
          });
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;
      try {
        const res = await axios.post(`${BASE_URL}/auth/refresh`, {
          refresh_token: refreshToken,
        });
        const { access_token, refresh_token, user } = res.data;
        useAppStore.getState().setAuth(user, access_token, refresh_token);
        failedQueue.forEach((p) => p.resolve(access_token));
        failedQueue = [];
        originalRequest.headers.Authorization = `Bearer ${access_token}`;
        return api(originalRequest);
      } catch (refreshErr) {
        failedQueue.forEach((p) => p.reject(refreshErr));
        failedQueue = [];
        useAppStore.getState().clearAuth();
        return Promise.reject(refreshErr);
      } finally {
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  }
);
