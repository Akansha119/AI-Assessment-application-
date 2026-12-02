export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface ApiError {
  code?: string;
  message?: string;
  details?: unknown;
}

export class AssessIQApiError extends Error {
  status: number;
  code?: string;
  details?: unknown;

  constructor(status: number, message: string, code?: string, details?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
    this.name = "AssessIQApiError";
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed: ${response.status}`;
    let code: string | undefined;
    let details: unknown;
    try {
      const body = (await response.json()) as {
        error?: { code?: string; message?: string; details?: unknown };
        detail?: string | Array<{ msg?: string; loc?: unknown }>;
      };
      code = body.error?.code;
      details = body.error?.details || body.detail;
      if (typeof body.detail === "string") {
        message = body.error?.message || body.detail || message;
      } else if (Array.isArray(body.detail)) {
        message =
          body.detail
            .map((d) => (typeof d?.msg === "string" ? d.msg : "Invalid request"))
            .join("; ") || message;
      } else {
        message = body.error?.message || message;
      }
    } catch {
      // ignore parse errors
    }
    throw new AssessIQApiError(response.status, message, code, details);
  }
  if (response.status === 204) {
    return undefined as unknown as T;
  }
  return response.json();
}

export interface PageResult<T> {
  items: T[];
  total: number;
}

async function doFetch(
  input: string,
  init?: RequestInit
): Promise<Response> {
  const url = input.startsWith("http") ? input : `${API_BASE_URL}${input}`;
  const isAuthEndpoint =
    url.includes("/api/v1/auth/login") || url.includes("/api/v1/auth/refresh");

  const buildInit = (token: string | null): RequestInit => {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(init?.headers as Record<string, string> | undefined),
    };
    if (token && !headers.Authorization) {
      headers.Authorization = `Bearer ${token}`;
    }
    return { ...init, headers };
  };

  let response = await fetch(url, buildInit(getAccessToken()));

  if (response.status === 401 && !isAuthEndpoint) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await fetch(url, buildInit(getAccessToken()));
    }
    if (response.status === 401) {
      removeAccessToken();
      if (typeof window !== "undefined" && window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
  }

  return response;
}

export async function apiFetch<T>(
  input: string,
  init?: RequestInit
): Promise<T> {
  return handleResponse<T>(await doFetch(input, init));
}

export async function apiFetchPage<T>(
  input: string,
  init?: RequestInit
): Promise<PageResult<T>> {
  const response = await doFetch(input, init);
  const items = await handleResponse<T[]>(response);
  const raw = response.headers.get("X-Total-Count");
  const parsed = raw === null || raw.trim() === "" ? NaN : Number(raw);
  return { items, total: Number.isFinite(parsed) ? parsed : items.length };
}

const ACCESS_TOKEN_KEY = "assessiq_access_token";
const REFRESH_TOKEN_KEY = "assessiq_refresh_token";

function migrateLegacyTokens() {
  if (typeof window === "undefined") return;
  try {
    const legacyAccess = window.localStorage.getItem(ACCESS_TOKEN_KEY);
    const legacyRefresh = window.localStorage.getItem(REFRESH_TOKEN_KEY);
    if (legacyAccess && !window.sessionStorage.getItem(ACCESS_TOKEN_KEY)) {
      window.sessionStorage.setItem(ACCESS_TOKEN_KEY, legacyAccess);
    }
    if (legacyRefresh && !window.sessionStorage.getItem(REFRESH_TOKEN_KEY)) {
      window.sessionStorage.setItem(REFRESH_TOKEN_KEY, legacyRefresh);
    }
    if (legacyAccess || legacyRefresh) {
      window.localStorage.removeItem(ACCESS_TOKEN_KEY);
      window.localStorage.removeItem(REFRESH_TOKEN_KEY);
    }
  } catch {
    // Storage can be unavailable in private/locked-down contexts.
  }
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  migrateLegacyTokens();
  return window.sessionStorage.getItem(ACCESS_TOKEN_KEY);
}

export function setAccessToken(token: string) {
  if (typeof window === "undefined") return;
  migrateLegacyTokens();
  window.sessionStorage.setItem(ACCESS_TOKEN_KEY, token);
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  migrateLegacyTokens();
  return window.sessionStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setRefreshToken(token: string) {
  if (typeof window === "undefined") return;
  migrateLegacyTokens();
  window.sessionStorage.setItem(REFRESH_TOKEN_KEY, token);
}

export function removeAccessToken() {
  if (typeof window === "undefined") return;
  window.sessionStorage.removeItem(ACCESS_TOKEN_KEY);
  window.sessionStorage.removeItem(REFRESH_TOKEN_KEY);
}

let refreshInFlight: Promise<boolean> | null = null;

async function refreshSession(): Promise<boolean> {
  if (refreshInFlight) return refreshInFlight;
  const refreshToken = getRefreshToken();
  if (!refreshToken) return false;

  refreshInFlight = (async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!response.ok) return false;
      const data = (await response.json()) as {
        access_token?: string;
        refresh_token?: string;
      };
      if (!data.access_token) return false;
      setAccessToken(data.access_token);
      if (data.refresh_token) setRefreshToken(data.refresh_token);
      return true;
    } catch {
      return false;
    }
  })();

  try {
    return await refreshInFlight;
  } finally {
    refreshInFlight = null;
  }
}

export interface SessionUser {
  id: string;
  email: string;
  display_alias?: string | null;
  is_active: boolean;
  created_at: string;
  roles: string[];
}

export async function fetchCurrentUser(): Promise<SessionUser> {
  return apiFetch<SessionUser>("/api/v1/auth/me");
}

export function isAdminUser(user: SessionUser | null | undefined): boolean {
  return !!user?.roles?.includes("administrator");
}

export function isStaffUser(user: SessionUser | null | undefined): boolean {
  return !!user?.roles?.some((role) =>
    ["administrator", "question_reviewer"].includes(role)
  );
}
