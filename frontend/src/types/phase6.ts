export interface AnomalieCoherence {
  feuille: string;
  reference: string;
  severite: "erreur" | "avertissement";
  message: string;
}

export interface CoherenceReport {
  total_anomalies: number;
  erreurs: number;
  avertissements: number;
  anomalies: AnomalieCoherence[];
}

export interface ImportAvertissement {
  feuille: string;
  ligne: number;
  message: string;
}

export interface ImportReport {
  lapins_crees: number;
  lapereaux_crees: number;
  saillies_crees: number;
  palpations_crees: number;
  mises_bas_crees: number;
  depenses_crees: number;
  lignes_ignorees: number;
  avertissements: ImportAvertissement[];
}
