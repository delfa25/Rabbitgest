# Modèle de données (cible)

```
elevage 1─n utilisateur
elevage 1─n lapin ─(mere_id, pere_id)→ lapin
lapin(femelle) 1─n saillie n─1 lapin(male)
saillie 1─0..1 palpation
saillie 1─0..1 mise_bas 1─1 portee
portee 1─n pesee
lapin 1─n soin
elevage 1─n depense · elevage 1─n vente · elevage 1─n parametre
```

Toutes les tables métier : `id`, `elevage_id`, `created_at`, `updated_at`.

| Table | Champs clés |
|---|---|
| lapin | code, nom, sexe, race, couleur, date_naissance, mere_id, pere_id, statut, photo_path, actif |
| saillie | male_id, femelle_id, date_saillie, mise_bas_estimee (calculée) |
| palpation | saillie_id, date, positive |
| mise_bas | saillie_id, date, nes, morts, males, femelles |
| portee | mise_bas_id, date_sevrage, date_vente_prevue |
| pesee | portee_id, date, poids_moyen_g |
| depense | libelle, montant, date, type |
| vente | portee_id, date, quantite, prix |
| parametre | cle, valeur (les 10 commandements) |
