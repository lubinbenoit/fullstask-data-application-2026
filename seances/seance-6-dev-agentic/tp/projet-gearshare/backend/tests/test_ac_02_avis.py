# tests/test_ac_02_avis.py
"""US-02 — Laisser un avis sur un prêt terminé (fiche avis, AC-02.1 à AC-02.9)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse
from app.models import Avis, Reservation, User
from app.schemas.avis import AvisCreate
from app.services.avis import AvisService


def _noter(client: TestClient, reservation_id: int, **corps):
    return client.post(f"/reservations/{reservation_id}/avis", json=corps)


def _avis_en_base(db: Session) -> list[Avis]:
    db.flush()
    return list(db.scalars(select(Avis)))


def test_ac_02_1_emprunteur_laisse_avis_avec_commentaire(
    client_bob: TestClient, db: Session, pret_bob_termine: Reservation
) -> None:
    response = _noter(client_bob, pret_bob_termine.id, note=4, commentaire="Vélo en parfait état")

    assert response.status_code == 201
    assert response.json()["note"] == 4
    [avis] = _avis_en_base(db)
    assert (avis.reservation_id, avis.note, avis.commentaire) == (
        pret_bob_termine.id, 4, "Vélo en parfait état"
    )


def test_ac_02_2_avis_sans_commentaire(
    client_bob: TestClient, db: Session, pret_bob_termine: Reservation
) -> None:
    response = _noter(client_bob, pret_bob_termine.id, note=5)

    assert response.status_code == 201
    assert response.json()["commentaire"] is None
    assert len(_avis_en_base(db)) == 1


def test_ac_02_3_anonyme_ne_peut_pas_laisser_avis(
    client: TestClient, db: Session, pret_bob_termine: Reservation
) -> None:
    response = _noter(client, pret_bob_termine.id, note=4)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert _avis_en_base(db) == []


@pytest.mark.parametrize("qui", ["client_alice", "client_carol"])
def test_ac_02_4_preteur_ou_tiers_ne_peut_pas_laisser_avis(
    request, qui: str, db: Session, pret_bob_termine: Reservation
) -> None:
    client: TestClient = request.getfixturevalue(qui)

    response = _noter(client, pret_bob_termine.id, note=1)

    assert response.status_code == 403
    assert _avis_en_base(db) == []


@pytest.mark.parametrize("statut", ["active", "annulee"])
def test_ac_02_5_pret_actif_ou_annule_non_notable(
    client_bob: TestClient, db: Session, reservation_bob_en_cours: Reservation, statut: str
) -> None:
    reservation_bob_en_cours.statut = statut
    db.flush()

    response = _noter(client_bob, reservation_bob_en_cours.id, note=4)

    assert response.status_code == 409
    assert _avis_en_base(db) == []


def test_ac_02_6_avis_en_double_refuse(
    client_bob: TestClient, db: Session, pret_bob_termine: Reservation
) -> None:
    _noter(client_bob, pret_bob_termine.id, note=4, commentaire="Premier avis")

    response = _noter(client_bob, pret_bob_termine.id, note=1, commentaire="Second avis")

    assert response.status_code == 409
    [avis] = _avis_en_base(db)
    assert (avis.note, avis.commentaire) == (4, "Premier avis")


@pytest.mark.parametrize("note", [0, 6, 3.5])
def test_ac_02_7_note_hors_bornes_refusee(
    client_bob: TestClient, db: Session, pret_bob_termine: Reservation, note: float
) -> None:
    response = _noter(client_bob, pret_bob_termine.id, note=note)

    assert response.status_code == 422
    assert _avis_en_base(db) == []


def test_ac_02_8_commentaire_trop_long_refuse(
    client_bob: TestClient, db: Session, pret_bob_termine: Reservation
) -> None:
    response = _noter(client_bob, pret_bob_termine.id, note=4, commentaire="x" * 1001)

    assert response.status_code == 422
    assert _avis_en_base(db) == []


def test_ac_02_9_reservation_inexistante_introuvable(client_bob: TestClient) -> None:
    assert _noter(client_bob, 999999, note=4).status_code == 404


# ---------- Hors critères : identité et règle dans le service ----------

def test_auteur_dans_le_corps_refuse(
    client_bob: TestClient, db: Session, pret_bob_termine: Reservation, carol: User
) -> None:
    response = _noter(client_bob, pret_bob_termine.id, note=4, borrower_id=carol.id)

    assert response.status_code == 422
    assert _avis_en_base(db) == []


def test_la_reservation_indique_si_elle_a_un_avis(
    client_bob: TestClient, pret_bob_termine: Reservation
) -> None:
    url = f"/reservations/{pret_bob_termine.id}"
    assert client_bob.get(url).json()["a_un_avis"] is False

    _noter(client_bob, pret_bob_termine.id, note=4)

    assert client_bob.get(url).json()["a_un_avis"] is True
    assert "avis" not in client_bob.get(url).json()


def test_service_avis_par_un_tiers_leve_acces_refuse(
    db: Session, pret_bob_termine: Reservation, carol: User
) -> None:
    with pytest.raises(AccesRefuse):
        AvisService(db).creer(pret_bob_termine.id, AvisCreate(note=4), current_user_id=carol.id)
