import { Plus, Search } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { ConfirmDeleteModal, Modal } from "../components/Modal";
import { RowActions } from "../components/RowActions";
import { useAuth } from "../context/AuthContext";
import type { PorteeDetail, Vente } from "../types/phase4";

export function VentesPage() {
  const { canAccess } = useAuth();
  const canWrite = canAccess("ventes", "ecriture");
  const canReadEngraissement = canAccess("engraissement", "lecture");

  const [ventes, setVentes] = useState<Vente[]>([]);
  const [portees, setPortees] = useState<PorteeDetail[]>([]);
  const [search, setSearch] = useState("");
  const [filterDateMin, setFilterDateMin] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [formOpen, setFormOpen] = useState(false);
  const [editingVente, setEditingVente] = useState<Vente | null>(null);
  const [previewVente, setPreviewVente] = useState<Vente | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Vente | null>(null);

  const [porteeId, setPorteeId] = useState("");
  const [dateVente, setDateVente] = useState(new Date().toISOString().slice(0, 10));
  const [quantite, setQuantite] = useState(1);
  const [prix, setPrix] = useState(0);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [vData, pData] = await Promise.all([
        apiFetch<Vente[]>("/api/ventes"),
        canReadEngraissement
          ? apiFetch<PorteeDetail[]>("/api/engraissement/portees")
          : Promise.resolve([]),
      ]);
      setVentes(vData);
      setPortees(pData.filter((p) => p.disponibles > 0));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Chargement impossible");
    } finally {
      setLoading(false);
    }
  }, [canReadEngraissement]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  function openCreateModal() {
    setEditingVente(null);
    setPorteeId("");
    setDateVente(new Date().toISOString().slice(0, 10));
    setQuantite(1);
    setPrix(0);
    setError(null);
    setFormOpen(true);
  }

  function openEditModal(v: Vente) {
    setEditingVente(v);
    setPorteeId(v.portee_id);
    setDateVente(v.date);
    setQuantite(v.quantite);
    setPrix(v.prix);
    setError(null);
    setFormOpen(true);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      if (editingVente) {
        await apiFetch<Vente>(`/api/ventes/${editingVente.id}`, {
          method: "PATCH",
          body: JSON.stringify({ date: dateVente, quantite, prix }),
        });
      } else {
        await apiFetch<Vente>("/api/ventes", {
          method: "POST",
          body: JSON.stringify({
            portee_id: porteeId,
            date: dateVente,
            quantite,
            prix,
          }),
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
      await apiFetch<void>(`/api/ventes/${deleteTarget.id}`, { method: "DELETE" });
      if (previewVente?.id === deleteTarget.id) setPreviewVente(null);
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Suppression impossible");
    } finally {
      setSubmitting(false);
    }
  }

  const filteredVentes = ventes.filter((v) => {
    const q = search.trim().toLowerCase();
    const matchesSearch = !q || v.femelle_code.toLowerCase().includes(q) || v.date.includes(q);
    const matchesDate = !filterDateMin || v.date >= filterDateMin;
    return matchesSearch && matchesDate;
  });

  const totalCA = filteredVentes.reduce((acc, v) => acc + v.prix, 0);
  const totalLapins = filteredVentes.reduce((acc, v) => acc + v.quantite, 0);

  return (
    <section className="space-y-4">
      {error && (
        <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="ui-card border-l-4 border-l-fauve">
          <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
            Chiffre d'affaires filtré
          </div>
          <div className="my-1 text-2xl font-bold text-encre">{totalCA.toFixed(2)}</div>
          <div className="text-xs text-encre-soft">{filteredVentes.length} vente(s)</div>
        </div>
        <div className="ui-card">
          <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
            Lapins vendus
          </div>
          <div className="my-1 text-2xl font-bold text-encre">{totalLapins}</div>
          <div className="text-xs text-encre-soft">Âge minimum : 10 semaines</div>
        </div>
      </div>

      <div className="ui-toolbar">
        <div className="flex flex-1 flex-wrap items-center gap-2.5">
          <div className="relative min-w-[210px] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-encre-soft" />
            <input
              type="search"
              className="!pl-9"
              placeholder="Filtrer par code femelle ou date…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <input
            type="date"
            className="!w-auto"
            value={filterDateMin}
            onChange={(e) => setFilterDateMin(e.target.value)}
            title="À partir du"
          />
        </div>
        {canWrite && (
          <button type="button" className="ui-btn-primary" onClick={openCreateModal}>
            <Plus className="h-4 w-4" />
            Nouvelle vente
          </button>
        )}
      </div>

      <div className="ui-table-wrap">
        {loading ? (
          <p className="py-10 text-center text-sm text-encre-soft">Chargement des ventes…</p>
        ) : filteredVentes.length === 0 ? (
          <p className="py-10 text-center text-sm text-encre-soft">
            Aucune vente ne correspond aux filtres.
          </p>
        ) : (
          <table className="ui-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Portée (Femelle)</th>
                <th>Quantité</th>
                <th>Prix total</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredVentes.map((v) => (
                <tr key={v.id}>
                  <td>{v.date}</td>
                  <td>
                    <strong className="text-encre">{v.femelle_code}</strong>
                  </td>
                  <td>{v.quantite} lapin(s)</td>
                  <td>
                    <strong>{v.prix.toFixed(2)}</strong>
                  </td>
                  <td>
                    <RowActions
                      onPreview={() => setPreviewVente(v)}
                      onEdit={() => openEditModal(v)}
                      onDelete={() => setDeleteTarget(v)}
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
        title={editingVente ? "Modifier la vente" : "Nouvelle vente (≥ 10 semaines)"}
        onClose={() => setFormOpen(false)}
      >
        <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          {!editingVente && (
            <label className="ui-field sm:col-span-2">
              Portée *
              <select required value={porteeId} onChange={(e) => setPorteeId(e.target.value)}>
                <option value="">Choisir une portée…</option>
                {portees.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.femelle_code} (dispo : {p.disponibles}, dès {p.date_vente_prevue})
                  </option>
                ))}
              </select>
            </label>
          )}
          <label className="ui-field">
            Date de vente *
            <input
              type="date"
              required
              value={dateVente}
              onChange={(e) => setDateVente(e.target.value)}
            />
          </label>
          <label className="ui-field">
            Quantité *
            <input
              type="number"
              min={1}
              required
              value={quantite}
              onChange={(e) => setQuantite(Number(e.target.value))}
            />
          </label>
          <label className="ui-field sm:col-span-2">
            Prix total *
            <input
              type="number"
              min={0}
              step="0.01"
              required
              value={prix}
              onChange={(e) => setPrix(Number(e.target.value))}
            />
          </label>
          <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
            <button type="button" className="ui-btn" onClick={() => setFormOpen(false)}>
              Annuler
            </button>
            <button type="submit" className="ui-btn-primary" disabled={submitting}>
              {submitting ? "Enregistrement…" : editingVente ? "Mettre à jour" : "Vendre"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={previewVente !== null}
        title="Détail de la vente"
        onClose={() => setPreviewVente(null)}
      >
        {previewVente && (
          <div className="grid grid-cols-2 gap-2.5">
            <div className="ui-detail-box">
              <span>Date</span>
              <strong>{previewVente.date}</strong>
            </div>
            <div className="ui-detail-box">
              <span>Portée (Femelle)</span>
              <strong>{previewVente.femelle_code}</strong>
            </div>
            <div className="ui-detail-box">
              <span>Quantité</span>
              <strong>{previewVente.quantite} lapin(s)</strong>
            </div>
            <div className="ui-detail-box">
              <span>Montant</span>
              <strong>{previewVente.prix.toFixed(2)}</strong>
            </div>
          </div>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title="Supprimer cette vente"
        message={
          deleteTarget
            ? `Supprimer la vente du ${deleteTarget.date} (${deleteTarget.quantite} lapin(s) — ${deleteTarget.prix.toFixed(2)}) ?`
            : ""
        }
        loading={submitting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </section>
  );
}
