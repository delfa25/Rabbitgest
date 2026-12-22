export interface TotpSetup {
  secret: string;
  otpauth_uri: string;
  qr_data_url: string;
}

export interface AuditLogEntry {
  id: string;
  elevage_id: string | null;
  utilisateur_id: string | null;
  actor_email: string | null;
  action: string;
  cible_type: string | null;
  cible_id: string | null;
  details: string | null;
  ip_address: string | null;
  created_at: string;
}
