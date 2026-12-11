# Plan d'implémentation : Historique, mes prêts et mes emprunts

> Le plan part d'une fiche **validée** et ne couvre que le MVP. Chaque étape peut être
> implémentée, testée et relue seule, et laisse l'application dans un état qui marche.

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé (2026-12-11)
**Trace** : réponse brute du planificateur et arbitrages dans [traces/](traces/)

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (voir mes emprunts), US-02 (voir mes prêts), US-03 (protéger la confidentialité des réservations), US-04 (filtrer mon historique, limité aux 50 plus récentes).
- Hors plan, renvoyé à une itération suivante : la pagination, les actions depuis l'historique et la recherche dans l'historique (V2). L'export, les statistiques, les notifications et l'affichage des créneaux occupés à un tiers (backlog). Tout le reste du « Hors périmètre » de la fiche.

## 2. Décisions retenues

**Reprises de la fiche (sections 7 et 9)** :
- Deux listes distinctes, « Mes emprunts » et « Mes prêts ».
- La page est en lecture seule. Chaque ligne renvoie vers l'annonce.
- Tri de la plus récente à la plus ancienne selon la date de début, avec un filtre Toutes / Actives / Terminées / Annulées.
- Un tiers qui demande la réservation d'un autre reçoit un refus explicite (403).
- Un tiers ne voit aucune réservation sur l'annonce d'un objet.
- Deux indicateurs, « à clôturer » et « avis à laisser », calculés à la lecture.
- Au plus 50 lignes par liste.
- L'autre partie est désignée par son `display_name`, jamais par son e-mail.
- Le retour après connexion passe par le mécanisme `suivant` déjà en place.

**Décisions techniques prises en écrivant le plan** (proposées par le planificateur, validées le 2026-12-11) :

- **Aucune migration** : la fiche le confirme. Les index sur `reservations.borrower_id`, `reservations.item_id` et `items.owner_id` existent déjà. La visibilité est une règle d'autorisation : la base ne peut pas la garantir.
- **Route de l'historique** : `GET /reservations/historique?statut=<active|terminee|annulee>`. Elle est déclarée **avant** `GET /reservations/{reservation_id}` dans le router. Sinon, `historique` serait lu comme un identifiant et la route renverrait 422. Elle hérite du `Depends(get_current_user)` du router.
- **Réponse de l'historique** : un objet `HistoriqueRead` qui contient :
  - `emprunts: list[EmpruntRead]` et `prets: list[PretRead]` ;
  - `emprunts_tronques: bool` et `prets_tronques: bool` ;
  - `limite: int` (50).

  Les deux schémas de ligne sont distincts, pour que chaque rôle ne porte que son indicateur et son autre partie :
  - `EmpruntRead` : `id`, `item {id, titre}`, `date_debut`, `date_fin`, `statut`, `preteur {id, display_name}`, `avis_a_laisser` ;
  - `PretRead` : `id`, `item {id, titre}`, `date_debut`, `date_fin`, `statut`, `emprunteur {id, display_name}`, `a_cloturer`.
- **Limite de 50** : une constante `LIMITE_HISTORIQUE = 50` dans le service. Le repository lit 51 lignes : s'il y en a une 51e, la liste est tronquée, et le service renvoie 50 lignes avec `*_tronques = True`. Le client ne peut pas changer la limite (aucun paramètre `limit`).
- **Filtre** : un type `StatutReservation = Literal["active", "terminee", "annulee"]` dans `app/schemas/reservation.py`. Une valeur inconnue donne un 422 (validation FastAPI) avant tout accès aux données. Le frontend traduit ce 422 en « Filtre inconnu ».
- **Tri** : `date_debut DESC`, puis `id DESC` pour départager deux réservations qui commencent le même jour (ordre stable).
- **Indicateurs** :
  - `a_cloturer` = statut `active` et `date_debut <= date.today()`. Cette règle est extraite dans une fonction du service, `pret_commence(reservation, aujourd_hui)`, que `cloturer` utilise aussi : la règle est la même que celle de la clôture, comme l'exige la fiche.
  - `avis_a_laisser` = statut `terminee` et `reservation.avis is None`.
- **Visibilité** :
  - La règle est dans `ReservationService`. Le repository expose seulement une requête paramétrée, `list_concernant(user_id, …)` : les réservations où l'utilisateur est l'emprunteur ou le propriétaire de l'objet.
  - L'ancienne méthode `ReservationRepository.list`, qui lit sans filtre, est **supprimée**, pour qu'aucun appel futur ne rouvre la fuite.
  - Nouvelle méthode `ReservationService.consulter(reservation_id, *, current_user_id)`. Elle renvoie 404 si la réservation n'existe pas (comme aujourd'hui), puis `AccesRefuse("Vous n'avez pas accès à cette réservation")`.
  - `get_or_404` reste une méthode interne, utilisée par `cancel` et `cloturer`.
- **Codes** :
  - 401 : anonyme (inchangé) ;
  - 403 : `AccesRefuse`, un tiers consulte une réservation ;
  - 404 : réservation inexistante ;
  - 422 : statut de filtre inconnu.

  Aucune nouvelle exception métier : `app/main.py` ne change pas.
- **Requêtes en cascade (N+1)** : `list_emprunts`, `list_prets` et `list_concernant` chargent d'emblée les liens dont la réponse a besoin, avec `joinedload(Reservation.item).joinedload(Item.owner)`, `joinedload(Reservation.borrower)` et `joinedload(Reservation.avis)`. Un test vérifie que le nombre de requêtes ne dépend pas du nombre de lignes.
- **Frontend** :
  - Nouvelle page `GET /mes-reservations?statut=…` dans `frontend/app/routers/reservations.py` (aucun changement dans `main.py`).
  - Le visiteur anonyme n'est **pas** filtré par le frontend. La page appelle le backend sans jeton, le backend répond 401, et le gestionnaire global existant redirige vers `/connexion?suivant=/mes-reservations`. Le frontend ne décide donc rien.
  - Le filtre est fait de quatre **liens** GET (et non d'un formulaire avec une option vide). Le filtre actif est affiché sans lien, avec `aria-current="page"`.
- **Noms des fichiers de tests** : `test_historique_*.py`. Les numéros `ac_01` à `ac_03` existent déjà pour la feature avis (`test_ac_01_cloture.py`…). Les noms de fonctions restent conformes à la convention (`test_ac_<story>_<critère>_…`), et les vérifications ciblent les **fichiers** plutôt que `-k "ac_01"`, qui sélectionnerait aussi les tests de la feature avis.

**Réponses aux questions du planificateur sur la fiche** (2026-12-11) :

- **Tests du frontend** : le frontend n'a pas de suite de tests ; on n'en crée pas dans cette
  feature (hors périmètre de la fiche). Les parties d'affichage, dont AC-01.6, sont couvertes
  par la recette manuelle (section 6), comme pour la feature *avis*.
- **Mention de la limite de 50** : affichée seulement sous une liste tronquée.
- **Liste vide avec un filtre actif** : « Aucune réservation avec ce statut. » prime sur les
  messages de liste vide sans filtre.
- **Annonce vue par un non-propriétaire connecté** : titre « Vos réservations », texte de liste
  vide « Vous n'avez aucune réservation sur cet objet. ».
- **Filtre vide** (`?statut=`) : traité comme un filtre inconnu. Les quatre liens de filtre
  restent affichés sur la page « Filtre inconnu ».
- **Identifiant de l'autre partie** : renvoyé avec son `display_name` (`OwnerRead`), comme pour
  le propriétaire d'une annonce ; jamais l'e-mail.

## 3. Étapes

Une étape correspond à un commit. La fiche ne signale aucun prérequis bloquant (section 6.1). Il n'y a ni table ni migration : on commence par les services et l'API, puis on termine par le frontend.

### Étape 1 : Fermer toutes les lectures de réservations (confidentialité)

- **Objectif** : `GET /reservations/{id}` et `GET /reservations`, avec ou sans `item_id`, ne donnent plus que les réservations dont l'utilisateur est l'emprunteur ou le propriétaire de l'objet.
- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_autorisations.py`
  - `backend/tests/test_historique_confidentialite.py` (nouveau)
- **Changements** :
  - `ReservationRepository` :
    - suppression de `list(skip, limit, item_id)` ;
    - ajout de `list_concernant(user_id, *, skip, limit, item_id=None)`. La requête fait une jointure sur `Item`, filtre avec `or_(Reservation.borrower_id == user_id, Item.owner_id == user_id)`, garde le filtre facultatif sur `item_id`, trie par `order_by(Reservation.id)` (ordre actuel conservé) et charge d'emblée `joinedload(Reservation.avis)`.
  - `ReservationService` :
    - `list(*, current_user_id, skip, limit, item_id)` appelle `list_concernant` ;
    - nouvelle méthode `consulter(reservation_id, *, current_user_id)` : elle appelle `get_or_404`, puis lève `AccesRefuse("Vous n'avez pas accès à cette réservation")` si `current_user_id` n'est ni `borrower_id` ni `item.owner_id`.
  - Router :
    - `list_reservations` et `get_reservation` prennent `current_user: CurrentUser` et transmettent `current_user.id` ;
    - `get_reservation` appelle `consulter`.
  - `conftest.py` : nouvelle fixture `item_perceuse` (objet de Carol, créé en base comme `item_velo`).
  - `test_autorisations.py` :
    - la ligne `GET /reservations, GET /reservations/1` de la matrice en docstring devient « Emprunteur ou propriétaire de l'item (liste : filtrée sur ces deux rôles) » ;
    - le test existant `test_utilisateur_connecte_peut_consulter_une_reservation` (Alice, Bob) reste valable et n'est **pas** modifié.
- **Tests à écrire** (dans `test_historique_confidentialite.py`) :
  - `test_ac_03_1_tiers_ne_peut_pas_consulter_reservation` : Carol fait un GET sur la réservation de Bob. Réponse 403, `detail == "Vous n'avez pas accès à cette réservation"`, et le corps ne contient ni `date_debut`, ni `item_id`, ni `statut`.
  - `test_ac_03_2_emprunteur_et_proprietaire_consultent_reservation` : test paramétré pour `client_bob` et `client_alice`. Réponse 200, avec le bon `id`.
  - `test_ac_03_3_liste_limitee_aux_reservations_concernees` : Bob et Carol réservent chacun le vélo d'Alice, et Bob réserve aussi la perceuse de Carol. Le test est paramétré sur trois identités (Alice, Bob, Carol) et deux requêtes (sans paramètre, avec `item_id=velo`). Les identifiants renvoyés doivent être exactement les réservations dont l'identité est l'emprunteur ou le propriétaire de l'objet.
  - `test_ac_03_4_proprietaire_voit_toutes_les_reservations_de_son_annonce` : Alice fait `GET /reservations?item_id=velo` et reçoit les deux réservations.
  - `test_ac_03_5_emprunteur_ne_voit_que_sa_reservation_sur_l_annonce` : Bob fait le même appel et ne reçoit que sa propre réservation.
  - `test_ac_03_6_tiers_ne_voit_aucune_reservation_sur_l_annonce` : seul Bob a réservé le vélo, Carol fait l'appel et reçoit `[]`.
  - `test_ac_03_7_anonyme_ne_peut_ni_consulter_ni_lister` : test paramétré sur `/reservations`, `/reservations?item_id=…` et `/reservations/{id}`. Réponse 401 avec `WWW-Authenticate: Bearer`, sans aucune donnée de réservation.
  - `test_service_consulter_par_un_tiers_leve_acces_refuse` : appel du service seul, sans HTTP.
- **Critères d'acceptation couverts** : AC-03.1 à AC-03.7. Les parties « affichage sur l'annonce » de AC-03.4 à AC-03.6 sont terminées à l'étape 3.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v tests/test_historique_confidentialite.py tests/test_autorisations.py
  docker compose run --rm backend pytest
  ```

### Étape 2 : Lecture « historique » enrichie, filtrable et limitée

- **Objectif** : `GET /reservations/historique` renvoie les emprunts et les prêts de l'utilisateur connecté. Chaque ligne porte le titre de l'objet, le nom de l'autre partie et son indicateur. La lecture se filtre par statut et s'arrête aux 50 plus récentes de chaque liste.
- **Fichiers touchés** :
  - `backend/app/schemas/item.py`
  - `backend/app/schemas/reservation.py`
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_historique_listes.py` (nouveau)
  - `backend/tests/test_historique_filtre.py` (nouveau)
- **Changements** :
  - Schémas :
    - `ItemResumeRead` (`id`, `titre`) dans `schemas/item.py` ;
    - dans `schemas/reservation.py` : `StatutReservation` (type `Literal`), `EmpruntRead`, `PretRead` et `HistoriqueRead` (champs décrits en section 2). Les personnes passent par `OwnerRead` (`id`, `display_name`) : aucun e-mail.
  - `ReservationRepository` :
    - `list_emprunts(borrower_id, *, statut, limit)` ;
    - `list_prets(owner_id, *, statut, limit)`, avec une jointure sur `Item` et le filtre `Item.owner_id == owner_id` ;
    - les deux méthodes filtrent sur `statut` s'il est fourni, trient par `date_debut DESC, id DESC`, appliquent `limit` et chargent d'emblée l'objet, le propriétaire, l'emprunteur et l'avis (voir section 2).
  - `ReservationService` :
    - constante `LIMITE_HISTORIQUE = 50` ;
    - fonction `pret_commence(reservation, aujourd_hui)`, reprise dans `cloturer` sans changer son comportement ;
    - `historique(*, current_user_id, statut=None) -> HistoriqueRead` : lit 51 lignes de chaque côté, calcule `*_tronques`, coupe à 50, calcule `a_cloturer` et `avis_a_laisser` avec `date.today()`.
  - Router : `GET /reservations/historique`, `response_model=HistoriqueRead`, paramètre `statut: StatutReservation | None = Query(default=None)`, `current_user: CurrentUser`. La route est déclarée **avant** `/{reservation_id}`.
  - `conftest.py` : nouvelle fixture-fabrique `creer_reservation(item, emprunteur, debut, fin, statut="active", avec_avis=False)`. Elle écrit directement en base, crée un `Avis` (note 4) si `avec_avis` vaut vrai, et appelle `flush`.
- **Tests à écrire** :
  - Dans `test_historique_listes.py` (US-01, US-02) :
    - `test_ac_01_1_emprunts_avec_objet_dates_statut_preteur` : Bob a réservé le vélo et la perceuse. On obtient deux emprunts, avec `item.id`, `item.titre`, les dates, le statut, et `preteur.display_name` égal à « Alice » ou « Carol ». Aucune chaîne `@esiee.fr` dans la réponse.
    - `test_ac_01_2_emprunts_tous_statuts_du_plus_recent_au_plus_ancien` : une réservation active, une terminée et une annulée. Les trois sont présentes, triées par `date_debut` décroissante.
    - `test_ac_01_3_seul_emprunt_termine_sans_avis_signale` : un emprunt terminé sans avis, un terminé avec avis, un actif. Seul le premier a `avis_a_laisser == True`.
    - `test_ac_01_4_reservation_d_autrui_absente_et_emprunts_vides` : Carol a réservé le vélo, Bob n'a rien réservé. Pour Bob, `emprunts == []`, et l'`id` de la réservation de Carol n'apparaît nulle part dans la réponse.
    - `test_ac_01_5_anonyme_n_a_pas_d_historique` : réponse 401 avec `WWW-Authenticate: Bearer`. C'est ce 401 qui déclenche la redirection du frontend.
    - `test_ac_02_1_prets_avec_objet_dates_statut_emprunteur` : Bob et Carol ont réservé le vélo. Pour Alice, deux prêts, avec `emprunteur.display_name` égal à « Bob » ou « Carol ».
    - `test_ac_02_2_prets_tous_statuts_du_plus_recent_au_plus_ancien`.
    - `test_ac_02_3_seul_pret_actif_commence_a_cloturer` : prêt actif commencé aujourd'hui, actif commencé hier, actif futur, terminé passé. `a_cloturer` vaut vrai pour les deux premiers seulement.
    - `test_ac_02_4_reservation_sur_objet_d_autrui_absente_des_prets` : Bob a réservé la perceuse de Carol. Les `prets` d'Alice ne la contiennent pas.
    - `test_ac_02_5_prets_vides` : on obtient `prets == []` pour un utilisateur dont personne n'a réservé les objets.
    - `test_historique_nombre_de_requetes_constant` : on compte les requêtes SQL (écouteur `before_cursor_execute` sur la connexion de test) pour 1 puis 10 réservations. Le nombre doit être identique.
  - Dans `test_historique_filtre.py` (US-04) :
    - `test_ac_04_1_sans_filtre_tous_les_statuts` : sans paramètre, les trois statuts sont présents.
    - `test_ac_04_2_filtre_terminees_dans_les_deux_listes` : Bob a des emprunts et des prêts dans les trois statuts. Avec `statut=terminee`, il ne reste que des réservations terminées, dans les deux listes, toujours triées.
    - `test_ac_04_3_filtre_sans_resultat_listes_vides` : avec `statut=annulee` et aucune réservation annulée, on obtient `emprunts == []` et `prets == []`.
    - `test_ac_04_4_limite_aux_50_plus_recentes` : avec 60 emprunts, on obtient 50 lignes, les plus récentes, avec `emprunts_tronques == True` et `prets_tronques == False`.
    - `test_ac_04_4_limite_appliquee_aux_prets_et_apres_filtre` : avec 60 prêts dont 55 terminés, le filtre `terminee` renvoie 50 lignes, les 50 plus récentes des terminés, avec `prets_tronques == True`. Avec exactement 50 lignes, `*_tronques == False`.
    - `test_ac_04_5_statut_inconnu_refuse` : avec `statut=inexistant`, réponse 422. Le corps ne contient ni `emprunts`, ni `prets`, ni identifiant de réservation.
- **Critères d'acceptation couverts** : la partie données de AC-01.1 à AC-01.5, de AC-02.1 à AC-02.5 et de AC-04.1 à AC-04.5. L'affichage est fait à l'étape 4.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v tests/test_historique_listes.py tests/test_historique_filtre.py tests/test_ac_01_cloture.py
  docker compose run --rm backend pytest
  curl -H "Authorization: Bearer <jeton>" "http://localhost:8000/reservations/historique?statut=terminee"
  ```

  `test_ac_01_cloture.py` est relancé parce que `cloturer` utilise désormais `pret_commence`.

### Étape 3 : Frontend, page d'annonce adaptée à un tiers

- **Objectif** : la page d'une annonce n'affiche que ce que le backend renvoie, avec un titre et un texte de liste vide adaptés selon que l'on est propriétaire ou non.
- **Fichiers touchés** :
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - `est_proprietaire` est calculé une seule fois, avant le tableau, au lieu de l'être dans la boucle.
  - Le titre de section devient « Réservations » pour le propriétaire, « Vos réservations » pour un autre utilisateur connecté.
  - Le texte de liste vide est « Aucune réservation pour le moment. » pour le propriétaire, et « Vous n'avez aucune réservation sur cet objet. » pour un autre utilisateur connecté. Formulation validée.
  - Les boutons existants (Annuler, Clôturer, Laisser un avis) ne changent pas.
  - **Ajout après la revue** (défaut 5, consigné le 2026-12-11) : pour un visiteur non
    connecté, « Connectez-vous pour voir les réservations » devient « … pour voir **vos**
    réservations », puisqu'il ne verra que les siennes une fois connecté.
- **Tests à écrire** : aucun test automatique, car le frontend n'a pas de suite de tests (décision : pas de tests frontend dans cette feature). Les données sont déjà prouvées par `test_ac_03_4`, `test_ac_03_5` et `test_ac_03_6` (étape 1). Le reste passe par la recette manuelle, points 6 à 8.
- **Critères d'acceptation couverts** : affichage de AC-03.4, AC-03.5 et AC-03.6.
- **Vérification** :

  ```bash
  docker compose up -d --build
  docker compose run --rm backend pytest
  ```

  Puis jouer les points 6 à 8 de la recette manuelle.

### Étape 4 : Frontend, page « Mes réservations » et lien de navigation

- **Objectif** : un utilisateur connecté consulte ses emprunts et ses prêts, filtre par statut et voit ce qui attend une action de sa part.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/reservations/historique.html` (nouveau)
  - `frontend/app/templates/base.html`
- **Changements** :
  - `ApiClient.historique(token, statut=None)` : `GET /reservations/historique`. Le paramètre `statut` n'est envoyé que s'il n'est pas `None`, et le jeton est passé en paramètre.
  - Route `GET /mes-reservations` (paramètres `token: Token` et `statut: str | None = None`) :
    - elle appelle `historique` et transmet `statut` tel quel, sans le valider ;
    - un 401 est laissé au gestionnaire global, qui redirige vers `/connexion?suivant=/mes-reservations`, ce qui donne AC-01.5 ;
    - un 422 rend le gabarit avec le message « Filtre inconnu », sans aucune liste, et le code 422 ;
    - les autres erreurs sont relancées.
  - `historique.html` :
    - filtre en quatre liens (Toutes → `/mes-reservations`, Actives, Terminées, Annulées → `?statut=…`), le filtre actif sans lien et avec `aria-current="page"` ;
    - deux sections, « Mes emprunts » et « Mes prêts », sous forme de tableau : objet (lien vers `/items/{id}`), du, au, statut en libellé (Active / Terminée / Annulée), prêteur ou emprunteur (`display_name`), et la mention « avis à laisser » ou « à clôturer » ;
    - textes de liste vide : sans filtre, « Vous n'avez encore rien emprunté. » et « Personne n'a encore emprunté vos objets. » ; avec un filtre, « Aucune réservation avec ce statut. » ;
    - mention « Seules les 50 réservations les plus récentes sont affichées. » sous chaque liste dont `*_tronques` vaut vrai.
  - `base.html` : lien « Mes réservations » dans la barre de navigation, à l'intérieur du `{% if request.cookies.get("access_token") %}` existant. Il est donc absent pour un visiteur.
- **Tests à écrire** :
  - Données déjà prouvées aux étapes 1 et 2.
  - AC-01.6 : pas de test automatique (pas de suite de tests frontend) ; couvert par la recette manuelle, point 1.
- **Critères d'acceptation couverts** : affichage de AC-01.1 à AC-01.5, AC-02.1 à AC-02.5 et AC-04.1 à AC-04.5 ; AC-01.6.
- **Vérification** :

  ```bash
  docker compose up -d --build
  docker compose run --rm backend pytest
  curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" http://localhost:8080/mes-reservations
  # attendu : 303 http://localhost:8080/connexion?suivant=%2Fmes-reservations
  ```

  Puis la recette manuelle (section 6).

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_emprunts_avec_objet_dates_statut_preteur` | 2 (affichage : 4) |
| AC-01.2 | `test_ac_01_2_emprunts_tous_statuts_du_plus_recent_au_plus_ancien` | 2 |
| AC-01.3 | `test_ac_01_3_seul_emprunt_termine_sans_avis_signale` | 2 |
| AC-01.4 | `test_ac_01_4_reservation_d_autrui_absente_et_emprunts_vides` | 2 (message : 4) |
| AC-01.5 | `test_ac_01_5_anonyme_n_a_pas_d_historique` (+ appel `curl` de l'étape 4) | 2, 4 |
| AC-01.6 | Recette manuelle, point 1 (pas de suite de tests frontend) | 4 |
| AC-02.1 | `test_ac_02_1_prets_avec_objet_dates_statut_emprunteur` | 2 |
| AC-02.2 | `test_ac_02_2_prets_tous_statuts_du_plus_recent_au_plus_ancien` | 2 |
| AC-02.3 | `test_ac_02_3_seul_pret_actif_commence_a_cloturer` | 2 |
| AC-02.4 | `test_ac_02_4_reservation_sur_objet_d_autrui_absente_des_prets` | 2 |
| AC-02.5 | `test_ac_02_5_prets_vides` | 2 (message : 4) |
| AC-03.1 | `test_ac_03_1_tiers_ne_peut_pas_consulter_reservation` | 1 |
| AC-03.2 | `test_ac_03_2_emprunteur_et_proprietaire_consultent_reservation` | 1 |
| AC-03.3 | `test_ac_03_3_liste_limitee_aux_reservations_concernees` | 1 |
| AC-03.4 | `test_ac_03_4_proprietaire_voit_toutes_les_reservations_de_son_annonce` | 1 (affichage : 3) |
| AC-03.5 | `test_ac_03_5_emprunteur_ne_voit_que_sa_reservation_sur_l_annonce` | 1 (affichage : 3) |
| AC-03.6 | `test_ac_03_6_tiers_ne_voit_aucune_reservation_sur_l_annonce` | 1 (affichage : 3) |
| AC-03.7 | `test_ac_03_7_anonyme_ne_peut_ni_consulter_ni_lister` | 1 |
| AC-04.1 | `test_ac_04_1_sans_filtre_tous_les_statuts` | 2 (filtre sélectionné : 4) |
| AC-04.2 | `test_ac_04_2_filtre_terminees_dans_les_deux_listes` | 2 (filtre sélectionné : 4) |
| AC-04.3 | `test_ac_04_3_filtre_sans_resultat_listes_vides` | 2 (message : 4) |
| AC-04.4 | `test_ac_04_4_limite_aux_50_plus_recentes`, `test_ac_04_4_limite_appliquee_aux_prets_et_apres_filtre` | 2 (mention : 4) |
| AC-04.5 | `test_ac_04_5_statut_inconnu_refuse` | 2 (message « Filtre inconnu » : 4) |

## 5. Migration et retour arrière

- **Migration** : aucune. Aucune table, colonne ou contrainte n'est ajoutée, et aucune migration existante n'est touchée. Le schéma de base reste identique : il n'y a ni `downgrade` à écrire ni donnée transformée.
- **Données existantes** : aucune reprise. La nouvelle règle de visibilité s'applique tout de suite à toutes les réservations existantes.
- **Annuler la feature après livraison** : revenir sur les commits des étapes 4, 3, 2, puis 1, dans cet ordre. Aucune action en base n'est nécessaire. Attention : revenir sur l'étape 1 **rouvre la fuite** décrite dans la fiche. Si seule la page pose problème, revenir uniquement sur les étapes 4 et 2 et garder les étapes 1 et 3.

## 6. Recette manuelle

Préparation : trois comptes, Alice, Bob et Carol, dans trois fenêtres de navigation distinctes. Alice crée « Vélo », Carol crée « Perceuse ».

1. Déconnecté, la barre de navigation ne propose pas « Mes réservations ». Une fois connecté (Bob), elle le propose sur toutes les pages (AC-01.6).
2. Déconnecté, ouvrir `http://localhost:8080/mes-reservations` : on est redirigé vers la connexion. Après connexion de Bob, on arrive sur « Mes réservations » (AC-01.5).
3. Bob, sans réservation : « Vous n'avez encore rien emprunté. » et « Personne n'a encore emprunté vos objets. » ; le filtre « Toutes » est sélectionné (AC-01.4, AC-02.5, AC-04.1).
4. Bob réserve le vélo avec un début aujourd'hui, et la perceuse dans le futur. Dans « Mes emprunts », on voit les deux lignes avec le lien vers l'annonce, les dates, le statut et le nom du prêteur (Alice, Carol), la plus récente en premier (AC-01.1, AC-01.2).
5. Alice ouvre « Mes réservations ». Le prêt du vélo à Bob est marqué « à clôturer ». Elle suit le lien, clôture sur l'annonce, revient : le prêt est « Terminée » sans mention. Côté Bob, l'emprunt est marqué « avis à laisser ». Bob laisse son avis sur l'annonce : la mention disparaît (AC-02.1, AC-02.3, AC-01.3).
6. Carol réserve elle aussi le vélo, sur d'autres dates. Alice, sur l'annonce du vélo, voit les deux réservations avec « Annuler » et « Clôturer » (AC-03.4).
7. Bob, sur l'annonce du vélo, ne voit que sa propre réservation (AC-03.5).
8. Avec un quatrième compte (Dave) qui n'a rien réservé : l'annonce du vélo affiche « Vous n'avez aucune réservation sur cet objet. » et aucune ligne (AC-03.6). Sur « Mes réservations », Dave ne voit ni la réservation de Bob ni celle de Carol (AC-01.4).
9. Bob choisit « Terminées » : seules les réservations terminées restent, dans les deux listes, et le filtre est affiché comme sélectionné. Avec « Annulées », chaque liste affiche « Aucune réservation avec ce statut. » (AC-04.2, AC-04.3).
10. Bob modifie l'adresse en `?statut=perdu` : le message « Filtre inconnu » s'affiche, sans aucune liste (AC-04.5).
11. Confidentialité côté API, avec le jeton de Carol :

    ```bash
    curl -i -H "Authorization: Bearer <jeton_carol>" http://localhost:8000/reservations/<id_resa_bob_perceuse_ou_velo>
    # attendu : 403 {"detail":"Vous n'avez pas accès à cette réservation"} si Carol n'est ni emprunteuse ni propriétaire
    curl -s -H "Authorization: Bearer <jeton_carol>" http://localhost:8000/reservations
    ```

La limite de 50 (AC-04.4) n'est pas rejouée à la main : la préparer demanderait d'insérer
60 réservations. Elle est couverte par `test_ac_04_4_limite_aux_50_plus_recentes` et
`test_ac_04_4_limite_appliquee_aux_prets_et_apres_filtre`.
