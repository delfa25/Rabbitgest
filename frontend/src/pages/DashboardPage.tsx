import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useState } from "react";
import { ApiError, apiFetch, apiFetchBlob } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { EMPLOYEE_MODULES } from "../types/auth";
import type { DashboardData } from "../types/phase5";
import type { CoherenceReport } from "../types/phase6";

function KpiCard({
  titre,
  valeur,
  cible,
  ok,
}: {
  titre: string;
  valeur: string;
  cible: string;
  ok: boolean;
}) {
  return (
    <div
      className={`ui-card flex flex-col justify-between border-l-4 ${
        ok ? "border-l-emerald-500" : "border-l-red-500"
      }`}
    >
      <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">{titre}</div>
      <div className="my-1.5 text-2xl font-bold text-encre">{valeur}</div>
      <div
        className={`flex items-center gap-1.5 text-xs font-medium ${
          ok ? "text-emerald-700" : "text-red-700"
        }`}
      >
        {ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />}
        <span>Cible : {cible}</span>
      </div>
    </div>
  );
}

export function DashboardPage() {
  const { user, canAccess } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [coherence, setCoherence] = useState<CoherenceReport | null>(null);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canExport =
    canAccess("lapins", "lecture") ||
    canAccess("reproduction", "lecture") ||
    canAccess("engraissement", "lecture") ||
    canAccess("ventes", "lecture") ||
    canAccess("depenses", "lecture");

  useEffect(() => {
    apiFetch<DashboardData>("/api/dashboard")
      .then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Chargement impossible"));
  }, []);

  async function handleCheckCoherence() {
    setError(null);
    try {
      const report = await apiFetch<CoherenceReport>("/api/export/coherence");
      setCoherence(report);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Contrôle impossible");
    }
  }

  async function handleDownloadExcel() {
    setError(null);
    setExporting(true);
    try {
      const blob = await apiFetchBlob("/api/export/excel");
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "Suivie_lapin.xlsx";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Export Excel impossible");
    } finally {
      setExporting(false);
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

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div className="ui-card border-l-4 border-l-fauve">
              <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
                Cheptel actif
              </div>
              <div className="my-1 text-3xl font-bold text-encre">{data.nb_lapins_actifs}</div>
              <div className="text-xs text-encre-soft">
                {data.nb_femelles_reproductrices} F / {data.nb_males_reproducteurs} M —{" "}
                <span className={data.ratio_ok ? "font-semibold text-emerald-700" : "font-semibold text-red-700"}>
                  {data.ratio_ok ? "Ratio conforme" : "Ratio dépassé"}
                </span>
              </div>
            </div>

            {data.rentabilite && (
              <>
                <div className="ui-card">
                  <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
                    Dépenses / Ventes
                  </div>
                  <div className="my-1 text-xl font-bold text-encre">
                    {data.rentabilite.total_depenses.toFixed(2)} /{" "}
                    {data.rentabilite.total_ventes.toFixed(2)}
                  </div>
                  <div className="text-xs text-encre-soft">
                    Marge nette :{" "}
                    <strong
                      className={
                        data.rentabilite.marge_nette >= 0 ? "text-emerald-700" : "text-red-700"
                      }
                    >
                      {data.rentabilite.marge_nette.toFixed(2)}
                    </strong>
                  </div>
                </div>

                <div className="ui-card">
                  <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
                    Coût / lapin vendu
                  </div>
                  <div className="my-1 text-3xl font-bold text-encre">
                    {data.rentabilite.cout_par_lapin_vendu !== null
                      ? data.rentabilite.cout_par_lapin_vendu.toFixed(2)
                      : "—"}
                  </div>
                  <div className="text-xs text-encre-soft">
                    {data.rentabilite.lapins_vendus} lapin(s) vendu(s)
                  </div>
                </div>
              </>
            )}
          </div>

          <div className="ui-card space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-base font-bold text-fauve-dark">
                Alertes (palpation, boîte à nid, mise bas, sevrage, vente)
              </h3>
              <span className="ui-badge border-beige-soft bg-beige-cream text-fauve-dark">
                {data.alertes.length} alerte(s)
              </span>
            </div>

            {data.alertes.length === 0 ? (
              <p className="flex items-center gap-2 text-sm text-emerald-700">
                <CheckCircle2 className="h-4 w-4" />
                Aucune alerte urgente pour les 3 prochains jours.
              </p>
            ) : (
              <div className="ui-table-wrap">
                <table className="ui-table">
                  <thead>
                    <tr>
                      <th>Type</th>
                      <th>Action</th>
                      <th>Échéance</th>
                      <th>Statut</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.alertes.map((a) => (
                      <tr key={`${a.type_alerte}-${a.cible_id}`}>
                        <td>
                          <span className="ui-badge border-beige-fauve/70 bg-beige-cream text-fauve-dark">
                            {a.type_alerte}
                          </span>
                        </td>
                        <td className="font-medium text-encre">{a.titre}</td>
                        <td>{a.echeance}</td>
                        <td>
                          <span
                            className={`ui-badge ${
                              a.en_retard
                                ? "border-red-200 bg-red-50 text-red-700"
                                : "border-amber-200 bg-amber-50 text-amber-800"
                            }`}
                          >
                            {a.en_retard
                              ? `Retard (${Math.abs(a.jours_restants)} j)`
                              : a.jours_restants === 0
                                ? "Aujourd'hui"
                                : `Dans ${a.jours_restants} j`}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div>
            <h3 className="mb-3 text-base font-bold text-fauve-dark">
              Indicateurs de performance (KPI)
            </h3>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <KpiCard
                titre="Fertilité"
                valeur={`${Math.round(data.kpis.taux_fertilite * 100)} %`}
                cible={`≥ ${Math.round(data.kpis.taux_fertilite_cible * 100)} %`}
                ok={data.kpis.taux_fertilite >= data.kpis.taux_fertilite_cible}
              />
              <KpiCard
                titre="Fécondité"
                valeur={`${Math.round(data.kpis.taux_fecondite * 100)} %`}
                cible={`≥ ${Math.round(data.kpis.taux_fecondite_cible * 100)} %`}
                ok={data.kpis.taux_fecondite >= data.kpis.taux_fecondite_cible}
              />
              <KpiCard
                titre="Taille moyenne portée"
                valeur={`${data.kpis.taille_portee_moyenne}`}
                cible={`≥ ${data.kpis.portee_min_rentable} lapereaux`}
                ok={data.kpis.taille_portee_moyenne >= data.kpis.portee_min_rentable}
              />
              <KpiCard
                titre="Mortalité maternité"
                valeur={`${Math.round(data.kpis.taux_mortalite_maternite * 100)} %`}
                cible={`≤ ${Math.round(data.kpis.mortalite_maternite_max * 100)} %`}
                ok={data.kpis.taux_mortalite_maternite <= data.kpis.mortalite_maternite_max}
              />
              <KpiCard
                titre="Mortalité engraissement"
                valeur={`${Math.round(data.kpis.taux_mortalite_engraissement * 100)} %`}
                cible={`≤ ${Math.round(data.kpis.mortalite_engraissement_max * 100)} %`}
                ok={
                  data.kpis.taux_mortalite_engraissement <= data.kpis.mortalite_engraissement_max
                }
              />
              <KpiCard
                titre="Cycle moyen"
                valeur={
                  data.kpis.cycle_moyen_jours !== null ? `${data.kpis.cycle_moyen_jours} j` : "—"
                }
                cible={`${data.kpis.cycle_cible_jours} j`}
                ok={
                  data.kpis.cycle_moyen_jours === null ||
                  data.kpis.cycle_moyen_jours <= data.kpis.cycle_cible_jours
                }
              />
            </div>
          </div>
        </>
      )}

      {canExport && (
        <div className="ui-card space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="grid h-10 w-10 place-items-center rounded-xl bg-fauve/10 text-fauve-dark">
                <FileSpreadsheet className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-fauve-dark">
                  Export Excel (Suivie_lapin.xlsx)
                </h3>
                <p className="text-xs text-encre-soft">
                  Génère le classeur complet avec contrôle de cohérence des couleurs, dates et formules.
                </p>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" className="ui-btn" onClick={handleCheckCoherence}>
                <ShieldCheck className="h-4 w-4" />
                Contrôler cohérence
              </button>
              <button
                type="button"
                className="ui-btn-primary"
                disabled={exporting}
                onClick={handleDownloadExcel}
              >
                <Download className="h-4 w-4" />
                {exporting ? "Génération…" : "Télécharger .xlsx"}
              </button>
            </div>
          </div>

          {coherence && (
            <div className="rounded-xl border border-beige-soft bg-fond p-3.5 text-sm">
              {coherence.total_anomalies === 0 ? (
                <p className="flex items-center gap-2 font-medium text-emerald-700">
                  <CheckCircle2 className="h-4 w-4" />
                  Aucune anomalie de cohérence détectée.
                </p>
              ) : (
                <>
                  <p className="mb-2 font-semibold text-encre">
                    {coherence.erreurs} erreur(s), {coherence.avertissements} avertissement(s)
                  </p>
                  <ul className="space-y-1 text-xs text-encre-soft">
                    {coherence.anomalies.map((a, idx) => (
                      <li key={`${a.feuille}-${a.reference}-${idx}`}>
                        <strong className="uppercase text-fauve-dark">[{a.severite}]</strong>{" "}
                        {a.feuille} ({a.reference}) : {a.message}
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          )}
        </div>
      )}

      {user.role !== "admin" && (
        <div className="ui-card space-y-3">
          <h3 className="text-base font-bold text-fauve-dark">Mes droits d'accès</h3>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {EMPLOYEE_MODULES.map((mod) => (
              <div key={mod} className="ui-detail-box flex items-center justify-between">
                <span className="!mb-0">{mod}</span>
                <strong className="capitalize text-fauve-dark">{user.permissions[mod]}</strong>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
