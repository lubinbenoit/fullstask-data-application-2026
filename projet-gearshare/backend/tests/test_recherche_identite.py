# tests/test_recherche_identite.py
# Feature « recherche par créneau », étape 4 du plan : l'identité dans la recherche.
# AC-01.5 : avec un créneau, on ne voit pas ses propres objets (anonyme / propriétaire / autre).
# AC-01.12 : un jeton invalide ou expiré est traité comme une visite anonyme.
from datetime import date, datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.main import app
from app.models import Item, User
from app.services.item import ItemService


def J(decalage: int = 0) -> date:
    return date.today() + timedelta(days=decalage)


CRENEAU = {"date_debut": J(0).isoformat(), "date_fin": J(2).isoformat()}


def _titres(response) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["titre"] for item in response.json()["items"]]


# ---------- AC-01.5 ----------

def test_ac_01_5_proprietaire_ne_voit_pas_ses_objets_sur_un_creneau(
    client_alice: TestClient, item_velo: Item, item_perceuse: Item,
) -> None:
    assert _titres(client_alice.get("/items", params=CRENEAU)) == ["Perceuse"]


@pytest.mark.parametrize("qui", ["client", "client_bob"])
def test_ac_01_5_visiteur_et_autre_utilisateur_voient_l_objet(
    request, item_velo: Item, qui: str,
) -> None:
    appelant: TestClient = request.getfixturevalue(qui)

    assert _titres(appelant.get("/items", params=CRENEAU)) == ["Vélo de ville"]


@pytest.mark.parametrize("params", [{}, {"q": "vélo"}])
def test_ac_01_5_sans_creneau_le_proprietaire_voit_ses_objets(
    client_alice: TestClient, item_velo: Item, params: dict,
) -> None:
    assert _titres(client_alice.get("/items", params=params)) == ["Vélo de ville"]


# ---------- AC-01.12 ----------

def _jeton(user: User, *, secret: str, expire_dans: timedelta, sub: str | None = None) -> str:
    maintenant = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": sub or str(user.id), "iat": maintenant, "exp": maintenant + expire_dans},
        secret, algorithm="HS256",
    )


@pytest.mark.parametrize("sorte", ["expire", "mal_signe", "illisible", "sub_non_numerique"])
def test_ac_01_12_jeton_invalide_ou_expire_traite_comme_visiteur(
    client: TestClient, alice: User, item_velo: Item, sorte: str,
) -> None:
    jeton = {
        "expire": lambda: _jeton(alice, secret=settings.jwt_secret, expire_dans=timedelta(minutes=-1)),
        "mal_signe": lambda: _jeton(alice, secret="un-autre-secret-de-plus-de-32-caracteres",
                                    expire_dans=timedelta(minutes=30)),
        "illisible": lambda: "abc",
        "sub_non_numerique": lambda: _jeton(alice, secret=settings.jwt_secret,
                                            expire_dans=timedelta(minutes=30), sub="abc"),
    }[sorte]()
    appelant = TestClient(app, headers={"Authorization": f"Bearer {jeton}"})

    response = appelant.get("/items", params=CRENEAU)

    assert response.status_code == 200   # pas de 401 : la recherche reste publique
    assert _titres(response) == ["Vélo de ville"]   # rien n'est exclu


# ---------- Sécurité : l'identité ne vient que du jeton ----------

def test_recherche_l_identite_ne_vient_pas_d_un_parametre(
    client_bob: TestClient, alice: User, item_velo: Item,
) -> None:
    params = CRENEAU | {"owner_id": alice.id, "exclure_owner_id": alice.id,
                        "current_user_id": alice.id}

    assert _titres(client_bob.get("/items", params=params)) == ["Vélo de ville"]


def test_service_rechercher_exclut_seulement_avec_creneau(
    db: Session, alice: User, item_velo: Item,
) -> None:
    service = ItemService(db)

    sans_creneau = service.rechercher(current_user_id=alice.id)
    avec_creneau = service.rechercher(current_user_id=alice.id, date_debut=J(0), date_fin=J(2))

    assert [i.titre for i in sans_creneau.items] == ["Vélo de ville"]
    assert avec_creneau.items == []
