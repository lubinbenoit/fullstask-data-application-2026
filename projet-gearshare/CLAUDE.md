# GearShare — instructions pour Claude Code

@AGENTS.md

## Utiliser Claude Code sur ce projet
- Lancer Claude Code depuis ce dossier (`projet-gearshare/`) : c'est ici qu'il trouve
  `CLAUDE.md`, le skill et les sous-agents de `.claude/`.
- Les instructions de référence sont celles de `.github/` (format Copilot, demandé par le
  cours). Les fichiers de `.claude/` ne font que les charger : on ne modifie que `.github/`.

## Flow d'une feature (séance 6)
1. Fiche : skill `fiche-feature` → `docs/features/<nom>/fiche.md`, statut passé à
   « validée » par l'humain.
2. Plan : sous-agent `planificateur` → plan rendu dans sa réponse, enregistré dans
   `docs/features/<nom>/plan.md` après validation par l'humain.
3. Implémentation : sur une branche `feature/<nom>`, une étape du plan à la fois,
   un commit par étape (`<Feature> — étape N du plan : …`), tests au vert à chaque commit.
4. Revue : sous-agent `relecteur` sur le diff `main...HEAD`. Il ne corrige rien ;
   l'humain choisit les défauts à corriger ou à écarter.
5. Pull request vers `main` : lien vers la fiche et le plan, critères couverts,
   défauts écartés avec leur raison.

Ne jamais passer à l'étape suivante du flow sans la validation explicite de l'humain.
