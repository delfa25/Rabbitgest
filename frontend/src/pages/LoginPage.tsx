import { LogIn } from "lucide-react";
import { useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function LoginPage({ onSwitchToRegister }: { onSwitchToRegister: () => void }) {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [need2FA, setNeed2FA] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password, need2FA ? totpCode : undefined);
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.requires2FA) {
          setNeed2FA(true);
        }
        setError(err.message);
      } else {
        setError("Connexion impossible");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section>
      <h2 className="mb-4 text-lg font-bold text-encre">Connexion</h2>
      <form onSubmit={handleSubmit} className="space-y-4">
        <label className="ui-field">
          E-mail
          <input
            type="email"
            required
            placeholder="admin@monclapier.fr"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="ui-field">
          Mot de passe
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {need2FA && (
          <label className="ui-field">
            Code 2FA (application d'authentification)
            <input
              type="text"
              required
              autoFocus
              inputMode="numeric"
              minLength={6}
              maxLength={10}
              placeholder="123456"
              value={totpCode}
              onChange={(e) => setTotpCode(e.target.value)}
            />
          </label>
        )}
        {error && (
          <div className="rounded-xl border border-red-300 bg-red-50 px-3.5 py-2.5 text-sm text-red-800">
            {error}
          </div>
        )}
        <button type="submit" className="ui-btn-primary w-full py-2.5" disabled={submitting}>
          <LogIn className="h-4 w-4" />
          {submitting ? "Connexion…" : "Se connecter"}
        </button>
      </form>
      <div className="mt-5 border-t border-beige-soft pt-4 text-center text-sm text-encre-soft">
        Pas encore de compte ?{" "}
        <button
          type="button"
          onClick={onSwitchToRegister}
          className="font-semibold text-fauve hover:text-fauve-dark hover:underline"
        >
          Créer mon élevage
        </button>
      </div>
    </section>
  );
}
