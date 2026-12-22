import {
  ChevronDown,
  ChevronRight,
  RotateCcw,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Users,
} from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { Modal } from "../components/Modal";
import { RowActions } from "../components/RowActions";
import { useAuth } from "../context/AuthContext";
import type { ParametresState } from "../types/phase4";
import { EmployeesPage } from "./EmployeesPage";
import { SecurityPage } from "./SecurityPage";

type ParamSubTab = "regles" | "employes" | "securite";

interface RuleDefinition {
  key: string;
  label: string;
}

interface RuleGroup {
  id: string;
  title: string;
  description: string;
  rules: RuleDefinition[];
}

const RULE_GROUPS: RuleGroup[] = [
  {
    id: "gestation",
    title: "Gestation",
    description: "Durées minimale, moyenne (calculs de mise bas) et maximale de gestation.",
    rules: [
      { key: "gestation_min_jours", label: "Durée minimale (jours)" },
      { key: "gestation_moyenne_jours", label: "Durée moyenne utilisée pour les calculs (jours)" },
      { key: "gestation_max_jours", label: "Durée maximale (jours)" },
    ],
  },
  {
    id: "rationnement",
    title: "Rationnement alimentaire",
    description: "Rations quotidiennes par statut et pour un lot de 4 lapereaux en engraissement.",
    rules: [
      { key: "ration_vide_g", label: "Femelle vide / reproducteur (g/j)" },
      { key: "ration_gestante_g", label: "Femelle gestante (g/j)" },
      { key: "ration_allaitante_g", label: "Femelle allaitante (g/j)" },
      {
        key: "ration_engraissement_min_g",
        label: "Engraissement début — base 4 lapereaux (g/j)",
      },
      {
        key: "ration_engraissement_max_g",
        label: "Engraissement fin — base 4 lapereaux (g/j)",
      },
    ],
  },
  {
    id: "ages_delais",
    title: "Sevrage, vente & âges de reproduction",
    description: "Seuils d'âge pour le sevrage, la commercialisation et la mise en reproduction.",
    rules: [
      { key: "sevrage_jours", label: "Âge au sevrage (jours)" },
      { key: "vente_min_semaines", label: "Âge minimum de vente (semaines)" },
      { key: "reproduction_min_mois", label: "Âge minimum de reproduction (mois)" },
      { key: "reproduction_max_mois", label: "Âge maximum de reproduction (mois)" },
    ],
  },
  {
    id: "mortalite",
    title: "Seuils d'alerte mortalité",
    description: "Taux maximaux (de 0 à 1) déclenchant les alertes en maternité et engraissement.",
    rules: [
      { key: "mortalite_maternite_max", label: "Mortalité maternité maximale (0 à 1)" },
      { key: "mortalite_engraissement_max", label: "Mortalité engraissement maximale (0 à 1)" },
    ],
  },
  {
    id: "conduite",
    title: "Conduite & objectifs de reproduction",
    description: "Ratio reproducteurs, objectifs de fertilité/fécondité, taille de portée et cycle.",
    rules: [
      { key: "ratio_femelles_par_male", label: "Ratio maximum femelles par mâle" },
      { key: "taux_fertilite_cible", label: "Cible taux de fertilité (0 à 1)" },
      { key: "taux_fecondite_cible", label: "Cible taux de fécondité (0 à 1)" },
      { key: "portee_min_rentable", label: "Taille minimale de portée rentable" },
      { key: "cycle_jours", label: "Durée cible du cycle entre portées (jours)" },
    ],
  },
];

const LABEL_BY_KEY: Record<string, string> = Object.fromEntries(
  RULE_GROUPS.flatMap((g) => g.rules.map((r) => [r.key, r.label])),
);

export function ParametresPage() {
  const { user, canAccess } = useAuth();
  const canReadRules = canAccess("parametres", "lecture");
  const canWriteRules = canAccess("parametres", "ecriture");
  const isAdmin = user?.role === "admin";

  const [subTab, setSubTab] = useState<ParamSubTab>(canReadRules ? "regles" : "securite");
  const [state, setState] = useState<ParametresState | null>(null);
  const [search, setSearch] = useState("");
  const [filterSource, setFilterSource] = useState<"" | "custom" | "default">("");
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    gestation: true,
    rationnement: true,
    ages_delais: false,
    mortalite: false,
    conduite: false,
  });
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [editKey, setEditKey] = useState<string | null>(null);
  const [editVal, setEditVal] = useState(0);
  const [previewKey, setPreviewKey] = useState<string | null>(null);

  useEffect(() => {
    if (subTab === "regles" && !canReadRules) setSubTab("securite");
    if (subTab === "employes" && !isAdmin) setSubTab(canReadRules ? "regles" : "securite");
  }, [subTab, canReadRules, isAdmin]);

  const loadParams = useCallback(async () => {
    if (!canReadRules) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const data = await apiFetch<ParametresState>("/api/parametres");
      setState(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Chargement impossible");
    } finally {
      setLoading(false);
    }
  }, [canReadRules]);

  useEffect(() => {
    loadParams();
  }, [loadParams]);

  async function handleSaveSingle(e: FormEvent) {
    e.preventDefault();
    if (!editKey) return;
    setError(null);
    setSavedMsg(null);
    try {
      const data = await apiFetch<ParametresState>("/api/parametres", {
        method: "PUT",
        body: JSON.stringify({ parametres: { [editKey]: editVal } }),
      });
      setState(data);
      setEditKey(null);
      setSavedMsg("Règle mise à jour pour cet élevage.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Enregistrement impossible");
    }
  }

  async function handleResetAll() {
    setError(null);
    setSavedMsg(null);
    try {
      const data = await apiFetch<ParametresState>("/api/parametres", { method: "DELETE" });
      setState(data);
      setSavedMsg("Valeurs par défaut restaurées.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Réinitialisation impossible");
    }
  }

  function toggleGroup(id: string) {
    setOpenGroups((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  function setAllGroups(expanded: boolean) {
    const next: Record<string, boolean> = {};
    for (const g of RULE_GROUPS) next[g.id] = expanded;
    setOpenGroups(next);
  }

  const isFiltering = Boolean(search.trim() || filterSource);
  const filteredGroups = state
    ? RULE_GROUPS.map((group) => {
        const matchingRules = group.rules.filter((rule) => {
          if (!(rule.key in state.regles)) return false;
          const q = search.trim().toLowerCase();
          const isCustom = rule.key in state.surcharges;
          const matchesSearch =
            !q ||
            rule.label.toLowerCase().includes(q) ||
            rule.key.toLowerCase().includes(q) ||
            group.title.toLowerCase().includes(q);
          const matchesSource =
            !filterSource || (filterSource === "custom" ? isCustom : !isCustom);
          return matchesSearch && matchesSource;
        });
        return { ...group, rules: matchingRules };
      }).filter((g) => g.rules.length > 0)
    : [];

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-beige-soft bg-white p-2 shadow-card">
        {canReadRules && (
          <button
            type="button"
            onClick={() => setSubTab("regles")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${
              subTab === "regles"
                ? "bg-fauve text-blanc shadow-sm"
                : "text-encre-soft hover:bg-beige-cream hover:text-fauve-dark"
            }`}
          >
            <SlidersHorizontal className="h-4 w-4" />
            Règles d&apos;élevage
          </button>
        )}
        {isAdmin && (
          <button
            type="button"
            onClick={() => setSubTab("employes")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${
              subTab === "employes"
                ? "bg-fauve text-blanc shadow-sm"
                : "text-encre-soft hover:bg-beige-cream hover:text-fauve-dark"
            }`}
          >
            <Users className="h-4 w-4" />
            Employés &amp; Droits
          </button>
        )}
        <button
          type="button"
          onClick={() => setSubTab("securite")}
          className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${
            subTab === "securite"
              ? "bg-fauve text-blanc shadow-sm"
              : "text-encre-soft hover:bg-beige-cream hover:text-fauve-dark"
          }`}
        >
          <ShieldCheck className="h-4 w-4" />
          Sécurité &amp; Audit
        </button>
      </div>

      {subTab === "employes" && isAdmin && <EmployeesPage />}
      {subTab === "securite" && <SecurityPage />}

      {subTab === "regles" && canReadRules && (
        <div className="space-y-4">
          {error && (
            <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
              {error}
            </div>
          )}
          {savedMsg && (
            <div className="rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
              {savedMsg}
            </div>
          )}

          <div className="ui-toolbar">
            <div className="flex flex-1 flex-wrap items-center gap-2.5">
              <div className="relative min-w-[210px] flex-1 sm:max-w-xs">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-encre-soft" />
                <input
                  type="search"
                  className="!pl-9"
                  placeholder="Filtrer les règles ou groupes…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
              <select
                className="!w-auto min-w-[160px]"
                value={filterSource}
                onChange={(e) => setFilterSource(e.target.value as "" | "custom" | "default")}
              >
                <option value="">Toutes les règles</option>
                <option value="custom">Personnalisées</option>
                <option value="default">Par défaut</option>
              </select>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" className="ui-btn" onClick={() => setAllGroups(true)}>
                Tout déplier
              </button>
              <button type="button" className="ui-btn" onClick={() => setAllGroups(false)}>
                Tout replier
              </button>
              {canWriteRules && (
                <button type="button" className="ui-btn" onClick={handleResetAll}>
                  <RotateCcw className="h-4 w-4" />
                  Réinitialiser tout
                </button>
              )}
            </div>
          </div>

          {loading ? (
            <div className="ui-card py-10 text-center text-sm text-encre-soft">
              Chargement des paramètres…
            </div>
          ) : filteredGroups.length === 0 ? (
            <div className="ui-card py-10 text-center text-sm text-encre-soft">
              Aucune règle ne correspond aux filtres.
            </div>
          ) : (
            <div className="space-y-3">
              {filteredGroups.map((group) => {
                const expanded = isFiltering || Boolean(openGroups[group.id]);
                const customCount = group.rules.filter(
                  (r) => state && r.key in state.surcharges,
                ).length;
                return (
                  <div
                    key={group.id}
                    className="overflow-hidden rounded-2xl border border-beige-soft bg-white shadow-card"
                  >
                    <button
                      type="button"
                      onClick={() => toggleGroup(group.id)}
                      className="flex w-full items-center justify-between gap-3 px-5 py-4 text-left transition hover:bg-beige-cream/40"
                    >
                      <div className="flex min-w-0 items-center gap-3">
                        <span className="grid h-8 w-8 shrink-0 place-items-center rounded-xl bg-beige-cream text-fauve-dark">
                          {expanded ? (
                            <ChevronDown className="h-4 w-4" />
                          ) : (
                            <ChevronRight className="h-4 w-4" />
                          )}
                        </span>
                        <div className="min-w-0">
                          <div className="text-sm font-bold text-fauve-dark sm:text-base">
                            {group.title}
                          </div>
                          <div className="truncate text-xs text-encre-soft">
                            {group.description}
                          </div>
                        </div>
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        {customCount > 0 && (
                          <span className="ui-badge border-beige-fauve/70 bg-beige-cream text-fauve-dark">
                            {customCount} modifiée(s)
                          </span>
                        )}
                        <span className="ui-badge border-stone-200 bg-stone-100 text-stone-700">
                          {group.rules.length} règle(s)
                        </span>
                      </div>
                    </button>

                    {expanded && state && (
                      <div className="border-t border-beige-soft/70 overflow-x-auto">
                        <table className="ui-table">
                          <thead>
                            <tr>
                              <th>Paramètre</th>
                              <th>Valeur active</th>
                              <th>Origine</th>
                              <th>Actions</th>
                            </tr>
                          </thead>
                          <tbody>
                            {group.rules.map((rule) => {
                              const val = state.regles[rule.key];
                              const isCustom = rule.key in state.surcharges;
                              return (
                                <tr key={rule.key}>
                                  <td>
                                    <strong className="text-encre">{rule.label}</strong>
                                  </td>
                                  <td>
                                    <strong className="text-fauve-dark">{val}</strong>
                                  </td>
                                  <td>
                                    <span
                                      className={`ui-badge ${
                                        isCustom
                                          ? "border-beige-fauve/70 bg-beige-cream text-fauve-dark"
                                          : "border-stone-200 bg-stone-100 text-stone-600"
                                      }`}
                                    >
                                      {isCustom ? "Personnalisée" : "Par défaut"}
                                    </span>
                                  </td>
                                  <td>
                                    <RowActions
                                      onPreview={() => setPreviewKey(rule.key)}
                                      onEdit={() => {
                                        setEditKey(rule.key);
                                        setEditVal(val);
                                        setError(null);
                                      }}
                                      canEdit={canWriteRules}
                                      canDelete={false}
                                    />
                                  </td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          <Modal
            open={editKey !== null}
            title={editKey ? `Modifier : ${LABEL_BY_KEY[editKey] ?? editKey}` : ""}
            onClose={() => setEditKey(null)}
          >
            <form onSubmit={handleSaveSingle} className="space-y-4">
              <label className="ui-field">
                Nouvelle valeur
                <input
                  type="number"
                  step="any"
                  required
                  value={editVal}
                  onChange={(e) => setEditVal(Number(e.target.value))}
                />
              </label>
              <div className="flex justify-end gap-2">
                <button type="button" className="ui-btn" onClick={() => setEditKey(null)}>
                  Annuler
                </button>
                <button type="submit" className="ui-btn-primary">
                  Enregistrer
                </button>
              </div>
            </form>
          </Modal>

          <Modal
            open={previewKey !== null}
            title={previewKey ? LABEL_BY_KEY[previewKey] ?? previewKey : ""}
            onClose={() => setPreviewKey(null)}
          >
            {previewKey && state && (
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
                <div className="ui-detail-box">
                  <span>Clé technique</span>
                  <strong>{previewKey}</strong>
                </div>
                <div className="ui-detail-box">
                  <span>Valeur active</span>
                  <strong>{state.regles[previewKey]}</strong>
                </div>
                <div className="ui-detail-box">
                  <span>Source</span>
                  <strong>
                    {previewKey in state.surcharges ? "Personnalisée" : "Par défaut"}
                  </strong>
                </div>
              </div>
            )}
          </Modal>
        </div>
      )}
    </section>
  );
}
