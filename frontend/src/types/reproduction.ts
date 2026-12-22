export interface Palpation {
  id: string;
  saillie_id: string;
  date: string;
  positive: boolean;
}

export interface Portee {
  id: string;
  mise_bas_id: string;
  date_sevrage: string;
  date_vente_prevue: string;
  date_prochaine_saillie: string;
}

export interface MiseBas {
  id: string;
  saillie_id: string;
  date: string;
  nes: number;
  morts: number;
  males: number;
  femelles: number;
  vivants: number;
  portee: Portee | null;
}

export interface Saillie {
  id: string;
  elevage_id: string;
  femelle_id: string;
  male_id: string;
  femelle_code: string;
  male_code: string;
  date_saillie: string;
  date_palpation_estimee: string;
  mise_bas_estimee: string;
  created_at: string;
  palpation: Palpation | null;
  mise_bas: MiseBas | null;
}

export interface RatioInfo {
  nb_males: number;
  nb_femelles: number;
  ratio_femelles_par_male_cible: number;
  ratio_actuel: number | null;
  ratio_ok: boolean;
  alerte: string | null;
}

export interface ReproductionResume {
  total_saillies: number;
  palpations_positives: number;
  total_mises_bas: number;
  taux_fertilite: number;
  taux_fertilite_cible: number;
  taux_fecondite: number;
  taux_fecondite_cible: number;
  ratio: RatioInfo;
}

export interface CompatibiliteCouple {
  femelle_id: string;
  femelle_code: string;
  male_id: string;
  male_code: string;
  compatible: boolean;
  taux_consanguinite: number;
  niveau: "compatible" | "risque_modere" | "consanguin" | string;
  motif: string;
  ancetres_communs: string[];
}

export interface ReleveCroisable {
  id: string;
  code: string;
  nom: string | null;
  sexe: string;
  race: string | null;
  couleur: string | null;
  statut: string;
  date_naissance: string | null;
  age_jours: number | null;
  date_maturite_repro: string | null;
  pret_reproduction: boolean;
  partenaires_compatibles: string[];
}

export interface RecommandationRenouvellement {
  reproducteur_id: string;
  code: string;
  sexe: string;
  race: string | null;
  couleur: string | null;
  age_mois: number | null;
  nb_portees: number;
  nb_partenaires_compatibles: number;
  priorite: "ok" | "anticiper" | "prioritaire" | string;
  raison: string;
  descendants_croisables: string[];
  conseil_externe: string | null;
}

export interface ConsanguiniteAnalyse {
  couples_actuels: CompatibiliteCouple[];
  recommandations: RecommandationRenouvellement[];
  releve_croisable: ReleveCroisable[];
}
