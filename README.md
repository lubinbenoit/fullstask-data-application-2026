# GearShare — fullstack data application (E5)

Dépôt personnel pour le module *Fullstack data application* (projet réalisé en solo).
Il contient deux choses :

1. **Les instructions des séances** (`seances/`), reprises du
   [dépôt du cours](https://github.com/Madwaks/fullstack-data-application-2026), avec les dossiers
   de TP tels que je les ai rendus à la fin de chaque séance.
2. **Le projet GearShare** (`projet-gearshare/`) : le **socle** construit au fil des TP 4 à 6, sur
   lequel j'ajoute maintenant les fonctionnalités évaluées.

## Arborescence

| Chemin | Contenu |
|---|---|
| `projet-gearshare/` | **Le projet évalué.** Backend FastAPI, frontend FastAPI + Jinja2, PostgreSQL, Docker Compose. |
| `projet-gearshare/AGENTS.md` | Le contexte du projet pour l'agent de code : stack, conventions, interdits. |
| `projet-gearshare/.github/` | Le skill `fiche-feature` et les agents `planificateur` et `relecteur`. |
| `projet-gearshare/CLAUDE.md`, `projet-gearshare/.claude/` | La même configuration pour Claude Code (importe `AGENTS.md`, renvoie vers les fichiers de `.github/`). |
| `projet-gearshare/docs/templates/` | Les gabarits de fiche feature et de plan d'implémentation. |
| `projet-gearshare/docs/features/<feature>/` | Pour chaque feature : `fiche.md` puis `plan.md`, validés avant l'implémentation. |
| `projet-gearshare/docs/retour-experience.md` | **Retour d'expérience** sur le travail avec l'agent : ses erreurs, comment je les ai vues, ce que j'ai corrigé. |
| `seances/seance-N-*/` | Le cours et le TP de chaque séance. Les dossiers `tp/` sont des **instantanés figés** : on n'y touche plus. |
| `PRESENTATION.md`, `OUTILS.md` | La présentation du module (dont la grille d'évaluation) et l'installation des outils. |

## Les fonctionnalités

| Feature | Origine | Fiche et plan | PR |
|---|---|---|---|
| Objets, réservations, comptes et authentification JWT | Socle (TP 1 à 5) | — | — |
| Avis sur les prêts terminés et réputation du prêteur | TP 6 | [fiche](projet-gearshare/docs/features/avis/fiche.md), [plan](projet-gearshare/docs/features/avis/plan.md) | [#12](https://github.com/lubinbenoit/fullstask-data-application-2026/pull/12) |
| Historique « Mes réservations » (mes prêts, mes emprunts) et confidentialité des réservations | Projet | [fiche](projet-gearshare/docs/features/historique/fiche.md), [plan](projet-gearshare/docs/features/historique/plan.md), [traces](projet-gearshare/docs/features/historique/traces/) | [#16](https://github.com/lubinbenoit/fullstask-data-application-2026/pull/16) |
| Recherche des objets libres sur un créneau (dates, mot-clé), réservation depuis un résultat | Projet | [fiche](projet-gearshare/docs/features/recherche-creneau/fiche.md), [plan](projet-gearshare/docs/features/recherche-creneau/plan.md), [traces](projet-gearshare/docs/features/recherche-creneau/traces/) | [#18](https://github.com/lubinbenoit/fullstask-data-application-2026/pull/18) |

Chaque nouvelle fonctionnalité suit le flow de la séance 6 et ajoute une ligne à ce tableau :
**fiche feature → plan validé → implémentation avec l'agent (un commit par étape du plan) →
pull request → revue → merge**.

## Démarrer le projet

Depuis `projet-gearshare/` (PowerShell) :

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

- Frontend : http://localhost:8080
- API et documentation : http://localhost:8000/docs
- Tests : `docker compose run --rm backend pytest`

La base des tests (`gearshare_test`) est créée automatiquement à la première création du volume
PostgreSQL, par `projet-gearshare/db/init/01-base-de-test.sql`. Sur un volume créé avant ce script,
les tests échouent avec `database "gearshare_test" does not exist` : créez-la une fois avec
`docker compose exec db createdb -U gearshare gearshare_test`, ou repartez d'un volume neuf avec
`docker compose down -v` (ce qui efface aussi les données de l'application).

## Conventions Git

- `main` ne reçoit que des merges de pull request.
- Une branche par feature, `feature/<nom>`, créée depuis un `main` à jour et supprimée après le merge.
- Messages de commit en français. Pour l'implémentation : `<Feature> — étape N du plan : …`.
- Toujours `git pull --rebase` avant de pousser, pour éviter les commits « Merge branch 'main' of … ».

## Historique du dépôt

L'historique Git ne reflète pas toute la vie du projet. Avant la séance 6, le travail a changé
plusieurs fois de dossier et d'hébergeur (copies locales, passage par GitLab puis GitHub). Certains
commits sont donc des imports en bloc. L'historique est propre à partir du TP 6 : la feature
*avis* y est livrée étape par étape, via des pull requests.

---

# Le module — README du cours

Bienvenue dans ce module de dernière année (E5) — cours et TP.

Vous allez construire une application fullstack (backend **FastAPI**, frontend Python séparé,
**PostgreSQL**, **Docker**) et apprendre à la construire **avec un agent de code** — **GitHub
Copilot** par défaut, ou Claude Code / Codex — sans jamais perdre la maîtrise de ce qu'il produit.

👉 **Commencez par [PRESENTATION.md](PRESENTATION.md)** : la présentation complète du module, ce
qu'on y fait, comment on est évalué, et comment travailler.

## Ce que vous allez apprendre

**Côté technique**

- concevoir une API REST avec FastAPI : routes, validation Pydantic, codes HTTP, documentation auto ;
- modéliser un schéma relationnel PostgreSQL correct et écrire le SQL correspondant ;
- structurer une application en couches avec SQLAlchemy et des migrations versionnées ;
- implémenter une authentification JWT et des autorisations ;
- écrire des tests pytest couvrant les cas nominaux **et** les cas d'erreur ;
- conteneuriser l'application avec Docker Compose et vérifier lint, tests et build avant chaque
  PR.

**Côté agentic**

- spécifier une feature de façon qu'un agent puisse réellement l'exécuter ;
- configurer un projet pour un agent (`AGENTS.md`, skills, agents spécialisés) ;
- valider un plan avant d'implémenter ;
- **reviewer du code généré** : schéma faux, migration destructrice, autorisation oubliée, test
  qui ne teste rien ;
- travailler en équipe : branches, pull requests, code review.

## Avant la séance 1 : mise à niveau Docker (optionnelle)

Si vous n'avez jamais utilisé Docker, faites en autonomie la
[séance 0 — Docker : histoire et fondamentaux](seances/seance-0-docker) : histoire du déploiement
logiciel, terminologie, Dockerfile, et un TP jusqu'à Docker Compose. Elle ne compte pas dans le
volume du module.

## Organisation

| # | Séance | Cours | TP |
|---|--------|-------|----|
| 0 | [Docker : histoire et fondamentaux](seances/seance-0-docker) *(optionnelle, en autonomie)* | [cours](seances/seance-0-docker/cours) | [tp](seances/seance-0-docker/tp) |
| 1 | [Les API et FastAPI](seances/seance-1-api) | [cours](seances/seance-1-api/cours) | [tp](seances/seance-1-api/tp) |
| 2 | [Tester une API](seances/seance-2-tests) | [cours](seances/seance-2-tests/cours) | [tp](seances/seance-2-tests/tp) |
| 3 | [PostgreSQL et le modèle relationnel](seances/seance-3-database) | [cours](seances/seance-3-database/cours) | [tp](seances/seance-3-database/tp) |
| 4 | [L'application web en couches](seances/seance-4-webapp) | [cours](seances/seance-4-webapp/cours) | [tp](seances/seance-4-webapp/tp) |
| 5 | [Authentification et autorisation](seances/seance-5-authentification) | [cours](seances/seance-5-authentification/cours) | [tp](seances/seance-5-authentification/tp) |
| 6 | [Développer une feature avec un agent](seances/seance-6-dev-agentic) | [cours](seances/seance-6-dev-agentic/cours) | [tp](seances/seance-6-dev-agentic/tp) |

Chaque séance se partage entre cours et TP — la séance 6 est plus dense.

Le TP n'est pas un exercice d'application : c'est là que vous construisez votre projet. À la fin
de la séance 6, l'essentiel de votre application existe.

## Le projet

- Sujet du projet : GearShare, identique pour tous les groupes
- Grille d'évaluation : voir [PRESENTATION.md](PRESENTATION.md#8-lévaluation)

## Templates réutilisables

Copiés et adaptés dans le socle, sous `projet-gearshare/docs/templates/` :

- [Fiche feature](projet-gearshare/docs/templates/fiche-feature.md) — la spécification d'une feature (version courte d'une PRD)
- [Plan d'implémentation](projet-gearshare/docs/templates/plan-implementation.md) — le plan à valider avant de laisser l'agent coder

## Ce que vous devez avoir avant la séance 1

- Un compte GitHub avec **GitHub Education** activé (Copilot gratuit).
- Git, Docker Desktop, et VS Code (ou PyCharm) installés.
- Les bases : Python, HTTP/REST, SQL, Git.

Suivez [OUTILS.md](OUTILS.md) pour la procédure d'installation détaillée, à faire **avant** le
premier cours.
