# Développer avec plusieurs IA

1. **Source de vérité** : `AGENTS.md` + `docs/`. Tous les outils (Claude Code, Codex CLI,
   Gemini CLI, Cursor, Aider…) lisent les mêmes fichiers.
2. **Rôles** : un agent *implémente*, un second *relit* (autre modèle de préférence),
   un troisième *audite la sécurité* avant chaque fin de phase.
3. **Parallélisme** : `git worktree add ../cuni-phase2 -b phase-2` pour un agent par branche.
4. **Arbitre** : la CI. Rien n'est fusionné si elle est rouge, quelle que soit l'IA auteure.
5. **Apprentissage** : écrivez vous-même au moins un endpoint et un composant par phase ;
   demandez aux IA de vous les expliquer et de les critiquer, pas seulement de les produire.
