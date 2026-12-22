import { CalendarCheck, CheckCircle2, Clock, Plus, Search, Trash2 } from "lucide-react";
import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { ConfirmDeleteModal, Modal } from "../components/Modal";
import { RowActions } from "../components/RowActions";
import { useAuth } from "../context/AuthContext";
import { STATUTS_LAPIN, type Lapin, type SexeLapin, type StatutLapin } from "../types/lapin";
import type { LapereauPortee, PorteeDetail, Rationnement } from "../types/phase4";

type FilterPhaseEng =
  | "en_cours"
  | "maternite"
  | "sevres"
  | "prets_vente"
  | "age_repro"
  | "sortis"
  | "tous";

interface LapereauItem {
  id: string;
  code: string;
  nom: string | null;
  sexe: SexeLapin;
  race: string | null;
  couleur: string | null;
  statut: StatutLapin;
  date_naissance: string | null;
  portee: PorteeDetail | null;
}

function calcAgeDays(dateNaissance: string | null): number | null {
  if (!dateNaissance) return null;
  const birth = new Date(`${dateNaissance}T00:00:00`);
  const diff = Math.floor((Date.now() - birth.getTime()) / (1000 * 60 * 60 * 24));
  return Number.isNaN(diff) || diff < 0 ? null : diff;
}

function calcVenteDate(item: LapereauItem): string {
  if (item.portee) return item.portee.date_vente_prevue;
  if (!item.date_naissance) return "—";
  const d = new Date(`${item.date_naissance}T00:00:00`);
  if (Number.isNaN(d.getTime())) return "—";
  d.setDate(d.getDate() + 70);
  return d.toISOString().slice(0, 10);
}

function computePhase(item: LapereauItem): {
  label: string;
  ageLabel: string | null;
  badgeClass: string;
  days: number | null;
} {
  const days = calcAgeDays(item.date_naissance);
  const ageLabel =
    days === null
      ? null
      : days < 70
        ? `${days} j (${Math.floor(days / 7)} sem.)`
        : `${days} j (~${Math.floor(days / 30)} mois)`;

  if (item.statut === "vendu") {
    return {
      label: "Vendu",
      ageLabel,
      badgeClass: "ui-badge border-stone-200 bg-stone-100 text-stone-600",
      days,
    };
  }
  if (item.statut === "decede") {
    return {
      label: "Décédé",
      ageLabel,
      badgeClass: "ui-badge border-stone-200 bg-stone-100 text-stone-600",
      days,
    };
  }
  if (item.statut !== "engraissement") {
    return {
      label: `Repro (${item.statut})`,
      ageLabel,
      badgeClass: "ui-badge border-emerald-200 bg-emerald-50 text-emerald-700",
      days,
    };
  }
  if (item.portee && !item.portee.sevrage_effectif_date && (days === null || days < 35)) {
    return {
      label: "Maternité (< J+35)",
      ageLabel,
      badgeClass: "ui-badge border-amber-200 bg-amber-50 text-amber-800",
      days,
    };
  }
  if (days !== null && days >= 150) {
    return {
      label: "Âge repro (≥ 5 mois)",
      ageLabel,
      badgeClass: "ui-badge border-beige-fauve/70 bg-beige-cream text-fauve-dark",
      days,
    };
  }
  if (days !== null && days >= 70) {
    return {
      label: "Prêt vente (≥ 10 sem.)",
      ageLabel,
      badgeClass: "ui-badge border-emerald-200 bg-emerald-50 text-emerald-700",
      days,
    };
  }
  return {
    label: "Engraissement",
    ageLabel,
    badgeClass: "ui-badge border-amber-200 bg-amber-50 text-amber-800",
    days,
  };
}

function formatSexe(sexe: SexeLapin): string {
  if (sexe === "inconnu") return "À sexer";
  return sexe === "femelle" ? "Femelle" : "Mâle";
}

export function EngraissementPage() {
  const { canAccess } = useAuth();
  const canWrite = canAccess("engraissement", "ecriture");
  const canReadLapins = canAccess("lapins", "lecture");
  const canWriteLapins = canAccess("lapins", "ecriture");

  const [portees, setPortees] = useState<PorteeDetail[]>([]);
  const [extraLapins, setExtraLapins] = useState<Lapin[]>([]);
  const [rationnement, setRationnement] = useState<Rationnement | null>(null);
  const [search, setSearch] = useState("");
  const [filterPhase, setFilterPhase] = useState<FilterPhaseEng>("en_cours");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // Modales
  const [peseeCreateOpen, setPeseeCreateOpen] = useState(false);
  const [sevrageModalOpen, setSevrageModalOpen] = useState(false);
  const [previewItem, setPreviewItem] = useState<LapereauItem | null>(null);
  const [editingItem, setEditingItem] = useState<LapereauItem | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<LapereauItem | null>(null);

  // Formulaire pesée
  const [peseePorteeId, setPeseePorteeId] = useState("");
  const [peseeDate, setPeseeDate] = useState(new Date().toISOString().slice(0, 10));
  const [poidsMoy, setPoidsMoy] = useState(1200);

  // Formulaire sevrage / mortalité de portée
  const [sevragePorteeId, setSevragePorteeId] = useState("");
  const [editSevrageDate, setEditSevrageDate] = useState("");
  const [editMortsMat, setEditMortsMat] = useState(0);
  const [editMortsEng, setEditMortsEng] = useState(0);

  // Formulaire édition lapereau
  const [editCode, setEditCode] = useState("");
  const [editNom, setEditNom] = useState("");
  const [editSexe, setEditSexe] = useState<SexeLapin>("inconnu");
  const [editRace, setEditRace] = useState("");
  const [editCouleur, setEditCouleur] = useState("");
  const [editStatut, setEditStatut] = useState<StatutLapin>("engraissement");

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [pData, rData, lData] = await Promise.all([
        apiFetch<PorteeDetail[]>("/api/engraissement/portees"),
        apiFetch<Rationnement>("/api/engraissement/rationnement"),
        canReadLapins ? apiFetch<Lapin[]>("/api/lapins") : Promise.resolve([]),
      ]);
      setPortees(pData);
      setRationnement(rData);
      setExtraLapins(lData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Chargement impossible");
    } finally {
      setLoading(false);
    }
  }, [canReadLapins]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const items = useMemo<LapereauItem[]>(() => {
    const byId = new Map<string, LapereauItem>();
    const porteeById = new Map(portees.map((p) => [p.id, p]));

    for (const p of portees) {
      for (const lap of p.lapereaux as LapereauPortee[]) {
        byId.set(lap.id, {
          id: lap.id,
          code: lap.code,
          nom: lap.nom,
          sexe: lap.sexe,
          race: lap.race,
          couleur: lap.couleur,
          statut: lap.statut as StatutLapin,
          date_naissance: lap.date_naissance,
          portee: p,
        });
      }
    }

    for (const lap of extraLapins) {
      if (lap.statut === "engraissement" || lap.portee_id !== null) {
        if (!byId.has(lap.id)) {
          byId.set(lap.id, {
            id: lap.id,
            code: lap.code,
            nom: lap.nom,
            sexe: lap.sexe,
            race: lap.race,
            couleur: lap.couleur,
            statut: lap.statut,
            date_naissance: lap.date_naissance,
            portee: lap.portee_id ? porteeById.get(lap.portee_id) ?? null : null,
          });
        }
      }
    }

    return Array.from(byId.values()).sort((a, b) => {
      const da = a.date_naissance ?? "";
      const db = b.date_naissance ?? "";
      if (da !== db) return db.localeCompare(da);
      return a.code.localeCompare(b.code);
    });
  }, [portees, extraLapins]);

  useEffect(() => {
    setPreviewItem((prev) => (prev ? items.find((i) => i.id === prev.id) ?? null : null));
  }, [items]);

  function openCreatePesee(defaultPorteeId?: string) {
    setPeseePorteeId(defaultPorteeId ?? portees[0]?.id ?? "");
    setPeseeDate(new Date().toISOString().slice(0, 10));
    setPoidsMoy(1200);
    setError(null);
    setPeseeCreateOpen(true);
  }

  function openSevrageModal(portee?: PorteeDetail | null) {
    const target = portee ?? portees[0];
    if (!target) return;
    setSevragePorteeId(target.id);
    setEditSevrageDate(target.sevrage_effectif_date ?? new Date().toISOString().slice(0, 10));
    setEditMortsMat(target.morts_maternite);
    setEditMortsEng(target.morts_engraissement);
    setError(null);
    setSevrageModalOpen(true);
  }

  function handleSelectSevragePortee(id: string) {
    setSevragePorteeId(id);
    const p = portees.find((item) => item.id === id);
    if (p) {
      setEditSevrageDate(p.sevrage_effectif_date ?? new Date().toISOString().slice(0, 10));
      setEditMortsMat(p.morts_maternite);
      setEditMortsEng(p.morts_engraissement);
    }
  }

  function openEditLapereau(item: LapereauItem) {
    setEditingItem(item);
    setEditCode(item.code);
    setEditNom(item.nom ?? "");
    setEditSexe(item.sexe);
    setEditRace(item.race ?? "");
    setEditCouleur(item.couleur ?? "");
    setEditStatut(item.statut);
    setError(null);
  }

  async function handleCreatePesee(e: FormEvent) {
    e.preventDefault();
    if (!peseePorteeId) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch(`/api/engraissement/portees/${peseePorteeId}/pesees`, {
        method: "POST",
        body: JSON.stringify({ date: peseeDate, poids_moyen_g: poidsMoy }),
      });
      setPeseeCreateOpen(false);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Enregistrement pesée impossible");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSaveSevragePortee(e: FormEvent) {
    e.preventDefault();
    const target = portees.find((p) => p.id === sevragePorteeId);
    if (!target) return;
    setSubmitting(true);
    setError(null);
    try {
      if (!target.sevrage_effectif_date && editSevrageDate) {
        await apiFetch(`/api/engraissement/portees/${target.id}/sevrage`, {
          method: "POST",
          body: JSON.stringify({ date: editSevrageDate, morts_maternite: editMortsMat }),
        });
        if (editMortsEng > 0) {
          await apiFetch(`/api/engraissement/portees/${target.id}/mortalite`, {
            method: "POST",
            body: JSON.stringify({ morts_engraissement: editMortsEng }),
          });
        }
      } else {
        await apiFetch(`/api/engraissement/portees/${target.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            sevrage_effectif_date: editSevrageDate || null,
            morts_maternite: editMortsMat,
            morts_engraissement: editMortsEng,
          }),
        });
      }
      setSevrageModalOpen(false);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Mise à jour impossible");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSaveLapereau(e: FormEvent) {
    e.preventDefault();
    if (!editingItem) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch(`/api/lapins/${editingItem.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          code: editCode.trim(),
          nom: editNom.trim() || null,
          sexe: editSexe,
          race: editRace.trim() || null,
          couleur: editCouleur.trim() || null,
          statut: editStatut,
        }),
      });
      setEditingItem(null);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Modification impossible");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleQuickStatut(item: LapereauItem, newStatut: StatutLapin) {
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch(`/api/lapins/${item.id}`, {
        method: "PATCH",
        body: JSON.stringify({ statut: newStatut }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Changement de statut impossible");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDeletePesee(peseeId: string) {
    setError(null);
    try {
      await apiFetch<void>(`/api/engraissement/pesees/${peseeId}`, { method: "DELETE" });
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Suppression pesée impossible");
    }
  }

  async function handleConfirmDeleteLapereau() {
    if (!deleteTarget) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<void>(`/api/lapins/${deleteTarget.id}`, { method: "DELETE" });
      if (previewItem?.id === deleteTarget.id) setPreviewItem(null);
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Suppression impossible");
    } finally {
      setSubmitting(false);
    }
  }

  const filteredItems = items.filter((item) => {
    const q = search.trim().toLowerCase();
    const matchesSearch =
      !q ||
      item.code.toLowerCase().includes(q) ||
      (item.nom?.toLowerCase().includes(q) ?? false) ||
      (item.race?.toLowerCase().includes(q) ?? false) ||
      (item.couleur?.toLowerCase().includes(q) ?? false) ||
      (item.date_naissance?.includes(q) ?? false);
    if (!matchesSearch) return false;

    const phase = computePhase(item);
    if (filterPhase === "en_cours") return item.statut === "engraissement";
    if (filterPhase === "maternite") {
      return (
        item.statut === "engraissement" &&
        Boolean(item.portee && !item.portee.sevrage_effectif_date) &&
        (phase.days === null || phase.days < 35)
      );
    }
    if (filterPhase === "sevres") {
      return (
        item.statut === "engraissement" &&
        (Boolean(item.portee?.sevrage_effectif_date) || (phase.days !== null && phase.days >= 35))
      );
    }
    if (filterPhase === "prets_vente") {
      return item.statut === "engraissement" && phase.days !== null && phase.days >= 70;
    }
    if (filterPhase === "age_repro") {
      return item.statut === "engraissement" && phase.days !== null && phase.days >= 150;
    }
    if (filterPhase === "sortis") return item.statut !== "engraissement";
    return true;
  });

  return (
    <section className="space-y-4">
      {error && (
        <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      {rationnement && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="ui-card border-l-4 border-l-fauve">
            <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
              Ration du jour ({rationnement.date_calcul})
            </div>
            <div className="my-1 text-2xl font-bold text-encre">
              {rationnement.total_kg_par_jour} kg/j
            </div>
            <div className="text-xs text-encre-soft">{rationnement.total_g_par_jour} g/j au total</div>
            <div className="mt-1 text-[11px] text-fauve-dark">
              Engraissement : 400–480 g/j pour 4 lapereaux (100–120 g/sujet)
            </div>
          </div>
          {rationnement.lignes.map((l) => (
            <div className="ui-card" key={l.categorie}>
              <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
                {l.categorie}
              </div>
              <div className="my-1 text-2xl font-bold text-encre">{l.total_g} g/j</div>
              <div className="text-xs text-encre-soft">
                {l.effectif} × {l.ration_unitaire_g} g
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="ui-toolbar">
        <div className="flex flex-1 flex-wrap items-center gap-2.5">
          <div className="relative min-w-[210px] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-encre-soft" />
            <input
              type="search"
              className="!pl-9"
              placeholder="Rechercher un lapereau (code, nom, couleur, date)…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="!w-auto min-w-[210px]"
            value={filterPhase}
            onChange={(e) => setFilterPhase(e.target.value as FilterPhaseEng)}
          >
            <option value="en_cours">En engraissement (actifs)</option>
            <option value="maternite">En maternité (&lt; sevrage)</option>
            <option value="sevres">Sevrés en croissance</option>
            <option value="prets_vente">Prêts pour la vente (≥ 10 sem.)</option>
            <option value="age_repro">Âge reproduction (≥ 5 mois)</option>
            <option value="sortis">Sortis (vendus / reproducteurs)</option>
            <option value="tous">Tous les lapereaux</option>
          </select>
        </div>
        {canWrite && (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              className="ui-btn"
              disabled={portees.length === 0}
              onClick={() => openSevrageModal()}
            >
              <CalendarCheck className="h-4 w-4" />
              Sevrage / Pertes
            </button>
            <button
              type="button"
              className="ui-btn-primary"
              disabled={portees.length === 0}
              onClick={() => openCreatePesee()}
            >
              <Plus className="h-4 w-4" />
              Nouvelle pesée
            </button>
          </div>
        )}
      </div>

      <div className="ui-table-wrap">
        {loading ? (
          <p className="py-10 text-center text-sm text-encre-soft">
            Chargement des lapereaux en engraissement…
          </p>
        ) : filteredItems.length === 0 ? (
          <p className="py-10 text-center text-sm text-encre-soft">
            Aucun lapereau ne correspond aux filtres.
          </p>
        ) : (
          <table className="ui-table">
            <thead>
              <tr>
                <th>Lapereau</th>
                <th>Sexe</th>
                <th>Race &amp; Couleur</th>
                <th>Naissance &amp; Âge</th>
                <th>Sevrage</th>
                <th>Vente dès</th>
                <th>Dernière pesée</th>
                <th>Phase</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.map((item) => {
                const phase = computePhase(item);
                const lastPesee =
                  item.portee && item.portee.pesees.length > 0
                    ? item.portee.pesees[item.portee.pesees.length - 1]
                    : null;
                return (
                  <tr key={item.id}>
                    <td>
                      <strong className="text-encre">{item.code}</strong>
                      {item.nom && <div className="text-xs text-encre-soft">{item.nom}</div>}
                    </td>
                    <td>{formatSexe(item.sexe)}</td>
                    <td>{[item.race, item.couleur].filter(Boolean).join(" · ") || "—"}</td>
                    <td>
                      <div>{item.date_naissance ?? "—"}</div>
                      {phase.ageLabel && (
                        <div className="text-xs text-encre-soft">{phase.ageLabel}</div>
                      )}
                    </td>
                    <td>
                      {item.portee ? (
                        item.portee.sevrage_effectif_date ? (
                          <span className="ui-badge border-emerald-200 bg-emerald-50 text-emerald-700">
                            Sevré {item.portee.sevrage_effectif_date}
                          </span>
                        ) : (
                          <span className="ui-badge border-amber-200 bg-amber-50 text-amber-800">
                            Prévu {item.portee.date_sevrage_prevue}
                          </span>
                        )
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>{calcVenteDate(item)}</td>
                    <td>{lastPesee ? `${lastPesee.poids_moyen_g} g (${lastPesee.date})` : "—"}</td>
                    <td>
                      <span className={phase.badgeClass}>{phase.label}</span>
                    </td>
                    <td>
                      <RowActions
                        onPreview={() => setPreviewItem(item)}
                        onEdit={() => openEditLapereau(item)}
                        onDelete={() => setDeleteTarget(item)}
                        canEdit={canWriteLapins}
                        canDelete={canWriteLapins}
                      />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      <Modal
        open={peseeCreateOpen}
        title="Enregistrer une pesée de lot"
        onClose={() => setPeseeCreateOpen(false)}
      >
        <form onSubmit={handleCreatePesee} className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          <label className="ui-field sm:col-span-2">
            Lot / Date de naissance *
            <select
              required
              value={peseePorteeId}
              onChange={(e) => setPeseePorteeId(e.target.value)}
            >
              <option value="">Choisir un lot…</option>
              {portees.map((p) => (
                <option key={p.id} value={p.id}>
                  Lot né le {p.date_mise_bas} ({p.disponibles} dispo. · mère {p.femelle_code})
                </option>
              ))}
            </select>
          </label>
          <label className="ui-field">
            Date de pesée *
            <input
              type="date"
              required
              value={peseeDate}
              onChange={(e) => setPeseeDate(e.target.value)}
            />
          </label>
          <label className="ui-field">
            Poids moyen (g) *
            <input
              type="number"
              min={1}
              max={15000}
              required
              value={poidsMoy}
              onChange={(e) => setPoidsMoy(Number(e.target.value))}
            />
          </label>
          <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
            <button type="button" className="ui-btn" onClick={() => setPeseeCreateOpen(false)}>
              Annuler
            </button>
            <button type="submit" className="ui-btn-primary" disabled={submitting}>
              {submitting ? "Enregistrement…" : "Enregistrer"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={sevrageModalOpen}
        title="Sevrage & pertes du lot"
        onClose={() => setSevrageModalOpen(false)}
      >
        <form onSubmit={handleSaveSevragePortee} className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          <label className="ui-field sm:col-span-2">
            Lot concerné *
            <select
              required
              value={sevragePorteeId}
              onChange={(e) => handleSelectSevragePortee(e.target.value)}
            >
              {portees.map((p) => (
                <option key={p.id} value={p.id}>
                  Lot né le {p.date_mise_bas} (mère {p.femelle_code} ·{" "}
                  {p.sevrage_effectif_date ? `sevré ${p.sevrage_effectif_date}` : "non sevré"})
                </option>
              ))}
            </select>
          </label>
          <label className="ui-field sm:col-span-2">
            Date de sevrage effectif
            <input
              type="date"
              value={editSevrageDate}
              onChange={(e) => setEditSevrageDate(e.target.value)}
            />
          </label>
          <label className="ui-field">
            Pertes en maternité
            <input
              type="number"
              min={0}
              value={editMortsMat}
              onChange={(e) => setEditMortsMat(Number(e.target.value))}
            />
          </label>
          <label className="ui-field">
            Pertes en engraissement
            <input
              type="number"
              min={0}
              value={editMortsEng}
              onChange={(e) => setEditMortsEng(Number(e.target.value))}
            />
          </label>
          <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
            <button type="button" className="ui-btn" onClick={() => setSevrageModalOpen(false)}>
              Annuler
            </button>
            <button type="submit" className="ui-btn-primary" disabled={submitting}>
              {submitting ? "Enregistrement…" : "Valider"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={editingItem !== null}
        title={editingItem ? `Compléter ${editingItem.code}` : ""}
        onClose={() => setEditingItem(null)}
      >
        {editingItem && (
          <form onSubmit={handleSaveLapereau} className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
            <label className="ui-field">
              Code *
              <input
                type="text"
                required
                value={editCode}
                onChange={(e) => setEditCode(e.target.value)}
              />
            </label>
            <label className="ui-field">
              Nom
              <input
                type="text"
                placeholder="Optionnel"
                value={editNom}
                onChange={(e) => setEditNom(e.target.value)}
              />
            </label>
            <label className="ui-field">
              Sexe
              <select
                value={editSexe}
                onChange={(e) => {
                  const next = e.target.value as SexeLapin;
                  setEditSexe(next);
                  if (
                    next === "inconnu" &&
                    (editStatut === "reproducteur" ||
                      editStatut === "gestante" ||
                      editStatut === "allaitante")
                  ) {
                    setEditStatut("engraissement");
                  }
                }}
              >
                <option value="inconnu">À sexer (indéterminé)</option>
                <option value="femelle">Femelle</option>
                <option value="male">Mâle</option>
              </select>
            </label>
            <label className="ui-field">
              Statut
              <select
                value={editStatut}
                onChange={(e) => setEditStatut(e.target.value as StatutLapin)}
              >
                {STATUTS_LAPIN.filter((s) => {
                  if (editSexe === "femelle") return true;
                  if (editSexe === "male") return s !== "gestante" && s !== "allaitante";
                  return s !== "gestante" && s !== "allaitante" && s !== "reproducteur";
                }).map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
            <label className="ui-field">
              Race
              <input
                type="text"
                placeholder="Ex. Hyla, Papillon…"
                value={editRace}
                onChange={(e) => setEditRace(e.target.value)}
              />
            </label>
            <label className="ui-field">
              Couleur
              <input
                type="text"
                placeholder="Ex. Tacheté noir…"
                value={editCouleur}
                onChange={(e) => setEditCouleur(e.target.value)}
              />
            </label>
            <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
              <button type="button" className="ui-btn" onClick={() => setEditingItem(null)}>
                Annuler
              </button>
              <button type="submit" className="ui-btn-primary" disabled={submitting}>
                {submitting ? "Enregistrement…" : "Mettre à jour"}
              </button>
            </div>
          </form>
        )}
      </Modal>

      <Modal
        open={previewItem !== null}
        title={previewItem ? `Suivi de ${previewItem.code}` : ""}
        onClose={() => setPreviewItem(null)}
        wide
      >
        {previewItem && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
              <div className="ui-detail-box">
                <span>Sexe</span>
                <strong>{formatSexe(previewItem.sexe)}</strong>
              </div>
              <div className="ui-detail-box">
                <span>Race / Couleur</span>
                <strong>
                  {[previewItem.race, previewItem.couleur].filter(Boolean).join(" · ") || "—"}
                </strong>
              </div>
              <div className="ui-detail-box">
                <span>Naissance &amp; Âge</span>
                <strong>
                  {previewItem.date_naissance ?? "—"}
                  {computePhase(previewItem).ageLabel
                    ? ` (${computePhase(previewItem).ageLabel})`
                    : ""}
                </strong>
              </div>
              <div className="ui-detail-box">
                <span>Sevrage (J+35)</span>
                <strong>
                  {previewItem.portee
                    ? previewItem.portee.sevrage_effectif_date ??
                      `Prévu ${previewItem.portee.date_sevrage_prevue}`
                    : "—"}
                </strong>
              </div>
              <div className="ui-detail-box">
                <span>Vente dès (≥ 10 sem.)</span>
                <strong>{calcVenteDate(previewItem)}</strong>
              </div>
              <div className="ui-detail-box">
                <span>Phase actuelle</span>
                <strong>{computePhase(previewItem).label}</strong>
              </div>
            </div>

            {canWriteLapins && (
              <div className="rounded-xl border border-beige-fauve/60 bg-beige-cream/35 p-3">
                <div className="mb-2 text-xs font-bold uppercase tracking-wide text-fauve-dark">
                  Évolution du sujet
                </div>
                {previewItem.sexe === "inconnu" && (
                  <p className="mb-2 text-xs text-amber-800">
                    Précisez d&apos;abord le sexe via <strong>Modifier</strong> avant de passer ce
                    lapereau en reproducteur.
                  </p>
                )}
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    className="ui-btn"
                    onClick={() => {
                      const target = previewItem;
                      setPreviewItem(null);
                      openEditLapereau(target);
                    }}
                  >
                    Compléter fiche (sexe, couleur…)
                  </button>
                  {previewItem.statut !== "vide" && previewItem.sexe !== "inconnu" && (
                    <button
                      type="button"
                      className="ui-btn"
                      disabled={submitting}
                      onClick={() => handleQuickStatut(previewItem, "vide")}
                    >
                      Passer en vide (repro dispo.)
                    </button>
                  )}
                  {previewItem.statut !== "reproducteur" && previewItem.sexe !== "inconnu" && (
                    <button
                      type="button"
                      className="ui-btn"
                      disabled={submitting}
                      onClick={() => handleQuickStatut(previewItem, "reproducteur")}
                    >
                      Passer en reproducteur
                    </button>
                  )}
                  {previewItem.statut !== "vendu" && (
                    <button
                      type="button"
                      className="ui-btn"
                      disabled={submitting}
                      onClick={() => handleQuickStatut(previewItem, "vendu")}
                    >
                      Marquer vendu
                    </button>
                  )}
                  {previewItem.statut !== "decede" && (
                    <button
                      type="button"
                      className="ui-btn text-red-700"
                      disabled={submitting}
                      onClick={() => handleQuickStatut(previewItem, "decede")}
                    >
                      Marquer décédé
                    </button>
                  )}
                </div>
              </div>
            )}

            {previewItem.portee && (
              <div className="space-y-3 rounded-xl border border-beige-soft bg-fond/50 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-fauve-dark">
                    {previewItem.portee.sevrage_effectif_date ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    ) : (
                      <Clock className="h-4 w-4 text-amber-600" />
                    )}
                    Suivi du lot né le {previewItem.portee.date_mise_bas} (
                    {previewItem.portee.disponibles} disponible(s))
                  </div>
                  {canWrite && (
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        className="ui-btn"
                        onClick={() => {
                          const pt = previewItem.portee;
                          setPreviewItem(null);
                          openSevrageModal(pt);
                        }}
                      >
                        <CalendarCheck className="h-3.5 w-3.5" />
                        Sevrage / Pertes
                      </button>
                      <button
                        type="button"
                        className="ui-btn"
                        onClick={() => {
                          const id = previewItem.portee!.id;
                          setPreviewItem(null);
                          openCreatePesee(id);
                        }}
                      >
                        <Plus className="h-3.5 w-3.5" />
                        Pesée du lot
                      </button>
                    </div>
                  )}
                </div>

                {previewItem.portee.pesees.length === 0 ? (
                  <p className="text-xs text-encre-soft">Aucune pesée enregistrée sur ce lot.</p>
                ) : (
                  <div className="ui-table-wrap bg-white">
                    <table className="ui-table">
                      <thead>
                        <tr>
                          <th>Date</th>
                          <th>Poids moyen</th>
                          {canWrite && <th />}
                        </tr>
                      </thead>
                      <tbody>
                        {previewItem.portee.pesees.map((w) => (
                          <tr key={w.id}>
                            <td>{w.date}</td>
                            <td>
                              <strong>{w.poids_moyen_g} g</strong>
                            </td>
                            {canWrite && (
                              <td className="text-right">
                                <button
                                  type="button"
                                  onClick={() => handleDeletePesee(w.id)}
                                  className="inline-flex items-center rounded-lg border border-red-200 p-1.5 text-red-700 hover:bg-red-50"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </button>
                              </td>
                            )}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title="Supprimer ce lapereau"
        message={
          deleteTarget
            ? `Confirmer la suppression définitive de ${deleteTarget.code}${deleteTarget.nom ? ` (${deleteTarget.nom})` : ""} ?`
            : ""
        }
        loading={submitting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDeleteLapereau}
      />
    </section>
  );
}
