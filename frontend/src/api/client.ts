import type { TokenOut } from "../types/auth";

// Le JWT d'accès vit uniquement en mémoire (jamais dans localStorage) contre les attaques XSS.
let accessToken: string | null = null;
let refreshInFlight: Promise<TokenOut | null> | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export class ApiError extends Error {
  status: number;
  requires2FA: boolean;

  constructor(status: number, message: string, requires2FA = false) {
    super(message);
    this.status = status;
    this.requires2FA = requires2FA;
  }
}

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") return data.detail;
    if (Array.isArray(data?.detail) && data.detail[0]?.msg) return String(data.detail[0].msg);
  } catch {
    // réponse non JSON
  }
  return `Erreur HTTP ${response.status}`;
}

export async function refreshAccessToken(): Promise<TokenOut | null> {
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const res = await fetch("/api/auth/refresh", {
          method: "POST",
          credentials: "include",
        });
        if (!res.ok) {
          accessToken = null;
          return null;
        }
        const data = (await res.json()) as TokenOut;
        accessToken = data.access_token;
        return data;
      } catch {
        accessToken = null;
        return null;
      } finally {
        refreshInFlight = null;
      }
    })();
  }
  return refreshInFlight;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  retryOn401 = true,
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const response = await fetch(path, {
    ...options,
    headers,
    credentials: "include",
  });

  if (response.status === 401 && retryOn401 && !path.startsWith("/api/auth/")) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return apiFetch<T>(path, options, false);
    }
  }

  if (!response.ok) {
    const requires2FA = response.headers.get("X-2FA-Required") === "true";
    throw new ApiError(response.status, await parseErrorMessage(response), requires2FA);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function apiFetchBlob(path: string, retryOn401 = true): Promise<Blob> {
  const headers = new Headers();
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }
  const response = await fetch(path, { headers, credentials: "include" });
  if (response.status === 401 && retryOn401) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return apiFetchBlob(path, false);
    }
  }
  if (!response.ok) {
    const requires2FA = response.headers.get("X-2FA-Required") === "true";
    throw new ApiError(response.status, await parseErrorMessage(response), requires2FA);
  }
  return response.blob();
}
