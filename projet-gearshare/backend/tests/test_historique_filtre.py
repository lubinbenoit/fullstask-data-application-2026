# tests/test_historique_filtre.py
"""US-04 — Filtrer mon historique, limité aux 50 plus récentes (fiche historique)."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.models import Item, User

AUJOURD_HUI = date.today()
HISTORIQUE = "/reservations/historique"


def _jours(n: int) -> date:
    return AUJOURD_HUI + timedelta(days=n)


def _historique(client: TestClient, **params) -> dict:
    response = client.get(HISTORIQUE, params=params)
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def bob_dans_les_trois_statuts(
    bob: User, carol: User, item_velo: Item, creer_reservation, db
) -> None:
    """Bob emprunte le vélo dans les trois statuts, et prête son marteau à Carol de même
    (deux réservations par statut de chaque côté, pour vérifier le tri après filtre)."""
    marteau = Item(owner_id=bob.id, titre="Marteau", tarif_jour=1)
    db.add(marteau)
    db.flush()
    for i, statut in enumerate(["active", "terminee", "annulee"]):
        creer_reservation(item_velo, bob, _jours(10 * i), statut=statut)
        creer_reservation(item_velo, bob, _jours(10 * i + 3), statut=statut)
        creer_reservation(marteau, carol, _jours(10 * i), statut=statut)
        creer_reservation(marteau, carol, _jours(10 * i + 3), statut=statut)


def test_ac_04_1_sans_filtre_tous_les_statuts(
    client_bob: TestClient, bob_dans_les_trois_statuts
) -> None:
    historique = _historique(client_bob)

    assert {e["statut"] for e in historique["emprunts"]} == {"active", "terminee", "annulee"}
    assert {p["statut"] for p in historique["prets"]} == {"active", "terminee", "annulee"}


def test_ac_04_2_filtre_terminees_dans_les_deux_listes(
    client_bob: TestClient, bob_dans_les_trois_statuts
) -> None:
    historique = _historique(client_bob, statut="terminee")

    assert len(historique["emprunts"]) == 2
    assert {e["statut"] for e in historique["emprunts"]} == {"terminee"}
    assert len(historique["prets"]) == 2
    assert {p["statut"] for p in historique["prets"]} == {"terminee"}
    # toujours du plus récent au plus ancien, dans les deux listes
    for liste in ("emprunts", "prets"):
        debuts = [r["date_debut"] for r in historique[liste]]
        assert debuts[0] > debuts[1], liste


def test_ac_04_3_filtre_sans_resultat_listes_vides(
    client_bob: TestClient, bob: User, item_velo: Item, creer_reservation
) -> None:
    creer_reservation(item_velo, bob, _jours(5), statut="active")

    historique = _historique(client_bob, statut="annulee")

    assert historique["emprunts"] == []
    assert historique["prets"] == []


def test_ac_04_4_limite_aux_50_plus_recentes(
    client_bob: TestClient, bob: User, item_velo: Item, creer_reservation
) -> None:
    resas = [creer_reservation(item_velo, bob, _jours(-200 + 3 * i)) for i in range(60)]
    plus_recentes = [r.id for r in reversed(resas)][:50]

    historique = _historique(client_bob)

    assert [e["id"] for e in historique["emprunts"]] == plus_recentes
    assert historique["emprunts_tronques"] is True
    assert historique["prets_tronques"] is False
    assert historique["limite"] == 50


def test_ac_04_4_limite_appliquee_aux_prets_et_apres_filtre(
    client_alice: TestClient, bob: User, item_velo: Item, creer_reservation
) -> None:
    # 60 prêts du vélo d'Alice : 55 terminés, intercalés avec 5 annulés
    terminees = []
    for i in range(60):
        statut = "annulee" if i % 12 == 0 else "terminee"
        resa = creer_reservation(item_velo, bob, _jours(-200 + 3 * i), statut=statut)
        if statut == "terminee":
            terminees.append(resa)
    assert len(terminees) == 55

    historique = _historique(client_alice, statut="terminee")

    assert [p["id"] for p in historique["prets"]] == [r.id for r in reversed(terminees)][:50]
    assert historique["prets_tronques"] is True


def test_ac_04_4_exactement_50_non_tronque(
    client_bob: TestClient, bob: User, item_velo: Item, creer_reservation
) -> None:
    for i in range(50):
        creer_reservation(item_velo, bob, _jours(-200 + 3 * i))

    historique = _historique(client_bob)

    assert len(historique["emprunts"]) == 50
    assert historique["emprunts_tronques"] is False


@pytest.mark.parametrize("statut", ["inexistant", "", "ACTIVE"])
def test_ac_04_5_statut_inconnu_refuse(
    client_bob: TestClient, bob: User, item_velo: Item, creer_reservation, statut: str
) -> None:
    creer_reservation(item_velo, bob, _jours(5))

    response = client_bob.get(HISTORIQUE, params={"statut": statut})

    assert response.status_code == 422
    assert "emprunts" not in response.json()
    assert "prets" not in response.json()
    # aucune donnée de réservation dans la réponse (ni objet, ni date)
    assert "Vélo" not in response.text
    assert _jours(5).isoformat() not in response.text
