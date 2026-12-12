# Retour d'expérience : développer GearShare avec un agent de code

Projet réalisé en solo, avec **Claude Code** (outil accepté par le module à la place de Copilot).
Ce document couvre les deux features ajoutées au socle : *historique* (PR #16) et *recherche par
créneau* (PR #18). Le détail de chaque échange avec les agents (prompts, réponses brutes,
vérifications, arbitrages) est dans `docs/features/<feature>/traces/`.

## 1. Comment j'ai travaillé avec l'agent

- **Configuration** : `AGENTS.md` décrit la stack, les conventions et les interdits. Le skill
  `fiche-feature` et les agents `planificateur` et `relecteur` sont dans `.github/` (format du
  cours). `.claude/` ne fait que les charger, pour qu'il n'y ait qu'une seule version de chaque
  consigne.
- **Fiche** : l'agent pose des questions par séries, et c'est moi qui tranche chaque décision
  (périmètre, messages, limites). Une fiche n'est « validée » que quand je l'ai relue.
- **Plan et revue par des sous-agents à contexte vierge**, en lecture seule. Ils ne connaissent
  que la fiche, le code et leurs instructions : ils ne partagent pas les hypothèses de la
  conversation qui a écrit le code. L'agent principal **vérifie leurs affirmations dans le code**
  avant de me les présenter, et j'arbitre.
- **Implémentation** : une étape du plan par commit, tests au vert à chaque commit. Après chaque
  étape, l'agent fait une vérification par mutation : il retire une règle et regarde si un test
  échoue.
- **Recette** : rejouée dans le navigateur par l'agent (Playwright), puis par moi dans Docker,
  avec plusieurs comptes.

## 2. Où l'agent s'est trompé, comment je l'ai vu, ce que j'ai corrigé

| # | Erreur | Comment elle a été vue | Correction |
|---|---|---|---|
| 1 | *Historique* : le commit de l'étape 2 affirmait que « chaque règle retirée fait échouer un test ». La mutation retirait 4 chargements anticipés **à la fois**. Le test anti-N+1 était trop faible (toutes les lignes partageaient le même objet et les mêmes utilisateurs), et le départage par `id` n'était pas testé. | Le relecteur, puis une mutation faite une règle à la fois, qui a laissé la suite verte. | Données de test distinctes par ligne, test du départage, mutations refaites une par une. |
| 2 | *Recherche* : **la même faute de méthode** sur la liste d'exceptions du jeton. `ValueError` n'était couverte par aucun test (jeton bien signé dont le `sub` n'est pas un nombre), alors que sans elle, une route publique répondrait 500. | Le relecteur. Une mutation l'a confirmé (234 tests restaient verts). | Deux tests ajoutés, mutation refaite. |
| 3 | *Recherche* : la fiche, rédigée avec l'agent, affirmait qu'un propriétaire retrouve ses objets indisponibles « depuis leur annonce ». C'est faux : aucune page ne les liste. | Le planificateur, en lisant le code. | Nouveau critère AC-04.3 : sans créneau, le propriétaire connecté voit ses objets indisponibles. |
| 4 | *Recherche* : deux mutations mal conçues. Elles visaient l'utilisateur d'id 1, qui n'existe pas dans la base de test, et ne prouvaient donc rien. Le test « sans jeton » tournait sur une base vide. | L'agent lui-même, en voyant des mutations « survivre ». | Mutations refaites avec un utilisateur réel. Alice est ajoutée au test « sans jeton ». |
| 5 | *Recherche* : un ancien serveur frontend, lancé par l'agent à l'étape 2, tournait encore. Les vérifications de l'étape 5 ont d'abord porté sur l'ancien code. | Les résultats incohérents (erreur 500, page sans formulaire). | Processus arrêté, vérifications refaites. |
| 6 | *Historique* : mauvais ordre donné pour la fin de PR (fusionner, puis ajouter le lien de la PR dans le README). | Moi, en relisant les consignes. | Une petite PR (#17) pour le README. Ordre corrigé pour la feature suivante. |
| 7 | Écarts au plan non reportés : `style.css` modifié hors plan, une mention « À valider » restée dans un plan validé. | Le relecteur. | Plan mis à jour. |
| 8 | Rien ne créait la base `gearshare_test`. Après un `docker compose down -v`, les tests échouaient (225 erreurs). L'agent ne pouvait pas le voir : il n'a pas Docker et utilise sa propre base de test. | Moi, en lançant les tests dans Docker pendant la recette. | Script `db/init/01-base-de-test.sql`, exécuté à la création du volume. |

Ce qui n'était pas une erreur de l'agent, mais l'a fait chercher :
- Docker refusait les fichiers d'un dossier synchronisé par un outil de sauvegarde. J'ai déplacé
  le projet dans `C:\dev\`.
- Un objet manquait pendant la recette de l'historique : un vieux volume contenait deux comptes
  « Alice ». Je l'ai noté au backlog, parce que `display_name` n'est pas unique.

## 3. Ce qui a bien marché

- **Les sous-agents à contexte vierge trouvent ce que la conversation principale ne voit plus.**
  Le planificateur a corrigé ma fiche (erreur 3). Les deux relectures ont trouvé des tests trop
  faibles que l'agent principal avait déclarés solides (erreurs 1 et 2).
- **Les questions posées avant d'écrire du code** (série de questions sur la fiche, puis 6 et
  7 questions du planificateur) ont réglé des ambiguïtés : quel message l'emporte, quel ordre
  pour les erreurs, que faire d'une date mal formée.
- **Les tests par mutation** transforment une affirmation (« c'est testé ») en preuve, et ont
  révélé de vrais trous, à condition de retirer une seule règle à la fois.
- **Les traces** : je peux montrer pour chaque décision qui l'a proposée et qui l'a validée.

## 4. Limites et leçons

- **Une affirmation de l'agent n'est pas une preuve.** Ses messages de commit et ses comptes
  rendus étaient sincères, mais deux fois faux sur la solidité des tests. Je demande maintenant
  la commande ou la mutation qui le montre.
- **Une leçon notée dans une trace ne suffit pas** : la faute de l'erreur 1 s'est reproduite à
  l'erreur 2. Il faudrait l'écrire dans `AGENTS.md` (« une mutation = une seule règle retirée,
  y compris dans une liste »), voire l'automatiser.
- **L'agent ne voit pas mon environnement.** Sans Docker, il ne pouvait pas voir l'erreur 8.
  La recette dans Docker reste indispensable.
- **Le frontend n'a pas de tests automatiques** : son affichage repose sur `curl`, Playwright et
  la recette manuelle.
- **En solo, il n'y a pas de relecture humaine** : le relecteur la remplace en partie, mais c'est
  à moi d'arbitrer chaque défaut, et de ne pas tout accepter par défaut.
- **Coût** : fiche, plan, deux sous-agents et recette prennent plus de temps que « demander le
  code ». En échange, les deux features ont été livrées sans régression connue et avec des choix
  documentés.

## 5. Backlog issu de ces features

- Rendre `display_name` unique, ou afficher autre chose pour distinguer deux comptes.
- Une page « Modifier mon objet », pour remettre un objet en disponible depuis l'interface.
- Une suite de tests frontend, et un lint automatique (hook) avant chaque PR.
