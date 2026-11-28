"use client";

import { useCallback, useEffect, useState } from "react";
import { OFFLINE_MODE, offlineRequest } from "./offline";
import type { AuthResponse, LoginPayload, RegisterPayload, User } from "./types";
import { asString, displayValue } from "./utils";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const TOKEN_KEY = "ielts_access_token";

export class ApiError extends Error {
  readonly status: number;
  readonly payload: unknown;

  constructor(message: string, status = 0, payload: unknown = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

export function getToken(): string | null {
  if (OFFLINE_MODE) return "offline-demo";
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(TOKEN_KEY, token);
  window.dispatchEvent(new Event("ielts-auth-change"));
}

export function clearToken(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_KEY);
  window.dispatchEvent(new Event("ielts-auth-change"));
}

export function isAuthenticated(): boolean {
  return Boolean(getToken());
}

export interface RequestConfig {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  auth?: boolean;
}

function errorMessage(payload: unknown, status: number): string {
  if (typeof payload === "string" && payload) return payload;
  if (payload && typeof payload === "object") {
    const record = payload as Record<string, unknown>;
    const detail = record.detail;
    if (detail !== undefined) {
      if (typeof detail === "string") return detail;
      if (Array.isArray(detail)) {
        return detail.map((item) => displayValue(item, "")).filter(Boolean).join("; ");
      }
      return displayValue(detail, `HTTP ${status}`);
    }
    if (record.message) return asString(record.message, `HTTP ${status}`);
    if (record.error) return asString(record.error, `HTTP ${status}`);
  }
  return `HTTP ${status}`;
}

export async function apiRequest<T>(path: string, config: RequestConfig = {}): Promise<T> {
  const { method = "GET", body, auth = true } = config;
  // In the static build, never contact a localhost API: resolve from bundled data only.
  if (OFFLINE_MODE) {
    try {
      return await offlineRequest<T>(path, method, body);
    } catch (offlineError) {
      throw new ApiError(
        offlineError instanceof Error ? offlineError.message : "Offline mode unavailable",
        0,
        null,
      );
    }
  }
  const url = `${API_BASE}${path.startsWith("/") ? path : `/${path}`}`;
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (auth) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
    });
  } catch (error) {
    throw new ApiError(
      error instanceof Error ? error.message : "Network request failed",
      0,
      null,
    );
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && auth && typeof window !== "undefined") {
      clearToken();
      if (!path.startsWith("/auth/") && window.location.pathname !== "/login") {
        window.location.assign("/login");
      }
    }
    throw new ApiError(errorMessage(payload, response.status), response.status, payload);
  }
  return payload as T;
}

export const apiGet = <T>(path: string) => apiRequest<T>(path);
export const apiPost = <T>(path: string, body?: unknown, auth = true) =>
  apiRequest<T>(path, { method: "POST", body, auth });
export const apiPut = <T>(path: string, body?: unknown) =>
  apiRequest<T>(path, { method: "PUT", body });

export async function login(payload: LoginPayload): Promise<AuthResponse> {
  const response = await apiPost<AuthResponse>("/auth/login", payload, false);
  setToken(response.access_token);
  return response;
}

export async function register(payload: RegisterPayload): Promise<AuthResponse> {
  const response = await apiPost<AuthResponse>("/auth/register", payload, false);
  setToken(response.access_token);
  return response;
}

export async function logout(): Promise<void> {
  clearToken();
}

export function getCurrentUser(): Promise<User> {
  return apiGet<User>("/auth/me");
}

export interface ApiState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
  reload: () => void;
}

/** Client-side data loader for App Router pages; never runs during the server build. */
export function useApiData<T>(path: string | null, deps: unknown[] = []): ApiState<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(Boolean(path));
  const [nonce, setNonce] = useState(0);

  const reload = useCallback(() => setNonce((value) => value + 1), []);

  useEffect(() => {
    if (!path) {
      setData(null);
      setError(null);
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);
    apiGet<T>(path)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((caught: unknown) => {
        if (active) setError(caught instanceof Error ? caught.message : "Request failed");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, nonce, ...deps]);

  return { data, error, loading, reload };
}
