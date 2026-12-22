import { Plus, Search, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { LapinPhoto } from "../components/LapinPhoto";
import { ConfirmDeleteModal, Modal } from "../components/Modal";
import { RowActions } from "../components/RowActions";
import { useAuth } from "../context/AuthContext";
import {
  STATUTS_LAPIN,
  type Lapin,
  type LapinAncetreNode,
  type LapinGenealogie,
  type LapinPayload,
  type SexeLapin,
  type StatutLapin,
} from "../types/lapin";

function formatSexe(sexe: SexeLapin): string {
  if (sexe === "inconnu") return "À sexer";
  return sexe === "femelle" ? "Femelle" : "Mâle";
}

function AncestorTree({ node, label }: { node: LapinAncetreNode; label: string }) {
  return (
    <div className="ml-4 border-l-2 border-beige-fauve pl-3">
      <p className="my-1 text-sm text-encre">
        <strong className="text-fauve-dark">{label} :</strong> {node.lapin.code}
        {node.lapin.nom ? ` (${node.lapin.nom})` : ""} — {node.lapin.sexe}
        {node.lapin.race ? `, ${node.lapin.race}` : ""}
      </p>
      {node.mere && <AncestorTree node={node.mere} label="Mère" />}
      {node.pere && <AncestorTree node={node.pere} label="Père" />}
    </div>
  );
}

function statutBadgeClass(statut: StatutLapin): string {
  if (statut === "gestante" || statut === "allaitante") {
    return "ui-badge border-beige-fauve/70 bg-beige-cream text-fauve-dark";
  }
  if (statut === "reproducteur" || statut === "vide") {
    return "ui-badge border-emerald-200 bg-emerald-50 text-emerald-700";
  }
  if (statut === "vendu" || statut === "decede") {
    return "ui-badge border-stone-200 bg-stone-100 text-stone-600";
  }
  return "ui-badge border-amber-200 bg-amber-50 text-amber-800";
}

function computePhaseInfo(lapin: Lapin): {
  label: string;
  ageLabel: string | null;
  badgeClass: string;
} {
  let days: number | null = null;
  if (lapin.date_naissance) {
    const birth = new Date(`${lapin.date_naissance}T00:00:00`);
    const now = new Date();
    const diff = Math.floor((now.getTime() - birth.getTime()) / (1000 * 60 * 60 * 24));
    if (!Number.isNaN(diff) && diff >= 0) {
      days = diff;
    }
  }
  const ageLabel =
    days === null
      ? null
      : days < 70
        ? `${days} j (${Math.floor(days / 7)} sem.)`
        : `${days} j (~${Math.floor(days / 30)} mois)`;

  if (lapin.statut === "vendu") {
    return {
      label: "Vendu",
      ageLabel,
      badgeClass: "ui-badge border-stone-200 bg-stone-100 text-stone-600",
    };
  }
  if (lapin.statut === "decede") {
    return {
      label: "Décédé",
      ageLabel,
      badgeClass: "ui-badge border-stone-200 bg-stone-100 text-stone-600",
    };
  }
  if (lapin.statut === "engraissement") {
    if (days !== null && days < 35) {
      return {
        label: "Maternité (sevrage J+35)",
        ageLabel,
        badgeClass: "ui-badge border-amber-200 bg-amber-50 text-amber-800",
      };
    }
    if (days !== null && days >= 150) {
      return {
        label: "Âge repro (≥ 5 mois)",
        ageLabel,
        badgeClass: "ui-badge border-beige-fauve/70 bg-beige-cream text-fauve-dark",
      };
    }
    if (days !== null && days >= 70) {
      return {
        label: "Prêt vente (≥ 10 sem.)",
        ageLabel,
        badgeClass: "ui-badge border-emerald-200 bg-emerald-50 text-emerald-700",
      };
    }
    return {
      label: "Engraissement",
      ageLabel,
      badgeClass: "ui-badge border-amber-200 bg-amber-50 text-amber-800",
    };
  }
  if (lapin.statut === "reproducteur" || lapin.statut === "gestante" || lapin.statut === "allaitante") {
    return {
      label: "Reproduction",
      ageLabel,
      badgeClass: "ui-badge border-emerald-200 bg-emerald-50 text-emerald-700",
    };
  }
  return {
    label: days !== null && days >= 150 ? "Prêt repro" : "Disponible",
    ageLabel,
    badgeClass: "ui-badge border-emerald-200 bg-emerald-50 text-emerald-700",
  };
}

export function LapinsPage() {
  const { canAccess } = useAuth();
  const canWrite = canAccess("lapins", "ecriture");

  const [lapins, setLapins] = useState<Lapin[]>([]);
  const [search, setSearch] = useState("");
  const [filterSexe, setFilterSexe] = useState<"" | SexeLapin>("");
  const [filterStatut, setFilterStatut] = useState<"" | StatutLapin>("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  // Modales
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [previewLapin, setPreviewLapin] = useState<Lapin | null>(null);
  const [genealogie, setGenealogie] = useState<LapinGenealogie | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Lapin | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Champs formulaire
  const [code, setCode] = useState("");
  const [nom, setNom] = useState("");
  const [sexe, setSexe] = useState<SexeLapin>("femelle");
  const [race, setRace] = useState("");
  const [couleur, setCouleur] = useState("");
  const [dateNaissance, setDateNaissance] = useState("");
  const [mereId, setMereId] = useState("");
  const [pereId, setPereId] = useState("");
  const [statut, setStatut] = useState<StatutLapin>("vide");

  const loadLapins = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("q", search.trim());
      if (filterSexe) params.set("sexe", filterSexe);
      if (filterStatut) params.set("statut", filterStatut);
      const qs = params.toString();
      const data = await apiFetch<Lapin[]>(`/api/lapins${qs ? `?${qs}` : ""}`);
      setLapins(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Chargement impossible");
    } finally {
      setLoading(false);
    }
  }, [search, filterSexe, filterStatut]);

  useEffect(() => {
    loadLapins();
  }, [loadLapins]);

  function openCreateModal() {
    setEditingId(null);
    setCode("");
    setNom("");
    setSexe("femelle");
    setRace("");
    setCouleur("");
    setDateNaissance("");
    setMereId("");
    setPereId("");
    setStatut("vide");
    setError(null);
    setFormOpen(true);
  }

  function openEditModal(lapin: Lapin) {
    setEditingId(lapin.id);
    setCode(lapin.code);
    setNom(lapin.nom ?? "");
    setSexe(lapin.sexe);
    setRace(lapin.race ?? "");
    setCouleur(lapin.couleur ?? "");
    setDateNaissance(lapin.date_naissance ?? "");
    setMereId(lapin.mere_id ?? "");
    setPereId(lapin.pere_id ?? "");
    setStatut(lapin.statut);
    setError(null);
    setFormOpen(true);
  }

  async function openPreviewModal(lapin: Lapin) {
    setPreviewLapin(lapin);
    setGenealogie(null);
    try {
      const gen = await apiFetch<LapinGenealogie>(`/api/lapins/${lapin.id}/genealogie`);
      setGenealogie(gen);
    } catch {
      setGenealogie(null);
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    const payload: LapinPayload = {
      code,
      nom: nom || null,
      sexe,
      race: race || null,
      couleur: couleur || null,
      date_naissance: dateNaissance || null,
      mere_id: mereId || null,
      pere_id: pereId || null,
      statut,
    };
    try {
      await (editingId
        ? apiFetch<Lapin>(`/api/lapins/${editingId}`, {
            method: "PATCH",
            body: JSON.stringify(payload),
          })
        : apiFetch<Lapin>("/api/lapins", {
            method: "POST",
            body: JSON.stringify(payload),
          }));
      setFormOpen(false);
      await loadLapins();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Enregistrement impossible");
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePhotoUpload(e: ChangeEvent<HTMLInputElement>) {
    if (!previewLapin || !e.target.files?.[0]) return;
    setError(null);
    const formData = new FormData();
    formData.append("file", e.target.files[0]);
    try {
      const updated = await apiFetch<Lapin>(`/api/lapins/${previewLapin.id}/photo`, {
        method: "POST",
        body: formData,
      });
      await loadLapins();
      await openPreviewModal(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload impossible");
    } finally {
      e.target.value = "";
    }
  }

  async function handleDeletePhoto() {
    if (!previewLapin) return;
    setError(null);
    try {
      const updated = await apiFetch<Lapin>(`/api/lapins/${previewLapin.id}/photo`, {
        method: "DELETE",
      });
      await loadLapins();
      await openPreviewModal(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Suppression photo impossible");
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<void>(`/api/lapins/${deleteTarget.id}`, { method: "DELETE" });
      if (previewLapin?.id === deleteTarget.id) setPreviewLapin(null);
      setDeleteTarget(null);
      await loadLapins();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Suppression impossible");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleQuickStatut(lapin: Lapin, newStatut: StatutLapin) {
    setSubmitting(true);
    setError(null);
    try {
      const updated = await apiFetch<Lapin>(`/api/lapins/${lapin.id}`, {
        method: "PATCH",
        body: JSON.stringify({ statut: newStatut }),
      });
      setPreviewLapin(updated);
      await loadLapins();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Changement de statut impossible");
    } finally {
      setSubmitting(false);
    }
  }

  const femelles = lapins.filter((l) => l.sexe === "femelle" && l.id !== editingId);
  const males = lapins.filter((l) => l.sexe === "male" && l.id !== editingId);
  const lapinsById = new Map(lapins.map((l) => [l.id, l]));

  return (
    <section>
      {error && (
        <div className="mb-4 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      <div className="ui-toolbar">
        <div className="flex flex-1 flex-wrap items-center gap-2.5">
          <div className="relative min-w-[210px] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-encre-soft" />
            <input
              type="search"
              className="!pl-9"
              placeholder="Rechercher (code, nom, race, couleur)…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="!w-auto min-w-[140px]"
            value={filterSexe}
            onChange={(e) => setFilterSexe(e.target.value as "" | SexeLapin)}
          >
            <option value="">Tous les sexes</option>
            <option value="femelle">Femelles</option>
            <option value="male">Mâles</option>
            <option value="inconnu">À sexer</option>
          </select>
          <select
            className="!w-auto min-w-[150px]"
            value={filterStatut}
            onChange={(e) => setFilterStatut(e.target.value as "" | StatutLapin)}
          >
            <option value="">Tous les statuts</option>
            {STATUTS_LAPIN.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        {canWrite && (
          <button type="button" className="ui-btn-primary" onClick={openCreateModal}>
            <Plus className="h-4 w-4" />
            Nouveau lapin
          </button>
        )}
      </div>

      {loading ? (
        <div className="ui-card py-10 text-center text-sm text-encre-soft">
          Chargement du cheptel…
        </div>
      ) : lapins.length === 0 ? (
        <div className="ui-card py-10 text-center text-sm text-encre-soft">
          Aucun lapin ne correspond aux filtres.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {lapins.map((l) => {
            const phase = computePhaseInfo(l);
            const mere = l.mere_id ? lapinsById.get(l.mere_id) : undefined;
            const pere = l.pere_id ? lapinsById.get(l.pere_id) : undefined;
            return (
              <article
                key={l.id}
                className="ui-card flex flex-col justify-between gap-3 transition hover:border-fauve/45"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <LapinPhoto
                      lapinId={l.id}
                      hasPhoto={l.has_photo}
                      version={l.photo_path}
                      size={56}
                    />
                    <div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <strong className="text-base text-encre">{l.code}</strong>
                        <span className="ui-badge border-beige-fauve/60 bg-beige-cream/60 text-fauve-dark">
                          {formatSexe(l.sexe)}
                        </span>
                      </div>
                      {l.nom && <div className="text-xs font-medium text-encre-soft">{l.nom}</div>}
                      <div className="mt-0.5 text-xs text-encre-soft">
                        {[l.race, l.couleur].filter(Boolean).join(" · ") || "Race / couleur à compléter"}
                      </div>
                    </div>
                  </div>
                  <span className={statutBadgeClass(l.statut)}>{l.statut}</span>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-fond px-2.5 py-1.5">
                    <div className="text-[11px] uppercase tracking-wide text-encre-soft">Naissance</div>
                    <div className="font-semibold text-encre">{l.date_naissance ?? "—"}</div>
                    {phase.ageLabel && <div className="text-encre-soft">{phase.ageLabel}</div>}
                  </div>
                  <div className="rounded-lg bg-fond px-2.5 py-1.5">
                    <div className="text-[11px] uppercase tracking-wide text-encre-soft">Phase</div>
                    <div className="mt-0.5">
                      <span className={phase.badgeClass}>{phase.label}</span>
                    </div>
                  </div>
                </div>

                {(mere || pere || l.portee_id) && (
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-encre-soft">
                    {mere && (
                      <span>
                        Mère : <strong className="text-encre">{mere.code}</strong>
                      </span>
                    )}
                    {pere && (
                      <span>
                        Père : <strong className="text-encre">{pere.code}</strong>
                      </span>
                    )}
                    {l.portee_id && (
                      <span className="rounded bg-beige-cream px-1.5 py-0.5 text-[11px] text-fauve-dark">
                        Issu de portée
                      </span>
                    )}
                  </div>
                )}

                <div className="flex items-center justify-end border-t border-beige-soft/70 pt-2.5">
                  <RowActions
                    onPreview={() => openPreviewModal(l)}
                    onEdit={() => openEditModal(l)}
                    onDelete={() => setDeleteTarget(l)}
                    canEdit={canWrite}
                    canDelete={canWrite}
                  />
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Popup Création / Modification */}
      <Modal
        open={formOpen}
        title={editingId ? "Modifier un lapin" : "Ajouter un lapin"}
        onClose={() => setFormOpen(false)}
      >
        <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          <label className="ui-field">
            Code *
            <input
              type="text"
              required
              placeholder="ex. A1"
              value={code}
              onChange={(e) => setCode(e.target.value)}
            />
          </label>
          <label className="ui-field">
            Nom
            <input
              type="text"
              placeholder="Optionnel"
              value={nom}
              onChange={(e) => setNom(e.target.value)}
            />
          </label>
          <label className="ui-field">
            Sexe
            <select
              value={sexe}
              onChange={(e) => {
                const next = e.target.value as SexeLapin;
                setSexe(next);
                if (next === "male" && (statut === "gestante" || statut === "allaitante")) {
                  setStatut("reproducteur");
                } else if (
                  next === "inconnu" &&
                  (statut === "gestante" || statut === "allaitante" || statut === "reproducteur")
                ) {
                  setStatut("engraissement");
                }
              }}
            >
              <option value="femelle">Femelle</option>
              <option value="male">Mâle</option>
              <option value="inconnu">À sexer (indéterminé)</option>
            </select>
          </label>
          <label className="ui-field">
            Statut
            <select value={statut} onChange={(e) => setStatut(e.target.value as StatutLapin)}>
              {STATUTS_LAPIN.filter((s) => {
                if (sexe === "femelle") return true;
                if (sexe === "male") return s !== "gestante" && s !== "allaitante";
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
            <input type="text" value={race} onChange={(e) => setRace(e.target.value)} />
          </label>
          <label className="ui-field">
            Couleur
            <input type="text" value={couleur} onChange={(e) => setCouleur(e.target.value)} />
          </label>
          <label className="ui-field sm:col-span-2">
            Date de naissance
            <input
              type="date"
              value={dateNaissance}
              onChange={(e) => setDateNaissance(e.target.value)}
            />
          </label>
          <label className="ui-field">
            Mère
            <select value={mereId} onChange={(e) => setMereId(e.target.value)}>
              <option value="">Inconnue</option>
              {femelles.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.code} {f.nom ? `(${f.nom})` : ""}
                </option>
              ))}
            </select>
          </label>
          <label className="ui-field">
            Père
            <select value={pereId} onChange={(e) => setPereId(e.target.value)}>
              <option value="">Inconnu</option>
              {males.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.code} {m.nom ? `(${m.nom})` : ""}
                </option>
              ))}
            </select>
          </label>
          <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
            <button type="button" className="ui-btn" onClick={() => setFormOpen(false)}>
              Annuler
            </button>
            <button type="submit" className="ui-btn-primary" disabled={submitting}>
              {submitting ? "Enregistrement…" : editingId ? "Mettre à jour" : "Créer"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Popup Aperçu + Photo + Généalogie */}
      <Modal
        open={previewLapin !== null}
        title={
          previewLapin
            ? `Fiche ${previewLapin.code}${previewLapin.nom ? ` — ${previewLapin.nom}` : ""}`
            : ""
        }
        onClose={() => setPreviewLapin(null)}
        wide
      >
        {previewLapin && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center gap-5">
              <LapinPhoto
                lapinId={previewLapin.id}
                hasPhoto={previewLapin.has_photo}
                version={previewLapin.photo_path}
                size={130}
              />
              <div className="flex-1 space-y-3">
                <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
                  <div className="ui-detail-box">
                    <span>Sexe</span>
                    <strong>{formatSexe(previewLapin.sexe)}</strong>
                  </div>
                  <div className="ui-detail-box">
                    <span>Statut</span>
                    <strong className="capitalize">{previewLapin.statut}</strong>
                  </div>
                  <div className="ui-detail-box">
                    <span>Race</span>
                    <strong>{previewLapin.race ?? "—"}</strong>
                  </div>
                  <div className="ui-detail-box">
                    <span>Couleur</span>
                    <strong>{previewLapin.couleur ?? "—"}</strong>
                  </div>
                  <div className="ui-detail-box">
                    <span>Naissance</span>
                    <strong>{previewLapin.date_naissance ?? "—"}</strong>
                  </div>
                  <div className="ui-detail-box">
                    <span>Phase / Âge</span>
                    <strong>
                      {computePhaseInfo(previewLapin).label}
                      {computePhaseInfo(previewLapin).ageLabel
                        ? ` (${computePhaseInfo(previewLapin).ageLabel})`
                        : ""}
                    </strong>
                  </div>
                </div>
                {canWrite &&
                  (previewLapin.statut === "engraissement" || previewLapin.portee_id !== null) && (
                    <div className="rounded-xl border border-beige-fauve/60 bg-beige-cream/35 p-3">
                      <div className="mb-2 text-xs font-bold uppercase tracking-wide text-fauve-dark">
                        Évolution de phase
                      </div>
                      {previewLapin.sexe === "inconnu" && (
                        <p className="mb-2 text-xs text-amber-800">
                          Précisez d&apos;abord le sexe via <strong>Modifier</strong> pour pouvoir
                          passer ce sujet en reproducteur.
                        </p>
                      )}
                      <div className="flex flex-wrap gap-2">
                        {previewLapin.statut !== "vide" && previewLapin.sexe !== "inconnu" && (
                          <button
                            type="button"
                            className="ui-btn"
                            disabled={submitting}
                            onClick={() => handleQuickStatut(previewLapin, "vide")}
                          >
                            Passer en vide (repro dispo.)
                          </button>
                        )}
                        {previewLapin.statut !== "reproducteur" && previewLapin.sexe !== "inconnu" && (
                          <button
                            type="button"
                            className="ui-btn"
                            disabled={submitting}
                            onClick={() => handleQuickStatut(previewLapin, "reproducteur")}
                          >
                            Passer en reproducteur
                          </button>
                        )}
                        {previewLapin.statut !== "vendu" && (
                          <button
                            type="button"
                            className="ui-btn"
                            disabled={submitting}
                            onClick={() => handleQuickStatut(previewLapin, "vendu")}
                          >
                            Marquer vendu
                          </button>
                        )}
                      </div>
                    </div>
                  )}
                {canWrite && (
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      onChange={handlePhotoUpload}
                      className="max-w-xs text-xs file:mr-2 file:rounded-lg file:border-0 file:bg-fauve file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-fauve-light"
                    />
                    {previewLapin.has_photo && (
                      <button type="button" className="ui-btn text-red-700" onClick={handleDeletePhoto}>
                        <Trash2 className="h-3.5 w-3.5" />
                        Retirer la photo
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>

            {genealogie && (
              <div className="rounded-2xl border border-beige-soft bg-fond p-4">
                <h4 className="mb-2 text-sm font-bold text-fauve-dark">Arbre généalogique</h4>
                <AncestorTree node={genealogie.arbre} label="Sujet" />
                <h4 className="mb-1.5 mt-4 text-sm font-bold text-fauve-dark">
                  Descendants directs
                </h4>
                {genealogie.descendants.length === 0 ? (
                  <p className="text-sm text-encre-soft">Aucun descendant enregistré.</p>
                ) : (
                  <ul className="list-disc space-y-1 pl-5 text-sm text-encre">
                    {genealogie.descendants.map((d) => (
                      <li key={d.id}>
                        <strong>{d.code}</strong> {d.nom ? `(${d.nom})` : ""} — {d.sexe}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title="Supprimer ce lapin"
        message={
          deleteTarget
            ? `Confirmer la suppression définitive de ${deleteTarget.code}${deleteTarget.nom ? ` (${deleteTarget.nom})` : ""} ?`
            : ""
        }
        loading={submitting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </section>
  );
}
