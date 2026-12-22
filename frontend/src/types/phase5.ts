export type TypeDepense = "alimentation" | "soins" | "materiel" | "autre";

export const TYPES_DEPENSE: TypeDepense[] = ["alimentation", "soins", "materiel", "autre"];

export interface Depense {
  id: string;
  elevage_id: string;
  libelle: string;
  type: TypeDepense;
  montant: number;
  date: string;
  created_at: string;
}

export interface DepenseStatsType {
  type: TypeDepense;
  nombre: number;
  total: number;
  intervalle_moyen_jours: number | null;
}

export interface DepensesResume {
  total_depenses: number;
  nombre_depenses: number;
  intervalle_moyen_global_jours: number | null;
  par_type: DepenseStatsType[];
}

export interface KpiData {
  taux_fertilite: number;
  taux_fertilite_cible: number;
  taux_fecondite: number;
  taux_fecondite_cible: number;
  taille_portee_moyenne: number;
  portee_min_rentable: number;
  taux_mortalite_maternite: number;
  mortalite_maternite_max: number;
  taux_mortalite_engraissement: number;
  mortalite_engraissement_max: number;
  cycle_moyen_jours: number | null;
  cycle_cible_jours: number;
}

export interface RentabiliteData {
  total_depenses: number;
  total_ventes: number;
  lapins_vendus: number;
  cout_par_lapin_vendu: number | null;
  marge_nette: number;
}

export interface AlerteElevage {
  type_alerte: string;
  titre: string;
  echeance: string;
  jours_restants: number;
  en_retard: boolean;
  cible_id: string;
  femelle_code: string;
}

export interface DashboardData {
  date_reference: string;
  nb_lapins_actifs: number;
  nb_femelles_reproductrices: number;
  nb_males_reproducteurs: number;
  ratio_ok: boolean;
  kpis: KpiData;
  rentabilite: RentabiliteData | null;
  alertes: AlerteElevage[];
}
