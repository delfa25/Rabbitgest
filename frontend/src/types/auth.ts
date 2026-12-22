export const MODULES = [
  "lapins",
  "reproduction",
  "engraissement",
  "ventes",
  "depenses",
  "parametres",
  "employes",
] as const;

export type ModuleApp = (typeof MODULES)[number];

export const EMPLOYEE_MODULES: ModuleApp[] = [
  "lapins",
  "reproduction",
  "engraissement",
  "ventes",
  "depenses",
  "parametres",
];

export type NiveauAcces = "aucun" | "lecture" | "ecriture";

export type PermissionsMap = Record<ModuleApp, NiveauAcces>;

export type RoleUtilisateur = "admin" | "eleveur" | "lecteur";

export interface UserWithPermissions {
  id: string;
  email: string;
  role: RoleUtilisateur;
  elevage_id: string;
  elevage_nom: string;
  actif: boolean;
  totp_enabled: boolean;
  permissions: PermissionsMap;
}

export interface TokenOut {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserWithPermissions;
}

export interface EmployeeCreatePayload {
  email: string;
  password: string;
  role: "eleveur" | "lecteur";
  permissions: Partial<PermissionsMap>;
}

export interface EmployeeUpdatePayload {
  role?: "eleveur" | "lecteur";
  actif?: boolean;
  permissions?: Partial<PermissionsMap>;
}
