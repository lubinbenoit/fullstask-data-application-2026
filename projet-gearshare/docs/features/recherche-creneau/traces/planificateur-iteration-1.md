# Trace — planificateur, itération 1 (recherche par créneau)

- **Date** : 2026-12-12
- **Agent** : sous-agent généraliste à contexte vierge, en lecture seule, chargé de suivre
  `.github/agents/planificateur.agent.md`.
- **Entrée** : `docs/features/recherche-creneau/fiche.md` (validée).
- **Sortie retenue** : [`../plan.md`](../plan.md), c'est-à-dire la réponse brute avec AC-04.3
  intégré et les arbitrages ci-dessous.

## 1. Prompt envoyé

```text
Tu joues le rôle du sous-agent « planificateur » du projet GearShare.

Le projet est dans /home/user/fullstask-data-application-2026/projet-gearshare (tous les chemins ci-dessous sont relatifs à ce dossier).

1. Lis en entier `.github/agents/planificateur.agent.md` : ce sont tes instructions. Ignore son en-tête YAML et applique son contenu à la lettre.
2. La fiche feature validée à planifier est `docs/features/recherche-creneau/fiche.md`.
3. Le gabarit du plan est `docs/templates/plan-implementation.md`. Les conventions du projet sont dans `AGENTS.md`.
4. Pour info, des plans déjà validés pour d'autres features existent dans `docs/features/avis/plan.md` et `docs/features/historique/plan.md` : tu peux t'en inspirer pour le niveau de détail attendu, mais pas pour le contenu.

Contraintes :
- Tu ne modifies, ne crées et ne supprimes AUCUN fichier. Tu n'exécutes aucune commande qui modifie quoi que ce soit (pas de git commit, pas d'écriture, pas de docker). Lecture seule : lire des fichiers et chercher dans le code.
- Tu ne peux pas me poser de questions en cours de route : si la fiche est ambiguë ou incomplète, ne choisis pas en silence. Liste ces points, à la fin, dans une section « Questions sur la fiche ».
- Rends dans ta réponse finale le plan complet, en markdown, prêt à être enregistré tel quel dans `docs/features/recherche-creneau/plan.md` (statut « brouillon »), suivi de la liste des décisions techniques que tu as prises toi-même (exigée par tes instructions), puis des questions éventuelles.
- Rédige en français.```

## 2. Vérifications faites dans le code avant de présenter le plan

| Affirmation du planificateur | Vérification | Résultat |
|---|---|---|
| `deps.py` importe `Annotated` en double | lecture de `app/api/deps.py` | exact |
| `oauth2_scheme` a `auto_error=False`, ce qui permet une identification facultative | lecture de `app/api/deps.py` | exact |
| les exceptions sont traduites via `STATUS_PAR_EXCEPTION` | lecture de `app/main.py` | exact |
| `items.created_at` a une valeur par défaut `now()` côté serveur (même date pour toute une transaction) | lecture du modèle et de la migration | exact |
| les 5 tests existants à remplacer ou à adapter existent sous ces noms | `grep` dans `tests/test_items.py` et `tests/test_autorisations.py` | exact |
| `list_items` n'est appelé qu'à un seul endroit du frontend | `grep` : `frontend/app/routers/items.py:15` | exact |

## 3. Appréciation

**Points forts :**
- Il a repéré le piège de `now()` (heure de début de transaction) et en tire une fixture qui
  fixe `created_at`, plus un test de départage par `id`.
- Il écrit une seule fois la règle de chevauchement (`chevauchement_actif`), avec un test
  paramétré qui vérifie que la recherche et la réservation donnent la même réponse.
- Il ajoute des tests de sécurité en plus des critères : identité impossible à passer en
  paramètre, jeton mal signé, aucune information de réservation dans la réponse, pas de N+1.

**Erreur de la fiche relevée par l'agent (question 2)** : la section 6.2 de la fiche, que j'avais
rédigée, affirmait qu'un propriétaire retrouve ses objets indisponibles « depuis leur annonce ».
C'est faux : aucune page ne liste « mes objets ». Une fois la liste limitée aux objets disponibles,
il n'aurait donc plus pu repasser un objet en disponible. La fiche est corrigée (AC-04.3).

**Risque signalé à l'humain (décision 5)** : `GET /items` change de forme (un objet au lieu d'une
liste) et perd `skip`, `limit` et `disponible`. Cinq tests existants sont donc remplacés ou
adaptés. Ce n'est pas un contournement de la suite : la fiche fait disparaître ce comportement
(6.2). Ce changement sera annoncé dans la PR.

## 4. Arbitrages de l'humain (2026-12-12)

- Les 16 décisions techniques sont acceptées telles quelles. La décision 5 (« objets
  indisponibles toujours exclus ») est nuancée par AC-04.3.
- Les recommandations pour les 7 questions sont acceptées (réponses dans la section 2 du plan
  et la section 9 de la fiche).
- Question 2 : la fiche reçoit un nouveau critère **AC-04.3** ; la phrase fausse de 6.2 est corrigée.
- Choix de l'agent principal, pas du planificateur : AC-04.3 est intégré à l'**étape 2**
  plutôt qu'à l'étape 4 (que j'avais d'abord annoncée), parce que l'étape 1 fournit déjà
  l'identification facultative. Sinon, les commits des étapes 2 et 3 auraient caché à leur
  propriétaire ses objets indisponibles.

## 5. Réponse brute du planificateur

J'ai lu les instructions du planificateur, la fiche, le gabarit, AGENTS.md, tout le code concerné (deps, sécurité, exceptions, main, modèles, repositories, services et routers des objets et des réservations, schémas, conftest, tests des objets, des autorisations et des réservations, frontend : api_client, routers, list.html, detail.html, base.html) ainsi que les deux plans existants et la trace du relecteur de l'historique. Je n'ai modifié aucun fichier.

La fiche est bien au statut « validée ». Le plan prévoit 6 étapes. Le point le plus sensible : `GET /items` change de forme de réponse (un objet au lieu d'une liste) et perd `skip`, `limit` et `disponible`. Cinq tests existants doivent donc être réécrits à l'étape 2 (point 5 des décisions, à valider en priorité). J'ai aussi 7 questions sur la fiche ; la plus importante est la question 2 : un propriétaire n'a plus aucun accès à ses objets indisponibles.

---

# Plan d'implémentation : Rechercher les objets libres sur un créneau

> Le plan part d'une fiche **validée** et ne couvre que le MVP. Chaque étape peut être
> implémentée, testée et relue seule, et laisse l'application dans un état qui marche.

**Fiche** : [fiche.md](fiche.md)
**Statut** : brouillon

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (chercher les objets libres sur un créneau), US-02 (chercher par mot-clé), US-03 (réserver depuis un résultat), US-04 (une liste des objets fiable).
- Hors plan, renvoyé à une itération suivante :
  - V2 : la pagination, la recherche insensible aux accents, le refus de réserver un créneau passé.
  - Backlog : le calendrier de disponibilité, la recherche par catégorie, lieu ou prix, le choix du tri, les alertes, la durée maximale de créneau.
  - Tout le reste du « Hors périmètre » de la fiche, en particulier l'affichage à un tiers des créneaux occupés d'un objet.

## 2. Décisions retenues

**Reprises de la fiche (sections 7 et 9)** :
- La recherche est un formulaire sur la page des objets, pas une page dédiée.
- Le mot-clé (titre, casse ignorée) se combine avec les dates.
- Les objets de l'utilisateur connecté sont exclus des résultats, **seulement quand un créneau est saisi**. Sans critère, ou avec un mot-clé seul, il voit aussi ses objets.
- Un créneau qui commence avant aujourd'hui est refusé. Aucune durée maximale.
- La liste sans critère ne montre que les objets disponibles, du plus récent au plus ancien.
- Les accents ne sont pas ignorés (« velo » ne trouve pas « Vélo »).
- Au plus 50 résultats, avec une mention quand la liste est tronquée.
- Les dates passent à l'annonce par l'adresse. Des dates invalides donnent un formulaire vide, sans message.
- Un jeton absent, expiré ou invalide : la recherche se comporte comme celle d'un visiteur. Pas de renvoi vers la connexion, pas d'exclusion.

**Décisions techniques prises en écrivant le plan** (à valider, détail en fin de réponse) :

- **Aucune migration.** Aucune table, colonne ni contrainte n'est ajoutée. Les règles nouvelles (créneau valide, objet libre, exclusion de ses objets) dépendent de la date du jour, de l'identité ou de l'absence de lignes dans une autre table : une contrainte de base ne peut pas les garantir. Les contraintes existantes `dates_coherentes` et `statut_valide` continuent de protéger les réservations.
- **Identification facultative** : une nouvelle dépendance `get_current_user_optional` dans `app/api/deps.py`, exposée en `CurrentUserOptional = Annotated[User | None, Depends(...)]`. Elle réutilise `oauth2_scheme` (`auto_error=False`) et `decode_access_token`.
  - Pas de jeton : `None`.
  - Jeton illisible, mal signé, expiré ou sans `sub`/`exp`/`iat` : `None`.
  - Utilisateur introuvable : `None`.
  - Elle ne lève jamais d'erreur 401. `get_current_user` et `CurrentUser` ne changent pas.
- **Route** : on garde `GET /items`, sans nouvelle route. Paramètres : `q: str | None`, `date_debut: date | None`, `date_fin: date | None`, et `current_user: CurrentUserOptional`.
  - Les paramètres `skip`, `limit` et `disponible` sont **supprimés**. Le client ne peut plus changer la limite, et les objets indisponibles sont toujours exclus.
  - FastAPI ignore un paramètre inconnu : un ancien appel avec `?limit=…` reçoit donc 200.
- **Réponse** : un nouveau schéma `ItemListeRead { items: list[ItemRead], tronque: bool, limite: int }` dans `app/schemas/item.py`, sur le modèle de `HistoriqueRead`.
  - `ItemRead` ne change pas. Il ne contient aucune information de réservation : un objet est présent ou absent, rien de plus.
- **Limite** : une constante `LIMITE_LISTE_ITEMS = 50` dans `app/services/item.py`. Le repository lit 51 lignes. S'il y en a une 51e, le service renvoie 50 lignes avec `tronque = True`.
- **Tri** : `items.created_at DESC`, puis `items.id DESC` pour départager. Attention pour les tests : `created_at` vient de `now()` côté PostgreSQL, qui renvoie l'heure de **début de transaction**. Tous les objets créés dans un même test ont donc la même date. Les tests fixent `created_at` explicitement, et un test vérifie le départage par `id`.
- **Règle de chevauchement écrite une seule fois** : une fonction `chevauchement_actif(debut, fin)` dans `app/repositories/reservation.py`, là où la règle vit aujourd'hui. Elle renvoie l'expression SQLAlchemy `and_(Reservation.statut == "active", Reservation.date_debut < fin, Reservation.date_fin > debut)`. Elle est utilisée :
  - par `ReservationRepository.find_chevauchements`, qui refuse une réservation ;
  - par `ItemRepository.list`, sous la forme `~exists(select(Reservation.id).where(Reservation.item_id == Item.id, chevauchement_actif(debut, fin)))`.

  Un test paramétré vérifie que la recherche et la réservation donnent la même réponse sur tous les cas limites.
- **Où vivent les règles** : `ItemService.rechercher` décide de tout et le repository ne fait qu'appliquer des paramètres :
  - toujours `available_only=True` ;
  - `creneau=(debut, fin)` seulement si un créneau est saisi ;
  - `exclure_owner_id=current_user.id` seulement si un créneau est saisi **et** que l'utilisateur est identifié.
- **Validation du créneau** : dans `ItemService.rechercher`, comme le demande la fiche (6.1). Le service lève une nouvelle exception métier `CreneauInvalide(DomainError)`, que `app/main.py` traduit en **422** : `{"detail": "<message>"}`. Ordre des contrôles, le premier qui échoue l'emporte :
  1. une seule des deux dates : « Indiquez une date de début et une date de fin. » ;
  2. `date_fin <= date_debut` : « La date de fin doit être après la date de début. » ;
  3. `date_debut < date.today()` : « Le créneau ne peut pas commencer avant aujourd'hui. »

  Une date mal formée (`date_debut=abc`) reste refusée par FastAPI (422, détail en liste).
- **« Aujourd'hui »** : `date.today()` du serveur backend, comme pour la clôture (`pret_commence`).
- **Méthode de service** : `ItemService.list` est renommée `rechercher(*, q, date_debut, date_fin, current_user_id) -> ItemListeRead`. Son seul appelant est le router.
- **Fichiers de tests** : `test_identification_facultative.py`, `test_recherche_liste.py`, `test_recherche_creneau.py`, `test_recherche_identite.py`. Les préfixes `ac_01` à `ac_04` existent déjà pour les features avis et historique : les vérifications ciblent donc les **fichiers**, pas `-k "ac_01"`.
- **Frontend** :
  - Formulaire `GET /items` avec `q`, `date_debut`, `date_fin`, un bouton « Rechercher » et un lien « Effacer » vers `/items`. Les champs date n'ont pas `required` : le mot-clé seul est permis, et c'est le backend qui refuse une date manquante.
  - Le frontend lit les paramètres en `str | None`, les réaffiche tels quels et transmet au backend `None` pour une chaîne vide. Il passe le cookie `access_token` tel quel : avec un jeton expiré, le backend répond 200 comme pour un visiteur, donc aucune redirection.
  - Un 422 affiche `exc.messages()` au-dessus du formulaire, conserve la saisie, n'affiche aucune liste et renvoie le code 422. C'est le même schéma que la page « Mes réservations ».
  - Les liens des résultats portent `?date_debut=…&date_fin=…` seulement quand un créneau a été saisi et accepté.
  - Messages de liste vide :
    - « Aucun objet libre sur ce créneau. » si un créneau est saisi ;
    - sinon « Aucun objet ne correspond à votre recherche. » si un mot-clé est saisi ;
    - sinon « Aucun objet pour le moment. » (existant).
  - Mention de troncature : « Seuls les {{ limite }} objets les plus récents sont affichés. »
  - La colonne « Statut » de la liste est retirée : tous les objets listés sont disponibles.
- **Pré-remplissage de l'annonce** : `GET /items/{id}` (frontend) accepte `date_debut` et `date_fin` en `str | None`. Une fonction locale `_creneau_prerempli` les lit avec `date.fromisoformat`. Elle ne garde le couple que si les deux sont valides et `fin > debut`, sinon elle renvoie `{}`, sans message. Le résultat passe en `valeurs` à `render_item_detail`, qui existe déjà. C'est de l'affichage seulement : le backend revalide à la réservation.
- **Tests frontend** : il n'y a pas de suite de tests frontend, et on n'en crée pas (même décision que pour *historique*). Les parties d'affichage sont vérifiées par des appels `curl` sur le frontend et par la recette manuelle.

## 3. Étapes

Une étape correspond à un commit. Il n'y a ni table ni migration. Les deux prérequis de la fiche (6.1) viennent en premier : l'identification facultative (étape 1), puis l'ordre et la limite de la liste (étape 2).

### Étape 1 : Identification facultative (prérequis)

- **Objectif** : le backend sait reconnaître un utilisateur connecté sans refuser un visiteur, et traite un jeton invalide ou expiré comme une absence de jeton.
- **Fichiers touchés** :
  - `backend/app/api/deps.py`
  - `backend/tests/test_identification_facultative.py` (nouveau)
- **Changements** :
  - `get_current_user_optional(token: Annotated[str | None, Depends(oauth2_scheme)], db: DbSession) -> User | None` :
    - pas de jeton : `None` ;
    - `decode_access_token` lève `jwt.PyJWTError`, `KeyError` ou `ValueError` : `None` ;
    - sinon : `UserRepository(db).get(user_id)`, donc `None` si l'utilisateur n'existe plus.
  - `CurrentUserOptional = Annotated[User | None, Depends(get_current_user_optional)]`.
  - Au passage, nettoyage des imports en double en tête de `deps.py` (`Annotated` est importé deux fois), sans autre changement.
  - Aucune route ne l'utilise encore : comportement de l'API inchangé.
- **Tests à écrire** (appels directs de la fonction, avec la fixture `db`) :
  - `test_identification_sans_jeton_renvoie_none`
  - `test_identification_jeton_valide_renvoie_l_utilisateur` : le jeton d'Alice renvoie Alice.
  - `test_identification_jeton_expire_renvoie_none` : jeton signé avec `settings.jwt_secret` et `exp` passé.
  - `test_identification_jeton_mal_signe_renvoie_none` : `sub` d'Alice, mais signé avec un autre secret. On ne se fait pas passer pour Alice.
  - `test_identification_jeton_illisible_renvoie_none` : `"abc"`.
  - `test_identification_utilisateur_inexistant_renvoie_none` : jeton valide pour un `sub` absent de la base.
- **Critères d'acceptation couverts** : aucun directement. C'est le prérequis de AC-01.5 et AC-01.12 (étape 4).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v tests/test_identification_facultative.py tests/test_security.py tests/test_auth.py
  docker compose run --rm backend pytest
  ```

### Étape 2 : Liste fiable, objets disponibles, plus récents d'abord, 50 au plus (prérequis et US-04)

- **Objectif** : `GET /items` ne renvoie que les objets disponibles, triés par date de publication décroissante, au plus 50, et dit si la liste est tronquée.
- **Fichiers touchés** :
  - `backend/app/schemas/item.py`
  - `backend/app/repositories/item.py`
  - `backend/app/services/item.py`
  - `backend/app/routers/items.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_items.py`
  - `backend/tests/test_autorisations.py`
  - `backend/tests/test_recherche_liste.py` (nouveau)
  - `frontend/app/api_client.py` (adaptation à la nouvelle forme de réponse, pour que l'application reste utilisable)
- **Changements** :
  - Schéma `ItemListeRead { items: list[ItemRead], tronque: bool, limite: int }`.
  - `ItemRepository.list(*, limit: int, search: str | None = None, available_only: bool = False)`. On supprime `skip`, on garde `joinedload(Item.owner)` et le filtre `ilike`, et on ajoute `order_by(Item.created_at.desc(), Item.id.desc())`.
  - `ItemService` :
    - constante `LIMITE_LISTE_ITEMS = 50` ;
    - `list` est remplacée par `rechercher(*, q: str | None = None) -> ItemListeRead`, qui appelle le repository avec `available_only=True` et `limit=LIMITE_LISTE_ITEMS + 1`, puis calcule `tronque` et coupe à 50.
  - Router : `GET /items` avec `response_model=ItemListeRead` et le seul paramètre `q`. `skip`, `limit` et `disponible` sont supprimés.
  - `conftest.py` : nouvelle fixture-fabrique `creer_item(proprietaire, titre, *, disponible=True, publie_le: datetime | None = None)`. Elle écrit directement en base (avec `created_at=publie_le` si fourni), puis appelle `flush`.
  - `test_items.py`, tests adaptés au comportement voulu par la fiche (6.2 : « à relire ») :
    - `test_lister_vide_renvoie_liste_vide` : le corps attendu devient `{"items": [], "tronque": False, "limite": 50}` ;
    - `test_lister_filtre_q_ignorant_la_casse` : lecture de `response.json()["items"]` ;
    - `test_lister_filtre_disponible` : appel **sans** paramètre `disponible`, résultat toujours `["Vélo"]`. Le filtre devient le comportement par défaut ;
    - `test_lister_avec_skip_limit` et `test_lister_parametres_invalides_renvoient_422` testent des paramètres que la fiche fait disparaître. Ils sont remplacés par un test paramétré, `test_lister_skip_et_limit_du_client_sans_effet` : avec `{"skip": 1, "limit": 2}`, `{"limit": 0}`, `{"limit": 500}` ou `{"skip": -1}`, la réponse est 200 avec les 5 objets. Le client ne peut pas changer la limite. **À valider** (voir décision 5).
  - `test_autorisations.py` : `test_lister_items_est_public` lit `response.json()["items"]`. Le test reste parfaitement valable.
  - `frontend/app/api_client.py` : `list_items()` n'envoie plus `limit` et renvoie `self._send("GET", "/items")["items"]`. La page des objets reste identique jusqu'à l'étape 5.
- **Tests à écrire** (`test_recherche_liste.py`) :
  - `test_ac_04_1_liste_sans_critere_disponibles_plus_recents_d_abord` : la tente (indisponible) de Carol, le vélo publié avant la perceuse. Le visiteur obtient `[perceuse, vélo]`, sans la tente.
  - `test_ac_04_2_liste_limitee_aux_50_plus_recents` : 60 objets disponibles avec des `created_at` distincts. Résultat : 50 objets, exactement les 50 plus récents, dans l'ordre, avec `tronque == True` et `limite == 50`.
  - `test_ac_04_2_recherche_limitee_aux_50_plus_recents` : 60 objets dont le titre contient « Outil ». `q=outil` donne 50 objets et `tronque == True`.
  - `test_liste_exactement_50_non_tronquee` : avec 50 objets, `tronque == False`.
  - `test_liste_meme_date_de_publication_departagee_par_id` : deux objets avec le même `created_at`. Le plus grand `id` vient en premier.
  - `test_liste_nombre_de_requetes_constant` : on compte les requêtes SQL (écouteur `before_cursor_execute`, comme dans `test_historique_listes.py`) pour 1 puis 10 objets, chacun avec **son propre** propriétaire. Le nombre est identique.
  - `test_liste_ne_revele_aucune_reservation` : les clés de chaque objet sont exactement `{id, titre, description, tarif_jour, disponible, owner}`, et celles de `owner` exactement `{id, display_name}`.
- **Critères d'acceptation couverts** : la partie données de AC-04.1 et AC-04.2. L'affichage de la mention est fait à l'étape 5.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v tests/test_recherche_liste.py tests/test_items.py tests/test_autorisations.py
  docker compose run --rm backend pytest
  curl -s "http://localhost:8000/items"   # {"items":[...],"tronque":false,"limite":50}
  ```

### Étape 3 : Recherche sur un créneau, règle de chevauchement partagée (US-01, US-02, US-03 côté données)

- **Objectif** : `GET /items?date_debut=…&date_fin=…[&q=…]` ne renvoie que les objets disponibles sans réservation active qui chevauche le créneau, avec la même règle que la réservation. Un créneau incomplet, incohérent ou passé est refusé en 422 avec le message de la fiche.
- **Fichiers touchés** :
  - `backend/app/core/exceptions.py`
  - `backend/app/main.py`
  - `backend/app/repositories/reservation.py`
  - `backend/app/repositories/item.py`
  - `backend/app/services/item.py`
  - `backend/app/routers/items.py`
  - `backend/tests/test_recherche_creneau.py` (nouveau)
- **Changements** :
  - `exceptions.py` : `class CreneauInvalide(DomainError)`, traduite en 422.
  - `main.py` : `CreneauInvalide: 422` dans `STATUS_PAR_EXCEPTION`.
  - `repositories/reservation.py` :
    - fonction de module `chevauchement_actif(debut: date, fin: date)`, l'expression décrite en section 2 ;
    - `find_chevauchements` devient `where(Reservation.item_id == item_id, chevauchement_actif(debut, fin))`. Comportement inchangé.
  - `repositories/item.py` : nouveau paramètre `creneau: tuple[date, date] | None = None`. S'il est fourni, la requête ajoute `~exists(...)` avec `chevauchement_actif`.
  - `services/item.py` : `rechercher(*, q=None, date_debut=None, date_fin=None)`.
    - Il valide le créneau dans l'ordre de la section 2 et lève `CreneauInvalide` avec le message exact de la fiche.
    - Il ne passe `creneau` que si les deux dates sont fournies.
  - Router : paramètres `date_debut: date | None = None` et `date_fin: date | None = None`.
- **Tests à écrire** (`test_recherche_creneau.py`, avec J = `date.today()`, le « 12 » de la fiche) :
  - `test_ac_01_1_objet_reserve_sur_le_creneau_absent` : vélo réservé (actif) de J+1 à J+3, perceuse sans réservation. Une recherche de J à J+2 donne la perceuse, sans le vélo.
  - `test_ac_01_2_jour_de_retour_et_jour_de_depart_ne_bloquent_pas` : vélo réservé de J+1 à J+3. Les recherches de J+3 à J+6, puis de J à J+1, contiennent le vélo.
  - `test_ac_01_3_reservations_annulee_et_terminee_ne_bloquent_pas` : une réservation annulée et une terminée de J+1 à J+3. Le vélo est présent.
  - `test_ac_01_4_objet_indisponible_absent_des_resultats` : tente indisponible sans réservation, recherche de J à J+2, tente absente.
  - `test_ac_01_6_visiteur_cherche_sans_se_connecter` : `client` anonyme, recherche de J à J+2. Réponse 200 et objets libres renvoyés.
  - `test_ac_01_7_tous_reserves_resultat_vide` : tous les objets disponibles sont réservés de J à J+2. On obtient `items == []` et `tronque == False`.
  - `test_ac_01_9_une_seule_date_refusee` : test paramétré (seulement `date_debut`, seulement `date_fin`). Réponse 422, `detail == "Indiquez une date de début et une date de fin."`, et pas de clé `items`.
  - `test_ac_01_10_fin_egale_ou_avant_debut_refusee` : test paramétré (fin = début, fin < début). Réponse 422 avec « La date de fin doit être après la date de début. ».
  - `test_ac_01_11_creneau_commencant_avant_aujourd_hui_refuse` : de J-2 à J+2, réponse 422 avec « Le créneau ne peut pas commencer avant aujourd'hui. ». De J à J+2, réponse 200.
  - `test_ac_02_1_mot_cle_sans_dates_casse_ignoree` : « Vélo de ville » et « Perceuse sans fil ». `q=VÉLO` donne seulement le vélo.
  - `test_ac_02_2_mot_cle_et_creneau_combines` : « Vélo de ville » libre, « Vélo de course » réservé de J+1 à J+3. `q=vélo` de J à J+2 donne seulement « Vélo de ville ».
  - `test_ac_02_3_mot_cle_sans_resultat` : `q=trottinette` donne `items == []`.
  - `test_ac_03_1_reservation_depuis_un_resultat_creee` : Bob cherche de J à J+2, la perceuse est présente. Le `POST /reservations` de Bob sur ces dates renvoie 201, avec `date_debut` et `date_fin` égales au créneau cherché.
  - `test_ac_03_3_reservation_concurrente_refusee` : Bob trouve le vélo libre de J à J+2, Carol le réserve (201), puis le `POST` de Bob renvoie 409 avec `detail == "Ce créneau est déjà réservé"`. Bob n'a aucune réservation sur le vélo (`GET /reservations?item_id=…` avec le client de Bob donne `[]`).
  - `test_recherche_et_reservation_meme_regle_de_chevauchement` : test paramétré sur les créneaux (J, J+1), (J+3, J+6), (J, J+2), (J+2, J+3), (J+1, J+3) et (J, J+10), face à une réservation active de J+1 à J+3. Pour chaque créneau, « présent dans la recherche » équivaut à « `POST /reservations` de Carol accepté (201) ».
  - `test_recherche_date_mal_formee_refusee` : `date_debut=abc&date_fin=…` renvoie 422.
  - `test_service_rechercher_creneau_invalide_leve_creneau_invalide` : le service seul, sans HTTP.
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.4, AC-01.6, la partie données de AC-01.7, AC-01.9 à AC-01.11, AC-02.1 à AC-02.3 (données), AC-03.1 (données) et AC-03.3. L'affichage est fait aux étapes 5 et 6.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v tests/test_recherche_creneau.py tests/test_reservations.py tests/test_services.py
  docker compose run --rm backend pytest
  curl -s "http://localhost:8000/items?date_debut=$(date +%F)&date_fin=$(date -d '+2 day' +%F)"
  curl -s -w "\n%{http_code}\n" "http://localhost:8000/items?date_debut=$(date +%F)"   # 422 « Indiquez une date de début et une date de fin. »
  ```

### Étape 4 : Exclure ses propres objets d'une recherche sur créneau (US-01, AC-01.5 et AC-01.12)

- **Objectif** : un utilisateur identifié par son jeton ne voit plus ses propres objets quand il cherche sur un créneau. Un visiteur, ou un jeton invalide ou expiré, n'exclut rien et ne bloque pas la recherche.
- **Fichiers touchés** :
  - `backend/app/repositories/item.py`
  - `backend/app/services/item.py`
  - `backend/app/routers/items.py`
  - `backend/tests/test_autorisations.py`
  - `backend/tests/test_recherche_identite.py` (nouveau)
- **Changements** :
  - Repository : nouveau paramètre `exclure_owner_id: int | None = None`, qui ajoute `Item.owner_id != exclure_owner_id`.
  - Service : `rechercher(..., current_user_id: int | None = None)` passe `exclure_owner_id=current_user_id` **seulement** si un créneau est saisi.
  - Router : `current_user: CurrentUserOptional`, puis `current_user_id=current_user.id if current_user else None`. Aucun paramètre de requête ne porte l'identité.
  - `test_autorisations.py` : dans la matrice de la docstring, la ligne `GET /items, GET /items/{id}` devient « Publiques ; `GET /items` avec créneau exclut les objets de l'utilisateur identifié par le jeton ».
- **Tests à écrire** (`test_recherche_identite.py`) :
  - `test_ac_01_5_proprietaire_ne_voit_pas_ses_objets_sur_un_creneau` : Alice (propriétaire) cherche de J à J+2. Son vélo est absent, la perceuse de Carol est présente.
  - `test_ac_01_5_visiteur_et_autre_utilisateur_voient_l_objet` : test paramétré sur `client` (anonyme) et `client_bob` (autre utilisateur). Le vélo est présent.
  - `test_ac_01_5_sans_creneau_le_proprietaire_voit_ses_objets` : test paramétré pour Alice, sans critère puis avec `q=vélo`. Le vélo est présent.
  - `test_ac_01_12_jeton_invalide_ou_expire_traite_comme_visiteur` : test paramétré sur trois jetons avec le `sub` d'Alice : expiré, mal signé, illisible. La recherche de J à J+2 renvoie 200, le vélo d'Alice est présent, et la réponse n'est pas un 401.
  - `test_recherche_l_identite_ne_vient_pas_d_un_parametre` : Bob envoie `owner_id=<alice.id>` et `exclure_owner_id=<alice.id>` en paramètres. Le vélo d'Alice reste présent.
  - `test_service_rechercher_exclut_seulement_avec_creneau` : le service seul. `current_user_id` d'Alice sans créneau garde le vélo, avec créneau il l'exclut.
- **Critères d'acceptation couverts** : AC-01.5 (anonyme, propriétaire, autre utilisateur) et AC-01.12.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v tests/test_recherche_identite.py tests/test_recherche_creneau.py tests/test_autorisations.py
  docker compose run --rm backend pytest
  curl -s -H "Authorization: Bearer jeton-invalide" "http://localhost:8000/items?date_debut=$(date +%F)&date_fin=$(date -d '+2 day' +%F)"   # 200, comme un visiteur
  ```

### Étape 5 : Frontend, formulaire de recherche sur la page des objets

- **Objectif** : la page des objets offre la recherche (mot-clé, dates), garde la saisie, affiche les messages d'erreur, d'absence de résultat et de troncature, et ses liens transmettent les dates à l'annonce.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/list.html`
- **Changements** :
  - `ApiClient.list_items(token, q=None, date_debut=None, date_fin=None) -> dict` : `GET /items`. Seuls les paramètres non `None` sont envoyés, et le jeton est passé en paramètre. La méthode renvoie la réponse entière (`items`, `tronque`, `limite`).
  - Route `GET /items` (`list_items_page`), avec `token: Token` et `q`, `date_debut`, `date_fin` en `str | None` :
    - `valeurs = {"q": q or "", "date_debut": date_debut or "", "date_fin": date_fin or ""}` ;
    - elle appelle `list_items` en transmettant `None` pour une chaîne vide ;
    - un 422 rend `list.html` avec `erreurs=exc.messages()`, `valeurs`, `resultat=None` et le code 422 ;
    - les autres erreurs sont relancées vers le gestionnaire global ;
    - sinon, elle rend `list.html` avec `resultat`, `valeurs`, `creneau = bool(date_debut and date_fin)` et `mot_cle = bool(q)`.
  - `list.html` :
    - formulaire `<form method="get" action="/items" class="form-recherche">` avec « Mot-clé » (`name="q"`), « Du » (`type="date" name="date_debut"`) et « Au » (`type="date" name="date_fin"`), chacun avec `value="{{ valeurs.… }}"`, sans `required`, puis un bouton « Rechercher » et un lien « Effacer » vers `/items` ;
    - un bloc `alerte alerte-erreur` qui liste les `erreurs` ;
    - le tableau avec les colonnes Objet et Tarif / jour (la colonne Statut est retirée) ;
    - un lien vers `/items/{{ item.id }}`, suivi de `?{{ {"date_debut": valeurs.date_debut, "date_fin": valeurs.date_fin} | urlencode }}` si `creneau` ;
    - les messages de liste vide de la section 2, et la mention « Seuls les {{ resultat.limite }} objets les plus récents sont affichés. » si `resultat.tronque`.
- **Tests à écrire** : aucun test automatique, faute de suite de tests frontend (même décision que pour *historique*). Les données sont prouvées aux étapes 2 à 4. L'affichage est vérifié par les appels ci-dessous et par la recette manuelle, points 1 à 8.
- **Critères d'acceptation couverts** : l'affichage de AC-01.7, AC-01.8, AC-01.9 (saisie conservée), AC-01.10, AC-01.11, AC-02.3, AC-04.1 et AC-04.2 (mention).
- **Vérification** :

  ```bash
  docker compose up -d --build
  docker compose run --rm backend pytest
  J=$(date +%F); J2=$(date -d '+2 day' +%F); JM2=$(date -d '-2 day' +%F)
  curl -s "http://localhost:8080/items?q=v%C3%A9lo&date_debut=$J&date_fin=$J2" | grep -c "value=\"$J2\""                       # 1 (AC-01.8)
  curl -s "http://localhost:8080/items?date_debut=$J&date_fin=" | grep -c "Indiquez une date de début et une date de fin."     # 1 (AC-01.9)
  curl -s "http://localhost:8080/items?date_debut=$J2&date_fin=$J" | grep -c "La date de fin doit être après la date de début." # 1 (AC-01.10)
  curl -s "http://localhost:8080/items?date_debut=$JM2&date_fin=$J2" | grep -c "avant aujourd"                                 # 1 (AC-01.11)
  curl -s "http://localhost:8080/items?q=trottinette" | grep -c "Aucun objet ne correspond à votre recherche."                 # 1 (AC-02.3)
  ```

### Étape 6 : Frontend, annonce pré-remplie depuis un résultat

- **Objectif** : ouverte depuis un résultat, l'annonce pré-remplit le formulaire de réservation avec les dates de la recherche. Des dates invalides dans l'adresse donnent un formulaire vide, sans message.
- **Fichiers touchés** :
  - `frontend/app/routers/items.py`
- **Changements** :
  - `_creneau_prerempli(date_debut: str | None, date_fin: str | None) -> dict` :
    - `date.fromisoformat` sur les deux dates, dans un `try` qui attrape `TypeError` et `ValueError` ;
    - elle renvoie `{"date_debut": d, "date_fin": f}` si `f > d`, sinon `{}`.
  - `item_detail_page(request, item_id, token, message=None, date_debut: str | None = None, date_fin: str | None = None)` passe `valeurs=_creneau_prerempli(date_debut, date_fin)` à `render_item_detail`.
  - `detail.html` ne change pas : il affiche déjà `valeurs.get('date_debut', '')`. Le `POST /items/{id}/reservations` existant crée la réservation et affiche « Ce créneau est déjà réservé » en cas de 409 (AC-03.3).
- **Tests à écrire** : aucun test automatique (pas de suite frontend). Les données sont prouvées par `test_ac_03_1_reservation_depuis_un_resultat_creee` et `test_ac_03_3_reservation_concurrente_refusee` (étape 3). L'affichage est vérifié par les appels ci-dessous et par la recette manuelle, points 9 à 11.
- **Critères d'acceptation couverts** : l'affichage de AC-03.1, AC-03.2 et AC-03.3.
- **Vérification** :

  ```bash
  docker compose up -d --build
  docker compose run --rm backend pytest
  J=$(date +%F); J2=$(date -d '+2 day' +%F)
  curl -s "http://localhost:8080/items/1?date_debut=$J&date_fin=$J2" | grep -c "name=\"date_debut\" required value=\"$J\""      # 1 (AC-03.1)
  curl -s "http://localhost:8080/items/1?date_debut=2027-02-30&date_fin=2027-03-02" | grep -c 'name="date_debut" required value=""'  # 1 (AC-03.2)
  curl -s "http://localhost:8080/items/1?date_debut=$J2&date_fin=$J" | grep -c 'name="date_fin" required value=""'               # 1 (AC-03.2)
  curl -s -o /dev/null -w "%{http_code}\n" "http://localhost:8080/items/1?date_debut=abc"                                      # 200, sans message
  ```

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_objet_reserve_sur_le_creneau_absent` | 3 |
| AC-01.2 | `test_ac_01_2_jour_de_retour_et_jour_de_depart_ne_bloquent_pas` | 3 |
| AC-01.3 | `test_ac_01_3_reservations_annulee_et_terminee_ne_bloquent_pas` | 3 |
| AC-01.4 | `test_ac_01_4_objet_indisponible_absent_des_resultats` | 3 |
| AC-01.5 | `test_ac_01_5_proprietaire_ne_voit_pas_ses_objets_sur_un_creneau`, `test_ac_01_5_visiteur_et_autre_utilisateur_voient_l_objet`, `test_ac_01_5_sans_creneau_le_proprietaire_voit_ses_objets` | 4 |
| AC-01.6 | `test_ac_01_6_visiteur_cherche_sans_se_connecter` | 3 |
| AC-01.7 | `test_ac_01_7_tous_reserves_resultat_vide` (message : recette point 4) | 3 (affichage : 5) |
| AC-01.8 | Appel `curl` de l'étape 5 et recette point 3 (pas de suite de tests frontend) | 5 |
| AC-01.9 | `test_ac_01_9_une_seule_date_refusee` (saisie conservée : `curl` de l'étape 5 et recette point 5) | 3 (affichage : 5) |
| AC-01.10 | `test_ac_01_10_fin_egale_ou_avant_debut_refusee` | 3 (affichage : 5) |
| AC-01.11 | `test_ac_01_11_creneau_commencant_avant_aujourd_hui_refuse` | 3 (affichage : 5) |
| AC-01.12 | `test_ac_01_12_jeton_invalide_ou_expire_traite_comme_visiteur` (pas de redirection : recette point 8) | 4 |
| AC-02.1 | `test_ac_02_1_mot_cle_sans_dates_casse_ignoree` | 3 |
| AC-02.2 | `test_ac_02_2_mot_cle_et_creneau_combines` | 3 |
| AC-02.3 | `test_ac_02_3_mot_cle_sans_resultat` (message : `curl` de l'étape 5) | 3 (affichage : 5) |
| AC-03.1 | `test_ac_03_1_reservation_depuis_un_resultat_creee` (pré-remplissage : `curl` de l'étape 6 et recette point 9) | 3 (affichage : 6) |
| AC-03.2 | Appels `curl` de l'étape 6 et recette point 10 (pas de suite de tests frontend) | 6 |
| AC-03.3 | `test_ac_03_3_reservation_concurrente_refusee` | 3 (affichage : 6) |
| AC-04.1 | `test_ac_04_1_liste_sans_critere_disponibles_plus_recents_d_abord` | 2 (affichage : 5) |
| AC-04.2 | `test_ac_04_2_liste_limitee_aux_50_plus_recents`, `test_ac_04_2_recherche_limitee_aux_50_plus_recents` (mention : recette point 7) | 2 (mention : 5) |

## 5. Migration et retour arrière

- **Migration** : aucune. Aucune table, colonne ni contrainte n'est ajoutée, et aucune migration existante n'est touchée. Il n'y a donc pas de `downgrade` à écrire. L'index existant sur `reservations.item_id` sert le `NOT EXISTS`.
- **Données existantes** : aucune reprise. Changement visible dès l'étape 2 : la liste sans critère ne montre plus les objets indisponibles. Ils restent accessibles par leur adresse `/items/{id}` (voir la question 2).
- **Contrat d'API** : `GET /items` renvoie désormais un objet (`items`, `tronque`, `limite`) et non plus une liste. `skip`, `limit` et `disponible` sont ignorés. Le seul client connu, le frontend, est adapté dans le même commit (étape 2).
- **Annuler la feature après livraison** : revenir sur les commits des étapes 6, 5, 4, 3, 2, puis 1, dans cet ordre. Aucune action en base n'est nécessaire. Revenir sur l'étape 2 revient aussi sur l'adaptation d'`api_client.list_items`, qui est dans le même commit : l'application reste cohérente. Si seule l'exclusion de ses propres objets pose problème, revenir sur la seule étape 4.

## 6. Recette manuelle

Préparation : trois comptes, Alice, Bob et Carol, dans trois fenêtres de navigation, plus une fenêtre privée sans compte. Alice crée « Vélo de ville ». Carol crée « Perceuse sans fil », puis « Tente », qu'elle passe en indisponible. Bob réserve le vélo de demain (J+1) à J+3.

1. Le visiteur ouvre « Objets » : il voit la perceuse puis le vélo (le plus récent d'abord), sans la tente. Il n'y a pas de colonne « Statut » (AC-04.1).
2. Le visiteur cherche d'aujourd'hui (J) à J+2 : la perceuse est présente, le vélo absent. Pas de demande de connexion (AC-01.1, AC-01.6). De J+3 à J+6, puis de J à J+1 : le vélo est présent (AC-01.2).
3. Bob cherche « vélo » de J à J+2. Après l'affichage, le mot-clé et les deux dates sont toujours dans le formulaire (AC-01.8, AC-02.2).
4. Carol réserve la perceuse de J à J+2. Le visiteur relance la recherche de J à J+2 : « Aucun objet libre sur ce créneau. » (AC-01.7). Annuler ensuite la réservation de Carol.
5. Bob ne remplit que « Du » : « Indiquez une date de début et une date de fin. », et la date saisie reste. Avec « Au » avant ou égal à « Du » : « La date de fin doit être après la date de début. ». Avec « Du » avant-hier : « Le créneau ne peut pas commencer avant aujourd'hui. ». Une recherche à partir d'aujourd'hui passe (AC-01.9 à AC-01.11).
6. Bob cherche « TROTTINETTE » : « Aucun objet ne correspond à votre recherche. ». Avec « VÉLO » sans dates, seul le vélo est présent (AC-02.1, AC-02.3).
7. (Facultatif, la préparation demande 51 objets, sinon c'est couvert par les tests de l'étape 2.) Au-delà de 50 objets : « Seuls les 50 objets les plus récents sont affichés. » (AC-04.2).
8. Alice cherche de J à J+2 : son vélo est absent. Sans critère, ou avec « vélo » seul, il est présent. Alice remplace la valeur du cookie `access_token` par une valeur invalide (outils du navigateur), puis relance la recherche : pas de renvoi vers la connexion, et son vélo est présent (AC-01.5, AC-01.12).
9. Bob cherche de J à J+2 et ouvre la perceuse depuis les résultats : l'adresse contient les dates et le formulaire « Réserver » est pré-rempli. Un clic sur « Réserver » donne « Réservation enregistrée. » avec les bonnes dates (AC-03.1).
10. Bob modifie l'adresse en `?date_debut=2027-02-30&date_fin=2027-03-02`, puis avec la fin avant le début : le formulaire est vide, sans message d'erreur (AC-03.2).
11. Bob ouvre le vélo depuis une recherche où il était libre. Dans une autre fenêtre, Carol réserve le vélo sur les mêmes dates. Bob clique sur « Réserver » : « Ce créneau est déjà réservé », et « Vos réservations » ne montre aucune réservation de Bob sur ces dates (AC-03.3).

---

## Décisions techniques prises par le planificateur (à valider)

1. **Aucune migration, aucune nouvelle contrainte.** Les règles nouvelles dépendent de la date du jour, de l'identité ou de l'absence de lignes : une contrainte de base ne peut pas les garantir.
2. **Identification facultative** : nouvelle dépendance `get_current_user_optional` / `CurrentUserOptional` dans `app/api/deps.py`. Elle renvoie `None` pour un jeton absent, illisible, mal signé ou expiré, ou pour un utilisateur introuvable, et ne lève jamais de 401. Elle fait l'objet d'une étape à part (étape 1). Je nettoie aussi les imports en double de `deps.py`.
3. **Pas de nouvelle route** : `GET /items` accepte `q`, `date_debut`, `date_fin`, et l'identité facultative.
4. **Nouvelle forme de réponse** de `GET /items` : `ItemListeRead { items, tronque, limite }`, sur le modèle de `HistoriqueRead`. C'est un changement de contrat : `api_client.list_items` est adapté dans le même commit (étape 2) pour que le frontend reste utilisable. C'est la seule modification frontend en dehors des étapes 5 et 6.
5. **Suppression de `skip`, `limit` et `disponible`** sur `GET /items`. La limite est fixe (50) et les objets indisponibles sont toujours exclus. Conséquence sur les tests existants, à valider explicitement :
   - `test_lister_avec_skip_limit` et `test_lister_parametres_invalides_renvoient_422` sont **remplacés** par `test_lister_skip_et_limit_du_client_sans_effet` ;
   - `test_lister_vide_renvoie_liste_vide`, `test_lister_filtre_q_ignorant_la_casse`, `test_lister_filtre_disponible` et `test_autorisations.py::test_lister_items_est_public` sont **adaptés** à la nouvelle forme de réponse.

   Ce n'est pas pour faire passer la suite : c'est le comportement que la fiche fait disparaître (6.2).
6. **Limite** : constante `LIMITE_LISTE_ITEMS = 50` dans `ItemService`. Le repository lit 51 lignes pour calculer `tronque`.
7. **Tri** : `created_at DESC, id DESC`. Les tests fixent `created_at` à la main, car `now()` renvoie l'heure de début de transaction. Nouvelle fixture-fabrique `creer_item` dans `conftest.py`.
8. **Règle de chevauchement unique** : fonction `chevauchement_actif(debut, fin)` dans `app/repositories/reservation.py`, utilisée par `find_chevauchements` et par la recherche (`NOT EXISTS`). Un test paramétré compare recherche et réservation sur 6 créneaux limites.
9. **Règles dans le service** : `ItemService.rechercher` (renommage de `ItemService.list`) décide du filtre « disponible », du créneau et de l'exclusion du propriétaire. Le repository applique seulement des paramètres (`available_only`, `creneau`, `exclure_owner_id`).
10. **Validation du créneau dans le service**, avec une nouvelle exception `CreneauInvalide`, traduite en **422** dans `app/main.py`. Le corps `{"detail": "<message>"}` porte le message exact de la fiche. Ordre des contrôles : incomplet, puis incohérent, puis passé. Une date mal formée reste un 422 FastAPI.
11. **« Aujourd'hui »** = `date.today()` du serveur backend, comme pour la clôture.
12. **Noms des fichiers de tests** : `test_identification_facultative.py`, `test_recherche_liste.py`, `test_recherche_creneau.py`, `test_recherche_identite.py`. Les vérifications ciblent les fichiers, parce que les préfixes `ac_0x` existent déjà dans les features avis et historique.
13. **Frontend, page des objets** :
    - formulaire GET (`q`, `date_debut`, `date_fin`), champs date sans `required`, lien « Effacer » ;
    - paramètres lus en `str` et réaffichés tels quels ;
    - 422 affiché avec `exc.messages()`, sans liste, code 422 ;
    - liens vers l'annonce avec les dates seulement si le créneau a été accepté ;
    - colonne « Statut » retirée ;
    - texte de troncature « Seuls les 50 objets les plus récents sont affichés. ».
14. **Frontend, annonce** : `_creneau_prerempli` dans `frontend/app/routers/items.py`. Il vérifie seulement le format ISO et `fin > debut`. Des dates passées mais cohérentes sont pré-remplies, puisque la réservation les accepte (voir la question 6). `detail.html` ne change pas.
15. **Pas de tests frontend automatiques** (même décision que pour *historique*). Les parties d'affichage sont vérifiées par des appels `curl` sur le frontend, inscrits dans les étapes 5 et 6, et par la recette manuelle. AC-01.8 et AC-03.2, purement frontend, n'ont donc pas de test `test_ac_…`.
16. **Tests de sécurité en plus des critères** :
    - identité impossible à passer en paramètre (`owner_id`, `exclure_owner_id` ignorés) ;
    - jeton mal signé avec le `sub` d'Alice traité comme un visiteur ;
    - réponse sans aucune information de réservation (clés de `ItemRead` vérifiées) ;
    - nombre de requêtes SQL constant (pas de N+1, chaque objet avec son propre propriétaire).

## Questions sur la fiche

1. **Mot-clé et créneau sans résultat** : AC-01.7 donne « Aucun objet libre sur ce créneau. » et AC-02.3 « Aucun objet ne correspond à votre recherche. ». Lequel s'affiche quand les deux sont saisis et que rien ne correspond ? Je propose le message du créneau, sans l'avoir retenu en silence : la règle de priorité est à valider.
2. **Objets indisponibles introuvables pour leur propriétaire** : 6.2 dit qu'« un propriétaire les retrouve depuis leur annonce ». Mais aucune page ne liste « mes objets », et la liste des objets ne les montre plus : une fois un objet passé en indisponible, son propriétaire n'y accède plus que s'il connaît l'adresse, ou depuis « Mes réservations » si l'objet a déjà été réservé. Il ne peut donc plus le repasser en disponible depuis l'interface. Est-ce accepté pour le MVP (une page « mes objets » irait au backlog), ou faut-il garder les objets indisponibles de l'utilisateur connecté dans la liste sans critère ?
3. **Texte exact de la mention de troncature** : AC-04.2 n'en donne pas. Je propose « Seuls les 50 objets les plus récents sont affichés. ».
4. **Plusieurs erreurs à la fois** (par exemple un début passé et une fin avant le début) : un seul message est attendu ? Je propose l'ordre incomplet, puis incohérent, puis passé, avec un seul message.
5. **Date mal formée tapée dans l'adresse de la recherche** (`/items?date_debut=abc&date_fin=…`) : la fiche ne prévoit rien pour la recherche (AC-03.2 ne vise que l'annonce). Par défaut, le backend répond 422 et le frontend affiche le message technique de validation, en anglais. Faut-il un message en français (par exemple « Indiquez une date de début et une date de fin. »), ou ce cas, qui ne peut pas venir du formulaire, peut-il rester tel quel ?
6. **Pré-remplissage avec des dates passées mais cohérentes** dans l'adresse de l'annonce : AC-03.2 ne cite que « date inexistante, fin avant début ». Je pré-remplis ces dates, puisque la réservation accepte un créneau passé (incohérence notée en backlog). Faut-il plutôt laisser le formulaire vide ?
7. **Critères purement frontend sans test automatique** (AC-01.8, AC-03.2, et les messages de AC-01.7, AC-01.9 à AC-01.11, AC-02.3, AC-04.2) : la décision prise pour *historique* (pas de suite de tests frontend, vérification par recette et `curl`) s'applique-t-elle aussi à cette feature ? La règle « un critère = un test `test_ac_…` » n'est alors pas tenue pour AC-01.8 et AC-03.2.