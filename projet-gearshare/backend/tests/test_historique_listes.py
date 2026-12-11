# tests/test_historique_listes.py
"""US-01 et US-02 — Voir mes emprunts et mes prêts (fiche historique).

Dans ces tests : Alice prête le vélo, Carol prête la perceuse ; Bob et Carol empruntent.
"""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event
from sqlalchemy.orm import Session

from app.models import Item, User

AUJOURD_HUI = date.today()
HISTORIQUE = "/reservations/historique"


def _historique(client: TestClient, **params) -> dict:
    response = client.get(HISTORIQUE, params=params)
    assert response.status_code == 200
    return response.json()


def _jours(n: int) -> date:
    return AUJOURD_HUI + timedelta(days=n)


# ---------- US-01 : mes emprunts ----------

def test_ac_01_1_emprunts_avec_objet_dates_statut_preteur(
    client_bob: TestClient, bob: User, item_velo: Item, item_perceuse: Item, creer_reservation
) -> None:
    velo = creer_reservation(item_velo, bob, _jours(10), _jours(12))
    perceuse = creer_reservation(item_perceuse, bob, _jours(20), _jours(22))

    reponse = client_bob.get(HISTORIQUE)
    emprunts = {e["id"]: e for e in reponse.json()["emprunts"]}

    assert set(emprunts) == {velo.id, perceuse.id}
    ligne = emprunts[velo.id]
    assert ligne["item"] == {"id": item_velo.id, "titre": "Vélo de ville"}
    assert ligne["date_debut"] == _jours(10).isoformat()
    assert ligne["date_fin"] == _jours(12).isoformat()
    assert ligne["statut"] == "active"
    assert ligne["preteur"]["display_name"] == "Alice"
    assert emprunts[perceuse.id]["preteur"]["display_name"] == "Carol"
    assert "@esiee.fr" not in reponse.text   # jamais d'adresse e-mail


def test_ac_01_2_emprunts_tous_statuts_du_plus_recent_au_plus_ancien(
    client_bob: TestClient, bob: User, item_velo: Item, creer_reservation
) -> None:
    ancienne = creer_reservation(item_velo, bob, _jours(-30), statut="terminee")
    recente = creer_reservation(item_velo, bob, _jours(10), statut="active")
    moyenne = creer_reservation(item_velo, bob, _jours(-5), statut="annulee")

    emprunts = _historique(client_bob)["emprunts"]

    assert [e["id"] for e in emprunts] == [recente.id, moyenne.id, ancienne.id]
    assert {e["statut"] for e in emprunts} == {"active", "terminee", "annulee"}


def test_ac_01_3_seul_emprunt_termine_sans_avis_signale(
    client_bob: TestClient, bob: User, item_velo: Item, creer_reservation
) -> None:
    sans_avis = creer_reservation(item_velo, bob, _jours(-20), statut="terminee")
    avec_avis = creer_reservation(item_velo, bob, _jours(-10), statut="terminee", avec_avis=True)
    actif = creer_reservation(item_velo, bob, _jours(-1), _jours(3), statut="active")

    emprunts = {e["id"]: e for e in _historique(client_bob)["emprunts"]}

    assert emprunts[sans_avis.id]["avis_a_laisser"] is True
    assert emprunts[avec_avis.id]["avis_a_laisser"] is False
    assert emprunts[actif.id]["avis_a_laisser"] is False


def test_ac_01_4_reservation_d_autrui_absente_et_emprunts_vides(
    client_bob: TestClient, carol: User, item_velo: Item, creer_reservation
) -> None:
    creer_reservation(item_velo, carol, _jours(5))

    historique = _historique(client_bob)

    # Les deux listes sont vides : la réservation de Carol n'apparaît nulle part.
    assert historique["emprunts"] == []
    assert historique["prets"] == []


def test_ac_01_5_anonyme_n_a_pas_d_historique(client: TestClient) -> None:
    response = client.get(HISTORIQUE)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


# ---------- US-02 : mes prêts ----------

def test_ac_02_1_prets_avec_objet_dates_statut_emprunteur(
    client_alice: TestClient, bob: User, carol: User, item_velo: Item, creer_reservation
) -> None:
    resa_bob = creer_reservation(item_velo, bob, _jours(10), _jours(12))
    resa_carol = creer_reservation(item_velo, carol, _jours(20), _jours(22))

    reponse = client_alice.get(HISTORIQUE)
    prets = {p["id"]: p for p in reponse.json()["prets"]}

    assert set(prets) == {resa_bob.id, resa_carol.id}
    ligne = prets[resa_bob.id]
    assert ligne["item"] == {"id": item_velo.id, "titre": "Vélo de ville"}
    assert ligne["date_debut"] == _jours(10).isoformat()
    assert ligne["date_fin"] == _jours(12).isoformat()
    assert ligne["statut"] == "active"
    assert ligne["emprunteur"]["display_name"] == "Bob"
    assert prets[resa_carol.id]["emprunteur"]["display_name"] == "Carol"
    assert "@esiee.fr" not in reponse.text


def test_ac_02_2_prets_tous_statuts_du_plus_recent_au_plus_ancien(
    client_alice: TestClient, bob: User, item_velo: Item, creer_reservation
) -> None:
    ancienne = creer_reservation(item_velo, bob, _jours(-30), statut="annulee")
    recente = creer_reservation(item_velo, bob, _jours(10), statut="active")
    moyenne = creer_reservation(item_velo, bob, _jours(-5), statut="terminee")

    prets = _historique(client_alice)["prets"]

    assert [p["id"] for p in prets] == [recente.id, moyenne.id, ancienne.id]


def test_ac_02_3_seul_pret_actif_commence_a_cloturer(
    client_alice: TestClient, bob: User, item_velo: Item, creer_reservation
) -> None:
    commence_aujourd_hui = creer_reservation(item_velo, bob, _jours(0), _jours(2))
    commence_hier = creer_reservation(item_velo, bob, _jours(-1), _jours(1))
    futur = creer_reservation(item_velo, bob, _jours(5), _jours(7))
    termine = creer_reservation(item_velo, bob, _jours(-10), statut="terminee")

    prets = {p["id"]: p["a_cloturer"] for p in _historique(client_alice)["prets"]}

    assert prets == {
        commence_aujourd_hui.id: True,
        commence_hier.id: True,
        futur.id: False,
        termine.id: False,
    }


def test_ac_02_4_reservation_sur_objet_d_autrui_absente_des_prets(
    client_alice: TestClient, bob: User, item_perceuse: Item, creer_reservation
) -> None:
    creer_reservation(item_perceuse, bob, _jours(5))

    assert _historique(client_alice)["prets"] == []


def test_ac_02_5_prets_vides(client_bob: TestClient) -> None:
    assert _historique(client_bob)["prets"] == []


# ---------- Performance : pas de requêtes en cascade ----------

def _compter_requetes(engine: Engine, db: Session, client: TestClient) -> int:
    db.flush()
    db.expire_all()   # recharger depuis la base, comme le ferait une nouvelle requête
    requetes: list[str] = []

    def compter(conn, cursor, statement, *args) -> None:
        requetes.append(statement)

    event.listen(engine, "before_cursor_execute", compter)
    try:
        _historique(client)
    finally:
        event.remove(engine, "before_cursor_execute", compter)
    return len(requetes)


def _peupler(db: Session, bob: User, item_velo: Item, creer_reservation,
             de: int, a: int) -> None:
    """Chaque ligne a son propre objet, son propre prêteur et son propre emprunteur :
    sans chargement anticipé, chacun coûterait une requête (revue, défaut 1)."""
    for k in range(de, a):
        preteur = User(email=f"preteur{k}@exemple.fr", display_name=f"Prêteur {k}",
                       password_hash="x")
        emprunteur = User(email=f"emprunteur{k}@exemple.fr", display_name=f"Emprunteur {k}",
                          password_hash="x")
        db.add_all([preteur, emprunteur])
        db.flush()
        objet = Item(owner_id=preteur.id, titre=f"Objet {k}", tarif_jour=1)
        db.add(objet)
        db.flush()
        # un emprunt de Bob chez un prêteur différent, un prêt d'Alice à un emprunteur différent
        creer_reservation(objet, bob, _jours(-100 + 3 * k), statut="terminee", avec_avis=True)
        creer_reservation(item_velo, emprunteur, _jours(-100 + 3 * k), statut="terminee",
                          avec_avis=True)


@pytest.mark.parametrize("qui", ["bob", "alice"])
def test_historique_nombre_de_requetes_constant(
    request, qui: str, engine: Engine, db: Session,
    bob: User, item_velo: Item, creer_reservation,
) -> None:
    client: TestClient = request.getfixturevalue(f"client_{qui}")
    _peupler(db, bob, item_velo, creer_reservation, 0, 1)
    avec_une = _compter_requetes(engine, db, client)

    _peupler(db, bob, item_velo, creer_reservation, 1, 10)
    avec_dix = _compter_requetes(engine, db, client)

    assert avec_dix == avec_une


# ---------- Tri : départage de deux réservations qui commencent le même jour ----------

def test_historique_meme_date_de_debut_la_plus_recente_en_premier(
    client_alice: TestClient, alice: User, bob: User, item_velo: Item, item_perceuse: Item,
    creer_reservation,
) -> None:
    # Alice emprunte deux fois la perceuse et prête deux fois son vélo, à la même date
    emprunt_1 = creer_reservation(item_perceuse, alice, _jours(5), _jours(6))
    emprunt_2 = creer_reservation(item_perceuse, alice, _jours(5), _jours(8))
    pret_1 = creer_reservation(item_velo, bob, _jours(5), _jours(6))
    pret_2 = creer_reservation(item_velo, bob, _jours(5), _jours(8))

    historique = _historique(client_alice)

    assert [e["id"] for e in historique["emprunts"]] == [emprunt_2.id, emprunt_1.id]
    assert [p["id"] for p in historique["prets"]] == [pret_2.id, pret_1.id]
