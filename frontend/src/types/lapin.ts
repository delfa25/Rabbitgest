export type SexeLapin = "male" | "femelle" | "inconnu";

export type StatutLapin =
  | "vide"
  | "gestante"
  | "allaitante"
  | "reproducteur"
  | "engraissement"
  | "vendu"
  | "decede";

export const STATUTS_LAPIN: StatutLapin[] = [
  "vide",
  "gestante",
  "allaitante",
  "reproducteur",
  "engraissement",
  "vendu",
  "decede",
];

export interface Lapin {
  id: string;
  elevage_id: string;
  code: string;
  nom: string | null;
  sexe: SexeLapin;
  race: string | null;
  couleur: string | null;
  date_naissance: string | null;
  mere_id: string | null;
  pere_id: string | null;
  portee_id: string | null;
  statut: StatutLapin;
  photo_path: string | null;
  has_photo: boolean;
  actif: boolean;
  created_at: string;
  updated_at: string;
}

export interface LapinPayload {
  code: string;
  nom?: string | null;
  sexe: SexeLapin;
  race?: string | null;
  couleur?: string | null;
  date_naissance?: string | null;
  mere_id?: string | null;
  pere_id?: string | null;
  statut?: StatutLapin;
}

export interface LapinResume {
  id: string;
  code: string;
  nom: string | null;
  sexe: SexeLapin;
  race: string | null;
  couleur: string | null;
  date_naissance: string | null;
}

export interface LapinAncetreNode {
  lapin: LapinResume;
  mere: LapinAncetreNode | null;
  pere: LapinAncetreNode | null;
}

export interface LapinGenealogie {
  arbre: LapinAncetreNode;
  descendants: LapinResume[];
}
