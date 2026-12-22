"""Script CLI d'export de Suivie_lapin.xlsx avec rapport de cohérence."""
import argparse
import sys
import uuid
from pathlib import Path

from app.db.session import SessionLocal
from app.repositories import utilisateur_repo
from app.services import export_service


def main() -> int:
    parser = argparse.ArgumentParser(description="Exporte un élevage vers Suivie_lapin.xlsx")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--elevage-id", help="UUID de l'élevage à exporter")
    group.add_argument("--email", help="E-mail d'un utilisateur de l'élevage")
    parser.add_argument(
        "--output",
        default="Suivie_lapin.xlsx",
        help="Chemin du fichier XLSX de sortie",
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.elevage_id:
            elevage_id = uuid.UUID(args.elevage_id)
            if utilisateur_repo.get_elevage_by_id(db, elevage_id) is None:
                print("Élevage introuvable.", file=sys.stderr)
                return 1
        else:
            user = utilisateur_repo.get_user_by_email(db, args.email)
            if user is None:
                print("Utilisateur introuvable.", file=sys.stderr)
                return 1
            elevage_id = user.elevage_id

        anomalies = export_service.compute_coherence_for_elevage(db, elevage_id)
        for anomalie in anomalies:
            print(
                f"[{anomalie.severite.upper()}] {anomalie.feuille} "
                f"({anomalie.reference}): {anomalie.message}"
            )

        xlsx_bytes = export_service.build_excel_bytes(db, elevage_id)
        Path(args.output).write_bytes(xlsx_bytes)
        print(f"Export terminé : {args.output} ({len(anomalies)} anomalie(s) signalée(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
