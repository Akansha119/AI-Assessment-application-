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
  const token = getAccessToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string> | undefined),
  };
  if (token && !headers.Authorization) {
    headers.Authorization = `Bearer ${token}`;
  }
  const res = await fetch(url, { ...init, headers });
  if (res.status === 401 && token) {
    removeAccessToken();
    if (typeof window !== "undefined") {
      window.location.href = "/login";
    }
  }
  return res;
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

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("assessiq_access_token");
}

export function setAccessToken(token: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("assessiq_access_token", token);
}

export function removeAccessToken() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("assessiq_access_token");
  localStorage.removeItem("assessiq_refresh_token");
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
