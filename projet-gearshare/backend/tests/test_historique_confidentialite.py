# tests/test_historique_confidentialite.py
"""US-03 — Protéger la confidentialité des réservations (fiche historique, AC-03.1 à AC-03.7).

Dans ces tests : Alice prête le vélo, Carol prête la perceuse ; Bob et Carol empruntent.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse
from app.models import Item, User
from app.services.reservation import ReservationService


def _reserver(client: TestClient, item: Item, debut: str, fin: str) -> int:
    response = client.post(
        "/reservations", json={"item_id": item.id, "date_debut": debut, "date_fin": fin}
    )
    assert response.status_code == 201
    return response.json()["id"]


def _ids(response) -> set[int]:
    assert response.status_code == 200
    return {r["id"] for r in response.json()}


@pytest.fixture
def reservations_velo(
    client_bob: TestClient, client_carol: TestClient, item_velo: Item
) -> dict[str, int]:
    """Bob et Carol ont chacun réservé le vélo d'Alice, sur des dates différentes."""
    return {
        "bob": _reserver(client_bob, item_velo, "2027-09-01", "2027-09-05"),
        "carol": _reserver(client_carol, item_velo, "2027-10-01", "2027-10-05"),
    }


# ---------- Consulter une réservation ----------

def test_ac_03_1_tiers_ne_peut_pas_consulter_reservation(
    client_carol: TestClient, reservation_bob: dict
) -> None:
    response = client_carol.get(f"/reservations/{reservation_bob['id']}")

    assert response.status_code == 403
    assert response.json() == {"detail": "Vous n'avez pas accès à cette réservation"}


@pytest.mark.parametrize("qui", ["client_bob", "client_alice"])
def test_ac_03_2_emprunteur_et_proprietaire_consultent_reservation(
    request, qui: str, reservation_bob: dict
) -> None:
    client: TestClient = request.getfixturevalue(qui)

    response = client.get(f"/reservations/{reservation_bob['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == reservation_bob["id"]


def test_consulter_reservation_inexistante_introuvable(client_bob: TestClient) -> None:
    assert client_bob.get("/reservations/999999").status_code == 404


def test_service_consulter_par_un_tiers_leve_acces_refuse(
    db: Session, carol: User, reservation_bob: dict
) -> None:
    with pytest.raises(AccesRefuse):
        ReservationService(db).consulter(reservation_bob["id"], current_user_id=carol.id)


# ---------- Lister les réservations ----------

@pytest.mark.parametrize("avec_item_id", [False, True])
@pytest.mark.parametrize("qui", ["alice", "bob", "carol"])
def test_ac_03_3_liste_limitee_aux_reservations_concernees(
    request, qui: str, avec_item_id: bool,
    client_bob: TestClient, item_velo: Item, item_perceuse: Item,
    reservations_velo: dict[str, int],
) -> None:
    perceuse_bob = _reserver(client_bob, item_perceuse, "2027-11-01", "2027-11-05")
    # Ce que chacun doit voir : emprunteur ou propriétaire de l'objet
    attendu = {
        "alice": {reservations_velo["bob"], reservations_velo["carol"]},  # propriétaire du vélo
        "bob": {reservations_velo["bob"], perceuse_bob},                  # emprunteur
        "carol": {reservations_velo["carol"], perceuse_bob},              # emprunteuse + propriétaire perceuse
    }[qui]
    client: TestClient = request.getfixturevalue(f"client_{qui}")

    if avec_item_id:
        response = client.get("/reservations", params={"item_id": item_velo.id})
        attendu = attendu & set(reservations_velo.values())
    else:
        response = client.get("/reservations")

    assert _ids(response) == attendu


def test_ac_03_4_proprietaire_voit_toutes_les_reservations_de_son_annonce(
    client_alice: TestClient, item_velo: Item, reservations_velo: dict[str, int]
) -> None:
    response = client_alice.get("/reservations", params={"item_id": item_velo.id})

    assert _ids(response) == set(reservations_velo.values())


def test_ac_03_5_emprunteur_ne_voit_que_sa_reservation_sur_l_annonce(
    client_bob: TestClient, item_velo: Item, reservations_velo: dict[str, int]
) -> None:
    response = client_bob.get("/reservations", params={"item_id": item_velo.id})

    assert _ids(response) == {reservations_velo["bob"]}


def test_ac_03_6_tiers_ne_voit_aucune_reservation_sur_l_annonce(
    client_carol: TestClient, item_velo: Item, reservation_bob: dict
) -> None:
    response = client_carol.get("/reservations", params={"item_id": item_velo.id})

    assert _ids(response) == set()


@pytest.mark.parametrize("chemin", ["/reservations", "/reservations?item_id={item}",
                                    "/reservations/{resa}"])
def test_ac_03_7_anonyme_ne_peut_ni_consulter_ni_lister(
    client: TestClient, chemin: str, item_velo: Item, reservation_bob: dict
) -> None:
    response = client.get(chemin.format(item=item_velo.id, resa=reservation_bob["id"]))

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert "date_debut" not in response.text
