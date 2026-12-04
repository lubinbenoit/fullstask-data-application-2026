# GearShare — instructions pour les agents

Application de prêt de matériel entre particuliers. Le code est dans
`seances/seance-5-authentification/tp/projet-gearshare/` : **toutes les commandes
se lancent depuis ce dossier.**

## Stack et arborescence
- `backend/` : API FastAPI + SQLAlchemy 2 + Alembic, PostgreSQL 16 (port 8000).
  - `app/routers/` : HTTP uniquement (paramètres, codes, schémas) ; aucune règle métier.
  - `app/services/` : la logique métier et les règles d'autorisation.
  - `app/repositories/` : l'accès à la base, aucune règle métier.
  - `app/schemas/` (Pydantic), `app/models/` (SQLAlchemy), `app/core/` (config, sécurité, exceptions).
  - `app/api/deps.py` : `DbSession`, `CurrentUser`.
- `frontend/` : FastAPI + Jinja2 (port 8080). Appelle le backend via `app/api_client.py` uniquement.
- `backend/tests/` : pytest sur une vraie base PostgreSQL de test.

## Commandes
- Démarrer : `docker compose up -d --build`
- Tests : `docker compose run --rm backend pytest -v` (doivent rester verts à chaque étape)
- Nouvelle migration : `docker compose run --rm backend alembic revision --autogenerate -m "description"`
- Appliquer les migrations : `docker compose run --rm migrate` (aussi fait au démarrage)

## Conventions backend
- Les services lèvent des exceptions métier (`app/core/exceptions.py`), traduites en HTTP
  dans `app/main.py` : `RessourceIntrouvable` 404, `AccesRefuse` 403, `ConflitReservation` 409.
  Ne jamais lever `HTTPException` dans un service.
- 401 = non authentifié (via `CurrentUser`), 403 = authentifié sans le droit, 422 = validation.
- Toute route d'écriture prend `current_user: CurrentUser` ; la propriété se vérifie dans le service.
- Schémas de création en `extra="forbid"` ; aucun schéma de lecture n'expose `password_hash`.

## Conventions tests
- Fixtures dans `tests/conftest.py` : `client` (anonyme), `client_alice`, `client_bob`,
  `client_carol`, `item_velo` (à Alice), `reservation_bob`.
- Toute règle d'accès : trois tests (anonyme, propriétaire, autre utilisateur).
- Un critère d'acceptation = au moins un test nommé `test_ac_<story>_<critère>_<description>`.

## Conventions frontend
- Le frontend ne décide rien et ne vérifie jamais le jeton : il transmet et traduit la réponse.
- Le jeton (cookie `access_token`) est passé en paramètre à chaque méthode d'`ApiClient`,
  jamais stocké dans l'instance.
- Formulaires en Post/Redirect/Get ; aucune modification par un `GET`.

## Interdits
- Aucun secret dans le code : tout passe par `.env` (non versionné) ; mettre à jour `.env.example`.
- Ne jamais modifier une migration déjà appliquée : en créer une nouvelle.
- Ne jamais lire l'identité (`owner_id`, `borrower_id`…) dans le corps d'une requête : elle vient du jeton.
- Ne jamais désactiver ou supprimer un test pour faire passer la suite.