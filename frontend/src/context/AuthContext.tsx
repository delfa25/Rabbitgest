import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { apiFetch, refreshAccessToken, setAccessToken } from "../api/client";
import type {
  ModuleApp,
  NiveauAcces,
  TokenOut,
  UserWithPermissions,
} from "../types/auth";

const NIVEAU_POIDS: Record<NiveauAcces, number> = {
  aucun: 0,
  lecture: 1,
  ecriture: 2,
};

interface AuthContextValue {
  user: UserWithPermissions | null;
  loading: boolean;
  login: (email: string, password: string, totpCode?: string) => Promise<void>;
  register: (email: string, password: string, nomElevage: string) => Promise<void>;
  logout: () => Promise<void>;
  updateUser: (nextUser: UserWithPermissions) => void;
  canAccess: (module: ModuleApp, minimum?: NiveauAcces) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserWithPermissions | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    refreshAccessToken()
      .then((session) => {
        setUser(session?.user ?? null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = useCallback(async (email: string, password: string, totpCode?: string) => {
    const body: { email: string; password: string; totp_code?: string } = { email, password };
    if (totpCode && totpCode.trim()) {
      body.totp_code = totpCode.trim();
    }
    const data = await apiFetch<TokenOut>(
      "/api/auth/login",
      {
        method: "POST",
        body: JSON.stringify(body),
      },
      false,
    );
    setAccessToken(data.access_token);
    setUser(data.user);
  }, []);

  const register = useCallback(
    async (email: string, password: string, nomElevage: string) => {
      await apiFetch(
        "/api/auth/register",
        {
          method: "POST",
          body: JSON.stringify({ email, password, nom_elevage: nomElevage }),
        },
        false,
      );
      await login(email, password);
    },
    [login],
  );

  const logout = useCallback(async () => {
    try {
      await apiFetch<void>("/api/auth/logout", { method: "POST" }, false);
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  const canAccess = useCallback(
    (module: ModuleApp, minimum: NiveauAcces = "lecture") => {
      if (!user) return false;
      if (user.role === "admin") return true;
      return NIVEAU_POIDS[user.permissions[module]] >= NIVEAU_POIDS[minimum];
    },
    [user],
  );

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, updateUser: setUser, canAccess }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth doit être utilisé dans AuthProvider");
  return ctx;
}
