import { Plus, Search } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { ConfirmDeleteModal, Modal } from "../components/Modal";
import { RowActions } from "../components/RowActions";
import { useAuth } from "../context/AuthContext";
import {
  TYPES_DEPENSE,
  type Depense,
  type DepensesResume,
  type TypeDepense,
} from "../types/phase5";

export function DepensesPage() {
  const { canAccess } = useAuth();
  const canWrite = canAccess("depenses", "ecriture");

  const [depenses, setDepenses] = useState<Depense[]>([]);
  const [resume, setResume] = useState<DepensesResume | null>(null);
  const [search, setSearch] = useState("");
  const [filterType, setFilterType] = useState<"" | TypeDepense>("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [formOpen, setFormOpen] = useState(false);
  const [editingDepense, setEditingDepense] = useState<Depense | null>(null);
  const [previewDepense, setPreviewDepense] = useState<Depense | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Depense | null>(null);

  const [libelle, setLibelle] = useState("");
  const [type, setType] = useState<TypeDepense>("alimentation");
  const [montant, setMontant] = useState(0);
  const [dateDepense, setDateDepense] = useState(new Date().toISOString().slice(0, 10));

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const qs = filterType ? `?type=${filterType}` : "";
      const [listData, resumeData] = await Promise.all([
        apiFetch<Depense[]>(`/api/depenses${qs}`),
        apiFetch<DepensesResume>("/api/depenses/resume"),
      ]);
      setDepenses(listData);
      setResume(resumeData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Chargement impossible");
    } finally {
      setLoading(false);
    }
  }, [filterType]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  function openCreateModal() {
    setEditingDepense(null);
    setLibelle("");
    setType("alimentation");
    setMontant(0);
    setDateDepense(new Date().toISOString().slice(0, 10));
    setError(null);
    setFormOpen(true);
  }

  function openEditModal(d: Depense) {
    setEditingDepense(d);
    setLibelle(d.libelle);
    setType(d.type);
    setMontant(d.montant);
    setDateDepense(d.date);
    setError(null);
    setFormOpen(true);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        libelle,
        type,
        montant,
        date: dateDepense,
      };
      if (editingDepense) {
        await apiFetch<Depense>(`/api/depenses/${editingDepense.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch<Depense>("/api/depenses", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }
      setFormOpen(false);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Enregistrement impossible");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<void>(`/api/depenses/${deleteTarget.id}`, { method: "DELETE" });
      if (previewDepense?.id === deleteTarget.id) setPreviewDepense(null);
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Suppression impossible");
    } finally {
      setSubmitting(false);
    }
  }

  const filteredDepenses = depenses.filter((d) => {
    const q = search.trim().toLowerCase();
    return !q || d.libelle.toLowerCase().includes(q) || d.date.includes(q);
  });

  return (
    <section className="space-y-4">
      {error && (
        <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      {resume && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div className="ui-card border-l-4 border-l-fauve">
            <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
              Total des dépenses
            </div>
            <div className="my-1 text-2xl font-bold text-encre">
              {resume.total_depenses.toFixed(2)}
            </div>
            <div className="text-xs text-encre-soft">
              {resume.intervalle_moyen_global_jours !== null
                ? `Intervalle moyen : ${resume.intervalle_moyen_global_jours} j`
                : `${resume.nombre_depenses} dépense(s)`}
            </div>
          </div>
          {resume.par_type.map((row) => (
            <div className="ui-card" key={row.type}>
              <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
                {row.type}
              </div>
              <div className="my-1 text-xl font-bold text-encre">{row.total.toFixed(2)}</div>
              <div className="text-xs text-encre-soft">
                {row.nombre} achat(s)
                {row.intervalle_moyen_jours !== null
                  ? ` · tous les ${row.intervalle_moyen_jours} j`
                  : ""}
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
              placeholder="Rechercher par libellé ou date…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="!w-auto min-w-[160px]"
            value={filterType}
            onChange={(e) => setFilterType(e.target.value as "" | TypeDepense)}
          >
            <option value="">Tous les types</option>
            {TYPES_DEPENSE.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
        {canWrite && (
          <button type="button" className="ui-btn-primary" onClick={openCreateModal}>
            <Plus className="h-4 w-4" />
            Nouvelle dépense
          </button>
        )}
      </div>

      <div className="ui-table-wrap">
        {loading ? (
          <p className="py-10 text-center text-sm text-encre-soft">Chargement des dépenses…</p>
        ) : filteredDepenses.length === 0 ? (
          <p className="py-10 text-center text-sm text-encre-soft">
            Aucune dépense ne correspond aux filtres.
          </p>
        ) : (
          <table className="ui-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Type</th>
                <th>Libellé</th>
                <th>Montant</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredDepenses.map((d) => (
                <tr key={d.id}>
                  <td>{d.date}</td>
                  <td>
                    <span className="ui-badge border-beige-fauve/70 bg-beige-cream capitalize text-fauve-dark">
                      {d.type}
                    </span>
                  </td>
                  <td className="font-medium text-encre">{d.libelle}</td>
                  <td>
                    <strong>{d.montant.toFixed(2)}</strong>
                  </td>
                  <td>
                    <RowActions
                      onPreview={() => setPreviewDepense(d)}
                      onEdit={() => openEditModal(d)}
                      onDelete={() => setDeleteTarget(d)}
                      canEdit={canWrite}
                      canDelete={canWrite}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <Modal
        open={formOpen}
        title={editingDepense ? "Modifier la dépense" : "Nouvelle dépense"}
        onClose={() => setFormOpen(false)}
      >
        <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          <label className="ui-field sm:col-span-2">
            Libellé *
            <input
              type="text"
              required
              placeholder="ex. Granulés 25 kg"
              value={libelle}
              onChange={(e) => setLibelle(e.target.value)}
            />
          </label>
          <label className="ui-field">
            Type
            <select value={type} onChange={(e) => setType(e.target.value as TypeDepense)}>
              {TYPES_DEPENSE.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>
          <label className="ui-field">
            Montant *
            <input
              type="number"
              min={0.01}
              step="0.01"
              required
              value={montant}
              onChange={(e) => setMontant(Number(e.target.value))}
            />
          </label>
          <label className="ui-field sm:col-span-2">
            Date *
            <input
              type="date"
              required
              value={dateDepense}
              onChange={(e) => setDateDepense(e.target.value)}
            />
          </label>
          <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
            <button type="button" className="ui-btn" onClick={() => setFormOpen(false)}>
              Annuler
            </button>
            <button type="submit" className="ui-btn-primary" disabled={submitting}>
              {submitting ? "Enregistrement…" : editingDepense ? "Mettre à jour" : "Ajouter"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={previewDepense !== null}
        title="Détail de la dépense"
        onClose={() => setPreviewDepense(null)}
      >
        {previewDepense && (
          <div className="grid grid-cols-2 gap-2.5">
            <div className="ui-detail-box">
              <span>Date</span>
              <strong>{previewDepense.date}</strong>
            </div>
            <div className="ui-detail-box">
              <span>Type</span>
              <strong className="capitalize">{previewDepense.type}</strong>
            </div>
            <div className="ui-detail-box">
              <span>Libellé</span>
              <strong>{previewDepense.libelle}</strong>
            </div>
            <div className="ui-detail-box">
              <span>Montant</span>
              <strong>{previewDepense.montant.toFixed(2)}</strong>
            </div>
          </div>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title="Supprimer cette dépense"
        message={
          deleteTarget
            ? `Supprimer la dépense "${deleteTarget.libelle}" (${deleteTarget.montant.toFixed(2)}) ?`
            : ""
        }
        loading={submitting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </section>
  );
}
