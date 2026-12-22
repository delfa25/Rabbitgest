import { Plus, Search } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { ConfirmDeleteModal, Modal } from "../components/Modal";
import { RowActions } from "../components/RowActions";
import {
  EMPLOYEE_MODULES,
  type EmployeeCreatePayload,
  type NiveauAcces,
  type PermissionsMap,
  type RoleUtilisateur,
  type UserWithPermissions,
} from "../types/auth";

const DEFAULT_PERMS: Partial<PermissionsMap> = {
  lapins: "lecture",
  reproduction: "aucun",
  engraissement: "aucun",
  ventes: "aucun",
  depenses: "aucun",
  parametres: "aucun",
};

export function EmployeesPage() {
  const [employees, setEmployees] = useState<UserWithPermissions[]>([]);
  const [search, setSearch] = useState("");
  const [filterRole, setFilterRole] = useState<"" | RoleUtilisateur>("");
  const [filterActif, setFilterActif] = useState<"" | "true" | "false">("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [formOpen, setFormOpen] = useState(false);
  const [editingEmp, setEditingEmp] = useState<UserWithPermissions | null>(null);
  const [previewEmp, setPreviewEmp] = useState<UserWithPermissions | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<UserWithPermissions | null>(null);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"eleveur" | "lecteur">("eleveur");
  const [actif, setActif] = useState(true);
  const [perms, setPerms] = useState<Partial<PermissionsMap>>(DEFAULT_PERMS);

  const loadEmployees = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiFetch<UserWithPermissions[]>("/api/users");
      setEmployees(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Chargement impossible");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadEmployees();
  }, [loadEmployees]);

  function openCreateModal() {
    setEditingEmp(null);
    setEmail("");
    setPassword("");
    setRole("eleveur");
    setActif(true);
    setPerms(DEFAULT_PERMS);
    setError(null);
    setFormOpen(true);
  }

  function openEditModal(emp: UserWithPermissions) {
    setEditingEmp(emp);
    setEmail(emp.email);
    setPassword("");
    setRole(emp.role === "lecteur" ? "lecteur" : "eleveur");
    setActif(emp.actif);
    const currentPerms: Partial<PermissionsMap> = {};
    for (const m of EMPLOYEE_MODULES) {
      currentPerms[m] = emp.permissions[m];
    }
    setPerms(currentPerms);
    setError(null);
    setFormOpen(true);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      if (editingEmp) {
        await apiFetch<UserWithPermissions>(`/api/users/${editingEmp.id}`, {
          method: "PATCH",
          body: JSON.stringify({ role, actif, permissions: perms }),
        });
      } else {
        const payload: EmployeeCreatePayload = {
          email,
          password,
          role,
          permissions: perms,
        };
        await apiFetch<UserWithPermissions>("/api/users", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }
      setFormOpen(false);
      await loadEmployees();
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
      await apiFetch<void>(`/api/users/${deleteTarget.id}`, { method: "DELETE" });
      if (previewEmp?.id === deleteTarget.id) setPreviewEmp(null);
      setDeleteTarget(null);
      await loadEmployees();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Suppression impossible");
    } finally {
      setSubmitting(false);
    }
  }

  const filteredEmployees = employees.filter((emp) => {
    const q = search.trim().toLowerCase();
    const matchesSearch = !q || emp.email.toLowerCase().includes(q);
    const matchesRole = !filterRole || emp.role === filterRole;
    const matchesActif = !filterActif || (filterActif === "true" ? emp.actif : !emp.actif);
    return matchesSearch && matchesRole && matchesActif;
  });

  return (
    <section className="space-y-4">
      {error && (
        <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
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
              placeholder="Rechercher un membre par e-mail…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="!w-auto min-w-[140px]"
            value={filterRole}
            onChange={(e) => setFilterRole(e.target.value as "" | RoleUtilisateur)}
          >
            <option value="">Tous les rôles</option>
            <option value="admin">Admin</option>
            <option value="eleveur">Éleveur</option>
            <option value="lecteur">Lecteur</option>
          </select>
          <select
            className="!w-auto min-w-[140px]"
            value={filterActif}
            onChange={(e) => setFilterActif(e.target.value as "" | "true" | "false")}
          >
            <option value="">Tous les statuts</option>
            <option value="true">Actifs</option>
            <option value="false">Désactivés</option>
          </select>
        </div>
        <button type="button" className="ui-btn-primary" onClick={openCreateModal}>
          <Plus className="h-4 w-4" />
          Nouvel employé
        </button>
      </div>

      <div className="ui-table-wrap">
        {loading ? (
          <p className="py-10 text-center text-sm text-encre-soft">Chargement des membres…</p>
        ) : filteredEmployees.length === 0 ? (
          <p className="py-10 text-center text-sm text-encre-soft">
            Aucun membre ne correspond aux filtres.
          </p>
        ) : (
          <table className="ui-table">
            <thead>
              <tr>
                <th>E-mail</th>
                <th>Rôle</th>
                <th>Statut</th>
                <th>Modules autorisés</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredEmployees.map((emp) => {
                const activeMods = EMPLOYEE_MODULES.filter((m) => emp.permissions[m] !== "aucun");
                return (
                  <tr key={emp.id}>
                    <td>
                      <strong className="text-encre">{emp.email}</strong>
                    </td>
                    <td>
                      <span className="ui-badge border-beige-fauve/70 bg-beige-cream uppercase text-fauve-dark">
                        {emp.role}
                      </span>
                    </td>
                    <td>
                      <span
                        className={`ui-badge ${
                          emp.actif
                            ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                            : "border-red-200 bg-red-50 text-red-700"
                        }`}
                      >
                        {emp.actif ? "Actif" : "Désactivé"}
                      </span>
                    </td>
                    <td className="text-xs text-encre-soft">
                      {emp.role === "admin"
                        ? "Accès complet"
                        : activeMods.length === 0
                          ? "Aucun"
                          : activeMods.map((m) => `${m} (${emp.permissions[m]})`).join(", ")}
                    </td>
                    <td>
                      <RowActions
                        onPreview={() => setPreviewEmp(emp)}
                        onEdit={() => openEditModal(emp)}
                        onDelete={() => setDeleteTarget(emp)}
                        canEdit={emp.role !== "admin"}
                        canDelete={emp.role !== "admin"}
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
        open={formOpen}
        title={editingEmp ? `Modifier ${editingEmp.email}` : "Ajouter un employé"}
        onClose={() => setFormOpen(false)}
        wide
      >
        <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          {!editingEmp && (
            <>
              <label className="ui-field">
                E-mail *
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </label>
              <label className="ui-field">
                Mot de passe initial (12+ car.) *
                <input
                  type="password"
                  required
                  minLength={12}
                  maxLength={128}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </label>
            </>
          )}
          <label className="ui-field">
            Rôle
            <select
              value={role}
              onChange={(e) => {
                const nextRole = e.target.value as "eleveur" | "lecteur";
                setRole(nextRole);
                if (nextRole === "lecteur") {
                  setPerms((prev) => {
                    const downgraded: Partial<PermissionsMap> = {};
                    for (const mod of EMPLOYEE_MODULES) {
                      downgraded[mod] = prev[mod] === "ecriture" ? "lecture" : prev[mod];
                    }
                    return downgraded;
                  });
                }
              }}
            >
              <option value="eleveur">Éleveur</option>
              <option value="lecteur">Lecteur (lecture seule)</option>
            </select>
          </label>
          {editingEmp && (
            <label className="ui-field">
              Statut du compte
              <select
                value={actif ? "true" : "false"}
                onChange={(e) => setActif(e.target.value === "true")}
              >
                <option value="true">Actif</option>
                <option value="false">Désactivé</option>
              </select>
            </label>
          )}

          <div className="sm:col-span-2">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-fauve-dark">
                Attribution des droits d'accès par module
              </h4>
              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={() => {
                    const next: Partial<PermissionsMap> = {};
                    for (const mod of EMPLOYEE_MODULES) next[mod] = "aucun";
                    setPerms(next);
                  }}
                  className="rounded-lg border border-beige-soft bg-fond px-2 py-1 text-xs font-semibold text-encre-soft hover:border-fauve hover:text-fauve-dark"
                >
                  Aucun
                </button>
                <button
                  type="button"
                  onClick={() => {
                    const next: Partial<PermissionsMap> = {};
                    for (const mod of EMPLOYEE_MODULES) next[mod] = "lecture";
                    setPerms(next);
                  }}
                  className="rounded-lg border border-beige-soft bg-fond px-2 py-1 text-xs font-semibold text-encre-soft hover:border-fauve hover:text-fauve-dark"
                >
                  Tout lecture
                </button>
                {role === "eleveur" && (
                  <button
                    type="button"
                    onClick={() => {
                      const next: Partial<PermissionsMap> = {};
                      for (const mod of EMPLOYEE_MODULES) next[mod] = "ecriture";
                      setPerms(next);
                    }}
                    className="rounded-lg border border-beige-soft bg-fond px-2 py-1 text-xs font-semibold text-fauve-dark hover:border-fauve"
                  >
                    Tout écriture
                  </button>
                )}
              </div>
            </div>
            <div className="grid grid-cols-1 gap-3 rounded-xl border border-beige-soft bg-fond p-3.5 sm:grid-cols-2">
              {EMPLOYEE_MODULES.map((mod) => (
                <label className="ui-field" key={mod}>
                  {mod}
                  <select
                    value={perms[mod] ?? "aucun"}
                    onChange={(e) =>
                      setPerms((prev) => ({
                        ...prev,
                        [mod]: e.target.value as NiveauAcces,
                      }))
                    }
                  >
                    <option value="aucun">Aucun</option>
                    <option value="lecture">Lecture</option>
                    {role === "eleveur" && <option value="ecriture">Écriture</option>}
                  </select>
                </label>
              ))}
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2 sm:col-span-2">
            <button type="button" className="ui-btn" onClick={() => setFormOpen(false)}>
              Annuler
            </button>
            <button type="submit" className="ui-btn-primary" disabled={submitting}>
              {submitting ? "Enregistrement…" : editingEmp ? "Mettre à jour" : "Créer l'employé"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={previewEmp !== null}
        title={previewEmp ? `Fiche membre — ${previewEmp.email}` : ""}
        onClose={() => setPreviewEmp(null)}
      >
        {previewEmp && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-2.5">
              <div className="ui-detail-box">
                <span>Rôle</span>
                <strong className="uppercase">{previewEmp.role}</strong>
              </div>
              <div className="ui-detail-box">
                <span>Statut</span>
                <strong>{previewEmp.actif ? "Actif" : "Désactivé"}</strong>
              </div>
            </div>
            <div className="ui-table-wrap">
              <table className="ui-table">
                <thead>
                  <tr>
                    <th>Module</th>
                    <th>Droit</th>
                  </tr>
                </thead>
                <tbody>
                  {EMPLOYEE_MODULES.map((mod) => (
                    <tr key={mod}>
                      <td className="capitalize">{mod}</td>
                      <td>
                        <strong className="capitalize text-fauve-dark">
                          {previewEmp.permissions[mod]}
                        </strong>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title="Supprimer cet employé"
        message={
          deleteTarget ? `Supprimer définitivement le compte ${deleteTarget.email} ?` : ""
        }
        loading={submitting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </section>
  );
}
