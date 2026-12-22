import {
  AlertTriangle,
  Baby,
  Bell,
  CheckCircle2,
  GitBranch,
  Plus,
  Search,
  ShieldAlert,
  Stethoscope,
} from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { ConfirmDeleteModal, Modal } from "../components/Modal";
import { RowActions } from "../components/RowActions";
import { useAuth } from "../context/AuthContext";
import type { Lapin } from "../types/lapin";
import type { AlerteElevage, DashboardData } from "../types/phase5";
import type {
  ConsanguiniteAnalyse,
  ReproductionResume,
  Saillie,
} from "../types/reproduction";

type EtatCycle = "" | "attente_palpation" | "gestante" | "mise_bas" | "negative";

function addDaysIso(isoDate: string, days: number): string {
  if (!isoDate) return "—";
  const d = new Date(`${isoDate}T00:00:00`);
  if (Number.isNaN(d.getTime())) return "—";
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}

function getEtatCycle(s: Saillie): Exclude<EtatCycle, ""> {
  if (s.mise_bas) return "mise_bas";
  if (s.palpation) return s.palpation.positive ? "gestante" : "negative";
  return "attente_palpation";
}

function cycleBadge(s: Saillie) {
  const etat = getEtatCycle(s);
  if (etat === "mise_bas") {
    return (
      <span className="ui-badge border-emerald-200 bg-emerald-50 text-emerald-700">
        Mise bas enregistrée
      </span>
    );
  }
  if (etat === "gestante") {
    return (
      <span className="ui-badge border-beige-fauve/70 bg-beige-cream text-fauve-dark">
        Gestante
      </span>
    );
  }
  if (etat === "negative") {
    return <span className="ui-badge border-red-200 bg-red-50 text-red-700">Palpation négative</span>;
  }
  return (
    <span className="ui-badge border-amber-200 bg-amber-50 text-amber-800">Attente palpation</span>
  );
}

export function ReproductionPage() {
  const { canAccess } = useAuth();
  const canWrite = canAccess("reproduction", "ecriture");
  const canReadLapins = canAccess("lapins", "lecture");

  const [saillies, setSaillies] = useState<Saillie[]>([]);
  const [resume, setResume] = useState<ReproductionResume | null>(null);
  const [consanguinite, setConsanguinite] = useState<ConsanguiniteAnalyse | null>(null);
  const [alertesRepro, setAlertesRepro] = useState<AlerteElevage[]>([]);
  const [lapins, setLapins] = useState<Lapin[]>([]);
  const [search, setSearch] = useState("");
  const [filterEtat, setFilterEtat] = useState<EtatCycle>("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // Modales
  const [formOpen, setFormOpen] = useState(false);
  const [editingSaillie, setEditingSaillie] = useState<Saillie | null>(null);
  const [previewSaillie, setPreviewSaillie] = useState<Saillie | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Saillie | null>(null);

  // Champs saillie
  const [femelleId, setFemelleId] = useState("");
  const [maleId, setMaleId] = useState("");
  const [dateSaillie, setDateSaillie] = useState(new Date().toISOString().slice(0, 10));

  // Formulaires palpation / mise bas dans l'aperçu
  const [palpOpen, setPalpOpen] = useState(false);
  const [palpDate, setPalpDate] = useState(new Date().toISOString().slice(0, 10));
  const [palpPositive, setPalpPositive] = useState(true);

  const [mbOpen, setMbOpen] = useState(false);
  const [mbDate, setMbDate] = useState(new Date().toISOString().slice(0, 10));
  const [mbNes, setMbNes] = useState(8);
  const [mbMorts, setMbMorts] = useState(0);
  const [mbMales, setMbMales] = useState(0);
  const [mbFemelles, setMbFemelles] = useState(0);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [sData, rData, cData, dData, lData] = await Promise.all([
        apiFetch<Saillie[]>("/api/reproduction/saillies"),
        apiFetch<ReproductionResume>("/api/reproduction/resume"),
        apiFetch<ConsanguiniteAnalyse>("/api/reproduction/consanguinite"),
        apiFetch<DashboardData>("/api/dashboard"),
        canReadLapins ? apiFetch<Lapin[]>("/api/lapins?actif=true") : Promise.resolve([]),
      ]);
      setSaillies(sData);
      setResume(rData);
      setConsanguinite(cData);
      setAlertesRepro(
        dData.alertes.filter(
          (a) =>
            a.type_alerte === "palpation" ||
            a.type_alerte === "boite_a_nid" ||
            a.type_alerte === "mise_bas",
        ),
      );
      setLapins(lData);
      setPreviewSaillie((prev) => (prev ? sData.find((item) => item.id === prev.id) ?? null : null));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Chargement impossible");
    } finally {
      setLoading(false);
    }
  }, [canReadLapins]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  function openCreateModal() {
    setEditingSaillie(null);
    setFemelleId("");
    setMaleId("");
    setDateSaillie(new Date().toISOString().slice(0, 10));
    setError(null);
    setFormOpen(true);
  }

  function openEditModal(s: Saillie) {
    setEditingSaillie(s);
    setFemelleId(s.femelle_id);
    setMaleId(s.male_id);
    setDateSaillie(s.date_saillie);
    setError(null);
    setFormOpen(true);
  }

  function openPreview(s: Saillie) {
    setPreviewSaillie(s);
    setPalpOpen(false);
    setMbOpen(false);
  }

  async function handleSaveSaillie(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (editingSaillie) {
        await apiFetch<Saillie>(`/api/reproduction/saillies/${editingSaillie.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            femelle_id: femelleId,
            male_id: maleId,
            date_saillie: dateSaillie,
          }),
        });
      } else {
        await apiFetch<Saillie>("/api/reproduction/saillies", {
          method: "POST",
          body: JSON.stringify({
            femelle_id: femelleId,
            male_id: maleId,
            date_saillie: dateSaillie,
          }),
        });
      }
      setFormOpen(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Enregistrement impossible");
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePalpation(e: FormEvent) {
    e.preventDefault();
    if (!previewSaillie) return;
    setError(null);
    try {
      await apiFetch(`/api/reproduction/saillies/${previewSaillie.id}/palpation`, {
        method: "POST",
        body: JSON.stringify({ date: palpDate, positive: palpPositive }),
      });
      setPalpOpen(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Enregistrement palpation impossible");
    }
  }

  async function handleMiseBas(e: FormEvent) {
    e.preventDefault();
    if (!previewSaillie) return;
    setError(null);
    try {
      await apiFetch(`/api/reproduction/saillies/${previewSaillie.id}/mise-bas`, {
        method: "POST",
        body: JSON.stringify({
          date: mbDate,
          nes: mbNes,
          morts: mbMorts,
          males: mbMales,
          femelles: mbFemelles,
        }),
      });
      setMbOpen(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Enregistrement mise bas impossible");
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<void>(`/api/reproduction/saillies/${deleteTarget.id}`, { method: "DELETE" });
      if (previewSaillie?.id === deleteTarget.id) setPreviewSaillie(null);
      setDeleteTarget(null);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Suppression impossible");
    } finally {
      setSubmitting(false);
    }
  }

  const femellesDisponibles = lapins.filter(
    (l) =>
      l.sexe === "femelle" &&
      (editingSaillie?.femelle_id === l.id || l.statut !== "gestante") &&
      l.statut !== "vendu" &&
      l.statut !== "decede",
  );
  const malesDisponibles = lapins.filter(
    (l) => l.sexe === "male" && l.statut !== "vendu" && l.statut !== "decede",
  );

  const filteredSaillies = saillies.filter((s) => {
    const q = search.trim().toLowerCase();
    const matchesSearch =
      !q ||
      s.femelle_code.toLowerCase().includes(q) ||
      s.male_code.toLowerCase().includes(q) ||
      s.date_saillie.includes(q);
    const matchesEtat = !filterEtat || getEtatCycle(s) === filterEtat;
    return matchesSearch && matchesEtat;
  });

  const selectedCoupleCompat =
    femelleId && maleId && consanguinite
      ? consanguinite.couples_actuels.find(
          (c) => c.femelle_id === femelleId && c.male_id === maleId,
        ) ?? null
      : null;

  return (
    <section className="space-y-4">
      {error && (
        <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      {alertesRepro.length > 0 && (
        <div className="ui-card space-y-2.5 border-l-4 border-l-amber-500 bg-amber-50/40">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-bold text-fauve-dark">
              <Bell className="h-4 w-4 text-amber-600" />
              Rappels reproduction ({alertesRepro.length})
            </div>
            <span className="text-xs text-encre-soft">Palpation J+12 · Boîte à nid · Mise bas</span>
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {alertesRepro.map((a) => {
              const target = saillies.find((s) => s.id === a.cible_id);
              return (
                <button
                  key={`${a.type_alerte}-${a.cible_id}`}
                  type="button"
                  onClick={() => target && openPreview(target)}
                  className="flex items-center justify-between rounded-xl border border-amber-200 bg-white px-3 py-2 text-left text-xs transition hover:border-fauve/60"
                >
                  <div>
                    <div className="font-semibold text-encre">{a.titre}</div>
                    <div className="text-encre-soft">Échéance : {a.echeance}</div>
                  </div>
                  <span
                    className={`ui-badge ${
                      a.en_retard
                        ? "border-red-200 bg-red-50 text-red-700"
                        : "border-amber-200 bg-amber-50 text-amber-800"
                    }`}
                  >
                    {a.en_retard
                      ? `Retard ${Math.abs(a.jours_restants)}j`
                      : a.jours_restants === 0
                        ? "Aujourd'hui"
                        : `Dans ${a.jours_restants}j`}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {resume && (
        <div className="grid gap-4 sm:grid-cols-3">
          <div
            className={`ui-card border-l-4 ${
              resume.ratio.ratio_ok ? "border-l-emerald-500" : "border-l-red-500"
            }`}
          >
            <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
              Ratio reproducteurs
            </div>
            <div className="my-1 text-2xl font-bold text-encre">
              {resume.ratio.nb_femelles} F / {resume.ratio.nb_males} M
            </div>
            <div
              className={`text-xs font-medium ${
                resume.ratio.alerte ? "text-red-700" : "text-emerald-700"
              }`}
            >
              {resume.ratio.alerte ?? "Conforme (≤ 7:1)"}
            </div>
          </div>
          <div className="ui-card">
            <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
              Fertilité
            </div>
            <div className="my-1 text-2xl font-bold text-encre">
              {Math.round(resume.taux_fertilite * 100)} %
            </div>
            <div className="text-xs text-encre-soft">
              Cible : {Math.round(resume.taux_fertilite_cible * 100)} %
            </div>
          </div>
          <div className="ui-card">
            <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
              Fécondité
            </div>
            <div className="my-1 text-2xl font-bold text-encre">
              {Math.round(resume.taux_fecondite * 100)} %
            </div>
            <div className="text-xs text-encre-soft">
              Cible : {Math.round(resume.taux_fecondite_cible * 100)} %
            </div>
          </div>
        </div>
      )}

      <div className="ui-toolbar">
        <div className="flex flex-1 flex-wrap items-center gap-2.5">
          <div className="relative min-w-[210px] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-encre-soft" />
            <input
              type="search"
              className="!pl-9"
              placeholder="Filtrer par code femelle, mâle ou date…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="!w-auto min-w-[180px]"
            value={filterEtat}
            onChange={(e) => setFilterEtat(e.target.value as EtatCycle)}
          >
            <option value="">Tous les cycles</option>
            <option value="attente_palpation">En attente de palpation</option>
            <option value="gestante">Gestantes</option>
            <option value="mise_bas">Mises bas enregistrées</option>
            <option value="negative">Palpations négatives</option>
          </select>
        </div>
        {canWrite && (
          <button type="button" className="ui-btn-primary" onClick={openCreateModal}>
            <Plus className="h-4 w-4" />
            Nouvelle saillie
          </button>
        )}
      </div>

      {loading ? (
        <div className="ui-card py-10 text-center text-sm text-encre-soft">
          Chargement des saillies…
        </div>
      ) : filteredSaillies.length === 0 ? (
        <div className="ui-card py-10 text-center text-sm text-encre-soft">
          Aucune saillie ne correspond aux filtres.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filteredSaillies.map((s) => (
            <article
              key={s.id}
              className="ui-card flex flex-col justify-between gap-3 transition hover:border-fauve/45"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-base font-bold text-encre">
                    {s.femelle_code} × {s.male_code}
                  </div>
                  <div className="text-xs text-encre-soft">Saillie le {s.date_saillie}</div>
                </div>
                {cycleBadge(s)}
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-lg bg-fond px-2.5 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-encre-soft">
                    Palpation (J+12)
                  </div>
                  <div className="mt-0.5 font-semibold text-encre">
                    {s.palpation
                      ? `${s.palpation.date} (${s.palpation.positive ? "✅ +" : "❌ -"})`
                      : `Prévue ${s.date_palpation_estimee}`}
                  </div>
                </div>
                <div className="rounded-lg bg-fond px-2.5 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-encre-soft">
                    Mise bas (J+30)
                  </div>
                  <div className="mt-0.5 font-semibold text-encre">
                    {s.mise_bas
                      ? `${s.mise_bas.date} (${s.mise_bas.vivants}/${s.mise_bas.nes} viv.)`
                      : `Estimée ${s.mise_bas_estimee}`}
                  </div>
                </div>
              </div>

              {s.mise_bas?.portee && (
                <div className="rounded-lg border border-beige-fauve/50 bg-beige-cream/35 px-2.5 py-2 text-xs text-fauve-dark">
                  <div>
                    Sevrage prévu : <strong>{s.mise_bas.portee.date_sevrage}</strong> · Vente dès{" "}
                    <strong>{s.mise_bas.portee.date_vente_prevue}</strong>
                  </div>
                  <div className="mt-0.5 text-[11px] text-encre-soft">
                    Prochaine saillie conseillée : {s.mise_bas.portee.date_prochaine_saillie}
                  </div>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-beige-soft/70 pt-2.5">
                <div className="flex flex-wrap gap-1.5">
                  {canWrite && !s.palpation && !s.mise_bas && (
                    <button
                      type="button"
                      className="ui-btn !px-2.5 !py-1 text-xs"
                      onClick={() => {
                        openPreview(s);
                        setPalpOpen(true);
                      }}
                    >
                      <Stethoscope className="h-3.5 w-3.5" />
                      Palpation
                    </button>
                  )}
                  {canWrite && !s.mise_bas && (!s.palpation || s.palpation.positive) && (
                    <button
                      type="button"
                      className="ui-btn-primary !px-2.5 !py-1 text-xs"
                      onClick={() => {
                        openPreview(s);
                        setMbOpen(true);
                      }}
                    >
                      <Baby className="h-3.5 w-3.5" />
                      Mise bas
                    </button>
                  )}
                </div>
                <RowActions
                  onPreview={() => openPreview(s)}
                  onEdit={() => openEditModal(s)}
                  onDelete={() => setDeleteTarget(s)}
                  canEdit={canWrite}
                  canDelete={canWrite}
                />
              </div>
            </article>
          ))}
        </div>
      )}

      {consanguinite && (
        <div className="space-y-4 pt-2">
          <div className="ui-card space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <GitBranch className="h-4 w-4 text-fauve" />
                <h3 className="text-base font-bold text-fauve-dark">
                  Consanguinité des couples reproducteurs
                </h3>
              </div>
              <span className="text-xs text-encre-soft">
                Analyse généalogique sur 4 générations
              </span>
            </div>

            {consanguinite.couples_actuels.length === 0 ? (
              <p className="text-sm text-encre-soft">
                Ajoutez au moins un mâle et une femelle actifs pour visualiser la matrice de
                consanguinité.
              </p>
            ) : (
              <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                {consanguinite.couples_actuels.map((c) => (
                  <div
                    key={`${c.femelle_id}-${c.male_id}`}
                    className={`rounded-xl border p-3 text-xs ${
                      c.compatible
                        ? "border-emerald-200 bg-emerald-50/40"
                        : "border-red-200 bg-red-50/50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <strong className="text-sm text-encre">
                        {c.femelle_code} × {c.male_code}
                      </strong>
                      {c.compatible ? (
                        <span className="ui-badge border-emerald-200 bg-emerald-50 text-emerald-700">
                          <CheckCircle2 className="mr-1 inline h-3 w-3" />
                          Compatible (0%)
                        </span>
                      ) : (
                        <span className="ui-badge border-red-200 bg-red-50 text-red-700">
                          <ShieldAlert className="mr-1 inline h-3 w-3" />
                          Consanguin ({Math.round(c.taux_consanguinite * 100)}%)
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-encre-soft">{c.motif}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="ui-card space-y-3">
            <h3 className="text-base font-bold text-fauve-dark">
              Renouvellement des reproducteurs &amp; Descendants croisables
            </h3>

            {consanguinite.recommandations.length === 0 ? (
              <p className="text-sm text-encre-soft">Aucun reproducteur actif enregistré.</p>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                {consanguinite.recommandations.map((rec) => (
                  <div
                    key={rec.reproducteur_id}
                    className="rounded-xl border border-beige-soft bg-fond/60 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <strong className="text-sm text-encre">{rec.code}</strong>
                        <span className="ml-1.5 capitalize text-encre-soft">
                          ({rec.sexe}
                          {rec.race ? ` · ${rec.race}` : ""}
                          {rec.couleur ? ` · ${rec.couleur}` : ""})
                        </span>
                      </div>
                      <span
                        className={`ui-badge ${
                          rec.priorite === "prioritaire"
                            ? "border-red-200 bg-red-50 text-red-700"
                            : rec.priorite === "anticiper"
                              ? "border-amber-200 bg-amber-50 text-amber-800"
                              : "border-emerald-200 bg-emerald-50 text-emerald-700"
                        }`}
                      >
                        {rec.priorite === "prioritaire"
                          ? "Renouveler"
                          : rec.priorite === "anticiper"
                            ? "À anticiper"
                            : "OK"}
                      </span>
                    </div>
                    <div className="mt-1 text-encre-soft">
                      {rec.age_mois !== null ? `${rec.age_mois} mois · ` : ""}
                      {rec.nb_portees} portée(s) · {rec.nb_partenaires_compatibles} partenaire(s)
                      compatible(s)
                    </div>
                    <p className="mt-1.5 font-medium text-encre">{rec.raison}</p>
                    {rec.descendants_croisables.length > 0 && (
                      <div className="mt-2 rounded-lg border border-emerald-200 bg-emerald-50/50 p-2 text-emerald-800">
                        <strong>Descendants croisables en remplacement :</strong>
                        <ul className="mt-1 list-disc space-y-0.5 pl-4">
                          {rec.descendants_croisables.map((desc) => (
                            <li key={desc}>{desc}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {rec.conseil_externe && (
                      <div className="mt-2 rounded-lg border border-amber-200 bg-amber-50/60 p-2 text-amber-900">
                        {rec.conseil_externe}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            {consanguinite.releve_croisable.length > 0 && (
              <div className="space-y-2 pt-2">
                <h4 className="text-sm font-bold text-fauve-dark">
                  Relève &amp; jeunes sujets : compatibilités de croisement
                </h4>
                <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                  {consanguinite.releve_croisable.map((rel) => (
                    <div
                      key={rel.id}
                      className="rounded-xl border border-beige-fauve/50 bg-beige-cream/25 p-2.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <strong className="text-encre">
                          {rel.code} ({rel.sexe})
                        </strong>
                        <span
                          className={`ui-badge ${
                            rel.pret_reproduction
                              ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                              : "border-amber-200 bg-amber-50 text-amber-800"
                          }`}
                        >
                          {rel.pret_reproduction
                            ? "Prêt repro (≥ 5 mois)"
                            : rel.date_maturite_repro
                              ? `Maturité ${rel.date_maturite_repro}`
                              : "En croissance"}
                        </span>
                      </div>
                      <div className="mt-1 text-encre-soft">
                        {rel.partenaires_compatibles.length > 0 ? (
                          <span>
                            Croisable sans consanguinité avec :{" "}
                            <strong className="text-emerald-800">
                              {rel.partenaires_compatibles.join(", ")}
                            </strong>
                          </span>
                        ) : (
                          <span className="text-amber-800">
                            Aucun reproducteur actuel non apparenté — renouvellement extérieur
                            requis pour reproduire ce sujet.
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      <Modal
        open={formOpen}
        title={editingSaillie ? "Modifier la saillie" : "Nouvelle saillie"}
        onClose={() => setFormOpen(false)}
      >
        <form onSubmit={handleSaveSaillie} className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          <label className="ui-field">
            Femelle *
            <select required value={femelleId} onChange={(e) => setFemelleId(e.target.value)}>
              <option value="">Choisir une femelle…</option>
              {femellesDisponibles.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.code} ({f.statut})
                </option>
              ))}
            </select>
          </label>
          <label className="ui-field">
            Mâle *
            <select required value={maleId} onChange={(e) => setMaleId(e.target.value)}>
              <option value="">Choisir un mâle…</option>
              {malesDisponibles.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.code}
                </option>
              ))}
            </select>
          </label>
          <label className="ui-field sm:col-span-2">
            Date de saillie *
            <input
              type="date"
              required
              value={dateSaillie}
              onChange={(e) => setDateSaillie(e.target.value)}
            />
          </label>
          <div className="grid grid-cols-2 gap-2.5 rounded-xl bg-fond p-3 text-xs sm:col-span-2">
            <div>
              <span className="text-encre-soft">Palpation prévue (J+12) : </span>
              <strong className="text-encre">{addDaysIso(dateSaillie, 12)}</strong>
            </div>
            <div>
              <span className="text-encre-soft">Mise bas estimée (J+30) : </span>
              <strong className="text-encre">{addDaysIso(dateSaillie, 30)}</strong>
            </div>
          </div>
          {selectedCoupleCompat && (
            <div
              className={`flex items-start gap-2 rounded-xl border p-3 text-xs sm:col-span-2 ${
                selectedCoupleCompat.compatible
                  ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "border-red-300 bg-red-50 text-red-800"
              }`}
            >
              {selectedCoupleCompat.compatible ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              ) : (
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              )}
              <div>
                <strong>
                  {selectedCoupleCompat.compatible
                    ? "Couple compatible (0% consanguinité)"
                    : `Attention consanguinité (${Math.round(selectedCoupleCompat.taux_consanguinite * 100)}%)`}
                </strong>
                <div>{selectedCoupleCompat.motif}</div>
              </div>
            </div>
          )}
          <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
            <button type="button" className="ui-btn" onClick={() => setFormOpen(false)}>
              Annuler
            </button>
            <button type="submit" className="ui-btn-primary" disabled={submitting}>
              {submitting ? "Enregistrement…" : editingSaillie ? "Mettre à jour" : "Enregistrer"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={previewSaillie !== null}
        title={
          previewSaillie
            ? `Cycle ${previewSaillie.femelle_code} × ${previewSaillie.male_code}`
            : ""
        }
        onClose={() => setPreviewSaillie(null)}
        wide
      >
        {previewSaillie && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
              <div className="ui-detail-box">
                <span>Date saillie</span>
                <strong>{previewSaillie.date_saillie}</strong>
              </div>
              <div className="ui-detail-box">
                <span>Palpation J+12</span>
                <strong>{previewSaillie.date_palpation_estimee}</strong>
              </div>
              <div className="ui-detail-box">
                <span>Mise bas estimée</span>
                <strong>{previewSaillie.mise_bas_estimee}</strong>
              </div>
              <div className="ui-detail-box">
                <span>Palpation</span>
                <strong>
                  {previewSaillie.palpation
                    ? `${previewSaillie.palpation.date} (${previewSaillie.palpation.positive ? "Positive" : "Négative"})`
                    : "En attente"}
                </strong>
              </div>
              <div className="ui-detail-box">
                <span>Mise bas</span>
                <strong>
                  {previewSaillie.mise_bas
                    ? `${previewSaillie.mise_bas.date} (${previewSaillie.mise_bas.vivants}/${previewSaillie.mise_bas.nes})`
                    : "En attente"}
                </strong>
              </div>
            </div>

            {previewSaillie.mise_bas?.portee && (
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
                <div className="ui-detail-box">
                  <span>Sevrage prévu</span>
                  <strong>{previewSaillie.mise_bas.portee.date_sevrage}</strong>
                </div>
                <div className="ui-detail-box">
                  <span>Vente prévue</span>
                  <strong>{previewSaillie.mise_bas.portee.date_vente_prevue}</strong>
                </div>
                <div className="ui-detail-box">
                  <span>Prochaine saillie</span>
                  <strong>{previewSaillie.mise_bas.portee.date_prochaine_saillie}</strong>
                </div>
              </div>
            )}

            {canWrite && (
              <div className="flex flex-wrap gap-2">
                {!previewSaillie.palpation && !previewSaillie.mise_bas && (
                  <button
                    type="button"
                    className="ui-btn"
                    onClick={() => setPalpOpen((v) => !v)}
                  >
                    <Stethoscope className="h-4 w-4" />
                    Saisir palpation
                  </button>
                )}
                {!previewSaillie.mise_bas &&
                  (!previewSaillie.palpation || previewSaillie.palpation.positive) && (
                    <button
                      type="button"
                      className="ui-btn-primary"
                      onClick={() => setMbOpen((v) => !v)}
                    >
                      <Baby className="h-4 w-4" />
                      Saisir mise bas
                    </button>
                  )}
              </div>
            )}

            {palpOpen && (
              <form
                onSubmit={handlePalpation}
                className="ui-card grid grid-cols-1 gap-3.5 bg-fond sm:grid-cols-2"
              >
                <label className="ui-field">
                  Date palpation
                  <input
                    type="date"
                    required
                    value={palpDate}
                    onChange={(e) => setPalpDate(e.target.value)}
                  />
                </label>
                <label className="ui-field">
                  Résultat
                  <select
                    value={palpPositive ? "true" : "false"}
                    onChange={(e) => setPalpPositive(e.target.value === "true")}
                  >
                    <option value="true">Positive (gestante)</option>
                    <option value="false">Négative (vide)</option>
                  </select>
                </label>
                <div className="sm:col-span-2 rounded-lg bg-beige-cream/40 px-3 py-2 text-xs text-fauve-dark">
                  Les lapereaux vivants seront créés automatiquement dans Engraissement et Lapins
                  avec la date de sevrage calculée. Si les sexes ne sont pas encore connus (0/0), ils
                  seront marqués <em>À sexer</em> et modifiables plus tard.
                </div>
                <div className="flex justify-end gap-2 sm:col-span-2">
                  <button type="button" className="ui-btn" onClick={() => setPalpOpen(false)}>
                    Annuler
                  </button>
                  <button type="submit" className="ui-btn-primary">
                    Valider palpation
                  </button>
                </div>
              </form>
            )}

            {mbOpen && (
              <form
                onSubmit={handleMiseBas}
                className="ui-card grid grid-cols-1 gap-3.5 bg-fond sm:grid-cols-2"
              >
                <label className="ui-field">
                  Date mise bas
                  <input
                    type="date"
                    required
                    value={mbDate}
                    onChange={(e) => setMbDate(e.target.value)}
                  />
                </label>
                <label className="ui-field">
                  Total nés
                  <input
                    type="number"
                    min={0}
                    required
                    value={mbNes}
                    onChange={(e) => setMbNes(Number(e.target.value))}
                  />
                </label>
                <label className="ui-field">
                  Morts à la naissance
                  <input
                    type="number"
                    min={0}
                    value={mbMorts}
                    onChange={(e) => setMbMorts(Number(e.target.value))}
                  />
                </label>
                <label className="ui-field">
                  Mâles / Femelles
                  <div className="flex gap-2">
                    <input
                      type="number"
                      min={0}
                      placeholder="M"
                      value={mbMales}
                      onChange={(e) => setMbMales(Number(e.target.value))}
                    />
                    <input
                      type="number"
                      min={0}
                      placeholder="F"
                      value={mbFemelles}
                      onChange={(e) => setMbFemelles(Number(e.target.value))}
                    />
                  </div>
                </label>
                <div className="sm:col-span-2 rounded-lg bg-beige-cream/40 px-3 py-2 text-xs text-fauve-dark">
                  Les lapereaux vivants seront créés automatiquement dans Engraissement et Lapins
                  avec la date de sevrage calculée. Si les sexes ne sont pas encore connus (0/0), ils
                  seront marqués <em>À sexer</em> et modifiables plus tard.
                </div>
                <div className="flex justify-end gap-2 sm:col-span-2">
                  <button type="button" className="ui-btn" onClick={() => setMbOpen(false)}>
                    Annuler
                  </button>
                  <button type="submit" className="ui-btn-primary">
                    Valider mise bas
                  </button>
                </div>
              </form>
            )}
          </div>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title="Supprimer cette saillie"
        message={
          deleteTarget
            ? `Supprimer le cycle ${deleteTarget.femelle_code} × ${deleteTarget.male_code} du ${deleteTarget.date_saillie} ?`
            : ""
        }
        loading={submitting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </section>
  );
}
