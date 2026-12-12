# tests/test_recherche_creneau.py
# Feature « recherche par créneau », étape 3 du plan : chercher les objets libres (US-01 à US-03).
# Les noms test_ac_* renvoient à docs/features/recherche-creneau/fiche.md.
# J = date.today() (le « 12 » des exemples de la fiche).
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import CreneauInvalide
from app.models import Item, User
from app.services.item import ItemService

INCOMPLET = "Indiquez une date de début et une date de fin."
INCOHERENT = "La date de fin doit être après la date de début."
PASSE = "Le créneau ne peut pas commencer avant aujourd'hui."


def J(decalage: int = 0) -> date:
    return date.today() + timedelta(days=decalage)


def _chercher(client: TestClient, debut: date | None = None, fin: date | None = None,
              q: str | None = None):
    params = {k: v for k, v in {"date_debut": debut, "date_fin": fin, "q": q}.items() if v}
    return client.get("/items", params=params)


def _titres(response) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["titre"] for item in response.json()["items"]]


# ---------- US-01 : les objets libres sur un créneau ----------

def test_ac_01_1_objet_reserve_sur_le_creneau_absent(
    client: TestClient, item_velo: Item, item_perceuse: Item, bob: User, creer_reservation,
) -> None:
    creer_reservation(item_velo, bob, J(1), J(3))

    assert _titres(_chercher(client, J(0), J(2))) == ["Perceuse"]


@pytest.mark.parametrize(("debut", "fin"), [(3, 6), (0, 1)])
def test_ac_01_2_jour_de_retour_et_jour_de_depart_ne_bloquent_pas(
    client: TestClient, item_velo: Item, bob: User, creer_reservation, debut: int, fin: int,
) -> None:
    creer_reservation(item_velo, bob, J(1), J(3))

    assert _titres(_chercher(client, J(debut), J(fin))) == ["Vélo de ville"]


def test_ac_01_3_reservations_annulee_et_terminee_ne_bloquent_pas(
    client: TestClient, item_velo: Item, bob: User, carol: User, creer_reservation,
) -> None:
    creer_reservation(item_velo, bob, J(1), J(3), statut="annulee")
    creer_reservation(item_velo, carol, J(1), J(3), statut="terminee")

    assert _titres(_chercher(client, J(0), J(2))) == ["Vélo de ville"]


@pytest.mark.parametrize("qui", ["client", "client_carol"])
def test_ac_01_4_objet_indisponible_absent_des_resultats(
    request, client: TestClient, carol: User, item_velo: Item, creer_item, qui: str,
) -> None:
    creer_item(carol, "Tente 2 places", disponible=False)
    appelant: TestClient = request.getfixturevalue(qui)

    # Même pour Carol, sa propriétaire : avec un créneau, aucun objet indisponible (AC-04.3).
    assert _titres(_chercher(appelant, J(0), J(2))) == ["Vélo de ville"]


def test_ac_01_6_visiteur_cherche_sans_se_connecter(client: TestClient, item_velo: Item) -> None:
    response = _chercher(client, J(0), J(2))

    assert response.status_code == 200
    assert _titres(response) == ["Vélo de ville"]


def test_ac_01_7_tous_reserves_resultat_vide(
    client: TestClient, item_velo: Item, item_perceuse: Item, bob: User, creer_reservation,
) -> None:
    creer_reservation(item_velo, bob, J(0), J(2))
    creer_reservation(item_perceuse, bob, J(1), J(4))

    corps = _chercher(client, J(0), J(2)).json()

    assert corps["items"] == []
    assert corps["tronque"] is False


@pytest.mark.parametrize("params", [{"date_debut": J(1)}, {"date_fin": J(3)}])
def test_ac_01_9_une_seule_date_refusee(client: TestClient, item_velo: Item, params: dict) -> None:
    response = client.get("/items", params=params)

    assert response.status_code == 422
    assert response.json() == {"detail": INCOMPLET}


@pytest.mark.parametrize("fin", [1, 0])
def test_ac_01_10_fin_egale_ou_avant_debut_refusee(client: TestClient, fin: int) -> None:
    response = _chercher(client, J(1), J(fin))

    assert response.status_code == 422
    assert response.json() == {"detail": INCOHERENT}


def test_ac_01_11_creneau_commencant_avant_aujourd_hui_refuse(
    client: TestClient, item_velo: Item,
) -> None:
    refus = _chercher(client, J(-2), J(2))
    assert refus.status_code == 422
    assert refus.json() == {"detail": PASSE}

    assert _titres(_chercher(client, J(0), J(2))) == ["Vélo de ville"]


@pytest.mark.parametrize(
    ("debut", "fin", "message"),
    [
        (-2, None, INCOMPLET),    # incomplet avant passé
        (-2, -3, INCOHERENT),     # incohérent avant passé
    ],
)
def test_creneau_plusieurs_erreurs_un_seul_message_dans_l_ordre(
    client: TestClient, debut: int, fin: int | None, message: str,
) -> None:
    response = _chercher(client, J(debut), J(fin) if fin is not None else None)

    assert response.status_code == 422
    assert response.json() == {"detail": message}


def test_recherche_date_mal_formee_refusee(client: TestClient) -> None:
    response = client.get("/items", params={"date_debut": "abc", "date_fin": J(2).isoformat()})

    assert response.status_code == 422


def test_service_rechercher_creneau_invalide_leve_creneau_invalide(db: Session) -> None:
    with pytest.raises(CreneauInvalide) as erreur:
        ItemService(db).rechercher(date_debut=J(1))

    assert erreur.value.message == INCOMPLET


# ---------- US-02 : mot-clé ----------

def test_ac_02_1_mot_cle_sans_dates_casse_ignoree(
    client: TestClient, alice: User, creer_item,
) -> None:
    creer_item(alice, "Vélo de ville")
    creer_item(alice, "Perceuse sans fil")

    assert _titres(_chercher(client, q="VÉLO")) == ["Vélo de ville"]


def test_ac_02_2_mot_cle_et_creneau_combines(
    client: TestClient, alice: User, bob: User, creer_item, creer_reservation,
) -> None:
    creer_item(alice, "Vélo de ville")
    course = creer_item(alice, "Vélo de course")
    creer_item(alice, "Perceuse")
    creer_reservation(course, bob, J(1), J(3))

    assert _titres(_chercher(client, J(0), J(2), q="vélo")) == ["Vélo de ville"]


def test_ac_02_3_mot_cle_sans_resultat(client: TestClient, item_velo: Item) -> None:
    assert _titres(_chercher(client, q="trottinette")) == []


# ---------- US-03 : réserver depuis un résultat ----------

def test_ac_03_1_reservation_depuis_un_resultat_creee(
    client_bob: TestClient, item_perceuse: Item,
) -> None:
    assert "Perceuse" in _titres(_chercher(client_bob, J(0), J(2)))

    response = client_bob.post("/reservations", json={
        "item_id": item_perceuse.id, "date_debut": J(0).isoformat(), "date_fin": J(2).isoformat(),
    })

    assert response.status_code == 201
    assert (response.json()["date_debut"], response.json()["date_fin"]) == (
        J(0).isoformat(), J(2).isoformat())


def test_ac_03_3_reservation_concurrente_refusee(
    client_bob: TestClient, client_carol: TestClient, item_velo: Item,
) -> None:
    assert "Vélo de ville" in _titres(_chercher(client_bob, J(0), J(2)))
    creneau = {"item_id": item_velo.id, "date_debut": J(0).isoformat(), "date_fin": J(2).isoformat()}

    assert client_carol.post("/reservations", json=creneau).status_code == 201
    response = client_bob.post("/reservations", json=creneau)

    assert response.status_code == 409
    assert response.json() == {"detail": "Ce créneau est déjà réservé"}
    assert client_bob.get("/reservations", params={"item_id": item_velo.id}).json() == []


# ---------- Une seule règle de chevauchement ----------

@pytest.mark.parametrize(
    ("debut", "fin", "libre"),
    [
        (0, 1, True),     # se termine le jour du départ
        (3, 6, True),     # commence le jour du retour
        (0, 2, False),
        (2, 3, False),
        (1, 3, False),    # le même créneau
        (0, 10, False),   # englobe la réservation
    ],
)
def test_recherche_et_reservation_meme_regle_de_chevauchement(
    client: TestClient, client_carol: TestClient, item_velo: Item, bob: User,
    creer_reservation, debut: int, fin: int, libre: bool,
) -> None:
    creer_reservation(item_velo, bob, J(1), J(3))

    present = "Vélo de ville" in _titres(_chercher(client, J(debut), J(fin)))
    acceptee = client_carol.post("/reservations", json={
        "item_id": item_velo.id, "date_debut": J(debut).isoformat(), "date_fin": J(fin).isoformat(),
    }).status_code == 201

    assert present is acceptee is libre
