import { Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function RegisterPage({ onSwitchToLogin }: { onSwitchToLogin: () => void }) {
  const { register } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [nomElevage, setNomElevage] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register(email, password, nomElevage);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Inscription impossible");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section>
      <h2 className="mb-4 text-lg font-bold text-encre">Créer un élevage</h2>
      <form onSubmit={handleSubmit} className="space-y-4">
        <label className="ui-field">
          Nom de l'élevage
          <input
            type="text"
            required
            minLength={2}
            maxLength={100}
            placeholder="Clapier du Soleil"
            value={nomElevage}
            onChange={(e) => setNomElevage(e.target.value)}
          />
        </label>
        <label className="ui-field">
          E-mail administrateur
          <input
            type="email"
            required
            placeholder="admin@monclapier.fr"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="ui-field">
          Mot de passe (12 caractères minimum)
          <input
            type="password"
            required
            minLength={12}
            maxLength={128}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {error && (
          <div className="rounded-xl border border-red-300 bg-red-50 px-3.5 py-2.5 text-sm text-red-800">
            {error}
          </div>
        )}
        <button type="submit" className="ui-btn-primary w-full py-2.5" disabled={submitting}>
          <Sparkles className="h-4 w-4" />
          {submitting ? "Création…" : "Créer l'élevage"}
        </button>
      </form>
      <div className="mt-5 border-t border-beige-soft pt-4 text-center text-sm text-encre-soft">
        Déjà inscrit ?{" "}
        <button
          type="button"
          onClick={onSwitchToLogin}
          className="font-semibold text-fauve hover:text-fauve-dark hover:underline"
        >
          Se connecter
        </button>
      </div>
    </section>
  );
}
