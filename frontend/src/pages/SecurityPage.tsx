import { KeyRound, RefreshCw, ShieldCheck } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { UserWithPermissions } from "../types/auth";
import type { AuditLogEntry, TotpSetup } from "../types/phase7";

export function SecurityPage() {
  const { user, updateUser } = useAuth();
  const isAdmin = user?.role === "admin";

  const [setupData, setSetupData] = useState<TotpSetup | null>(null);
  const [enableCode, setEnableCode] = useState("");
  const [disablePassword, setDisablePassword] = useState("");
  const [disableCode, setDisableCode] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [filterAction, setFilterAction] = useState("");
  const [loadingLogs, setLoadingLogs] = useState(false);

  const loadLogs = useCallback(async () => {
    if (!isAdmin) return;
    setLoadingLogs(true);
    try {
      const qs = filterAction ? `?action=${encodeURIComponent(filterAction)}` : "";
      const data = await apiFetch<AuditLogEntry[]>(`/api/audit${qs}`);
      setLogs(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Chargement audit impossible");
    } finally {
      setLoadingLogs(false);
    }
  }, [isAdmin, filterAction]);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  async function handleStartSetup() {
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<TotpSetup>("/api/auth/2fa/setup", { method: "POST" });
      setSetupData(data);
      setEnableCode("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Initialisation 2FA impossible");
    }
  }

  async function handleEnable2FA(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const updated = await apiFetch<UserWithPermissions>("/api/auth/2fa/enable", {
        method: "POST",
        body: JSON.stringify({ code: enableCode }),
      });
      updateUser(updated);
      setSetupData(null);
      setEnableCode("");
      setMsg("Double authentification (2FA) activée.");
      await loadLogs();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Code invalide");
    }
  }

  async function handleDisable2FA(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const updated = await apiFetch<UserWithPermissions>("/api/auth/2fa/disable", {
        method: "POST",
        body: JSON.stringify({ password: disablePassword, code: disableCode }),
      });
      updateUser(updated);
      setDisablePassword("");
      setDisableCode("");
      setMsg("Double authentification (2FA) désactivée.");
      await loadLogs();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Désactivation impossible");
    }
  }

  if (!user) return null;

  return (
    <section className="space-y-6">
      {error && (
        <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}
      {msg && (
        <div className="rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {msg}
        </div>
      )}

      <div className="ui-card space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-xl bg-fauve/10 text-fauve-dark">
              <KeyRound className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-fauve-dark">
                Double authentification (2FA TOTP)
              </h3>
              <p className="text-xs text-encre-soft">
                Protège votre compte avec un code à 6 chiffres (Google Authenticator, Aegis, FreeOTP…).
              </p>
            </div>
          </div>
          <span
            className={`ui-badge ${
              user.totp_enabled
                ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                : "border-amber-200 bg-amber-50 text-amber-800"
            }`}
          >
            {user.totp_enabled ? "Activée" : "Désactivée"}
          </span>
        </div>

        {!user.totp_enabled ? (
          <div>
            {!setupData ? (
              <button type="button" className="ui-btn-primary" onClick={handleStartSetup}>
                <ShieldCheck className="h-4 w-4" />
                Activer la 2FA
              </button>
            ) : (
              <div className="space-y-4 rounded-xl border border-beige-soft bg-fond p-4">
                <div className="flex flex-wrap items-center gap-5">
                  <img
                    src={setupData.qr_data_url}
                    alt="QR Code 2FA"
                    className="h-40 w-40 rounded-xl border border-beige-soft bg-white p-1.5 shadow-sm"
                  />
                  <div className="space-y-2">
                    <p className="text-sm text-encre">
                      Scannez ce QR code ou saisissez la clé manuelle :
                    </p>
                    <code className="inline-block rounded-lg border border-beige-fauve/70 bg-white px-3 py-1.5 text-sm font-bold tracking-wider text-fauve-dark">
                      {setupData.secret}
                    </code>
                  </div>
                </div>
                <form
                  onSubmit={handleEnable2FA}
                  className="grid max-w-md grid-cols-1 gap-3 sm:grid-cols-2"
                >
                  <label className="ui-field">
                    Code à 6 chiffres
                    <input
                      type="text"
                      required
                      minLength={6}
                      maxLength={10}
                      placeholder="123456"
                      value={enableCode}
                      onChange={(e) => setEnableCode(e.target.value)}
                    />
                  </label>
                  <div className="flex items-end gap-2">
                    <button type="submit" className="ui-btn-primary">
                      Confirmer
                    </button>
                    <button type="button" className="ui-btn" onClick={() => setSetupData(null)}>
                      Annuler
                    </button>
                  </div>
                </form>
              </div>
            )}
          </div>
        ) : (
          <form
            onSubmit={handleDisable2FA}
            className="grid max-w-xl grid-cols-1 gap-3.5 sm:grid-cols-2"
          >
            <label className="ui-field">
              Mot de passe actuel
              <input
                type="password"
                required
                value={disablePassword}
                onChange={(e) => setDisablePassword(e.target.value)}
              />
            </label>
            <label className="ui-field">
              Code 2FA actuel
              <input
                type="text"
                required
                minLength={6}
                maxLength={10}
                value={disableCode}
                onChange={(e) => setDisableCode(e.target.value)}
              />
            </label>
            <div className="sm:col-span-2">
              <button type="submit" className="ui-btn-danger">
                Désactiver la 2FA
              </button>
            </div>
          </form>
        )}
      </div>

      {isAdmin && (
        <div className="space-y-3">
          <div className="ui-toolbar">
            <div className="flex flex-wrap items-center gap-3">
              <strong className="text-sm font-bold text-fauve-dark">
                Journal d'audit de sécurité
              </strong>
              <select
                className="!w-auto min-w-[200px]"
                value={filterAction}
                onChange={(e) => setFilterAction(e.target.value)}
              >
                <option value="">Toutes les actions</option>
                <option value="auth.register">auth.register</option>
                <option value="auth.login">auth.login</option>
                <option value="auth.login_failed">auth.login_failed</option>
                <option value="auth.login_2fa_failed">auth.login_2fa_failed</option>
                <option value="auth.2fa_enabled">auth.2fa_enabled</option>
                <option value="auth.2fa_disabled">auth.2fa_disabled</option>
                <option value="user.create">user.create</option>
                <option value="user.update">user.update</option>
                <option value="user.delete">user.delete</option>
                <option value="parametres.update">parametres.update</option>
                <option value="parametres.reset">parametres.reset</option>
                <option value="import.excel">import.excel</option>
                <option value="export.excel">export.excel</option>
              </select>
            </div>
            <button type="button" className="ui-btn" onClick={loadLogs}>
              <RefreshCw className="h-4 w-4" />
              Actualiser
            </button>
          </div>

          <div className="ui-table-wrap">
            {loadingLogs ? (
              <p className="py-10 text-center text-sm text-encre-soft">Chargement du journal…</p>
            ) : logs.length === 0 ? (
              <p className="py-10 text-center text-sm text-encre-soft">Aucun événement enregistré.</p>
            ) : (
              <table className="ui-table">
                <thead>
                  <tr>
                    <th>Horodatage</th>
                    <th>Action</th>
                    <th>Acteur</th>
                    <th>Cible</th>
                    <th>Détails</th>
                    <th>IP</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((entry) => (
                    <tr key={entry.id}>
                      <td className="whitespace-nowrap text-xs">
                        {new Date(entry.created_at).toLocaleString()}
                      </td>
                      <td>
                        <span className="ui-badge border-beige-fauve/70 bg-beige-cream text-fauve-dark">
                          {entry.action}
                        </span>
                      </td>
                      <td>{entry.actor_email ?? "—"}</td>
                      <td className="text-xs">
                        {entry.cible_type
                          ? `${entry.cible_type}${entry.cible_id ? ` (${entry.cible_id.slice(0, 8)})` : ""}`
                          : "—"}
                      </td>
                      <td className="text-xs text-encre-soft">{entry.details ?? "—"}</td>
                      <td className="text-xs">{entry.ip_address ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
