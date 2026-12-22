export interface Pesee {
  id: string;
  portee_id: string;
  date: string;
  poids_moyen_g: number;
  created_at: string;
}

export interface LapereauPortee {
  id: string;
  code: string;
  nom: string | null;
  sexe: "male" | "femelle" | "inconnu";
  race: string | null;
  couleur: string | null;
  statut: string;
  date_naissance: string | null;
  portee_id: string | null;
  actif: boolean;
}

export interface PorteeDetail {
  id: string;
  mise_bas_id: string;
  femelle_code: string;
  male_code: string;
  date_mise_bas: string;
  date_sevrage_prevue: string;
  date_vente_prevue: string;
  sevrage_effectif_date: string | null;
  nes: number;
  males_naissance: number;
  femelles_naissance: number;
  morts_naissance: number;
  morts_maternite: number;
  morts_engraissement: number;
  effectif_sevre: number | null;
  vendus: number;
  disponibles: number;
  taux_mortalite_maternite: number;
  taux_mortalite_engraissement: number;
  alerte_mortalite: boolean;
  pesees: Pesee[];
  lapereaux: LapereauPortee[];
}

export interface RationLigne {
  categorie: string;
  effectif: number;
  ration_unitaire_g: number;
  total_g: number;
}

export interface Rationnement {
  date_calcul: string;
  lignes: RationLigne[];
  total_g_par_jour: number;
  total_kg_par_jour: number;
}

export interface Vente {
  id: string;
  elevage_id: string;
  portee_id: string;
  femelle_code: string;
  date: string;
  quantite: number;
  prix: number;
  created_at: string;
}

export interface ParametresState {
  regles: Record<string, number>;
  surcharges: Record<string, number>;
}
