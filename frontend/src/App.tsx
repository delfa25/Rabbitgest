import { useEffect, useState } from "react";

type Health = { status: string; env: string };

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    fetch("/api/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setError(true));
  }, []);

  return (
    <main style={{ fontFamily: "system-ui", maxWidth: 640, margin: "3rem auto" }}>
      <h1>🐇 Cuniculture</h1>
      <p>
        API :{" "}
        {error ? "❌ injoignable" : health ? `✅ ${health.status} (${health.env})` : "…"}
      </p>
    </main>
  );
}
