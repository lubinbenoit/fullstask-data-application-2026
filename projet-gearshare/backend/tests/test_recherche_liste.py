# tests/test_recherche_liste.py
# Feature « recherche par créneau », étape 2 du plan : une liste des objets fiable (US-04).
# Les noms test_ac_04_* renvoient à docs/features/recherche-creneau/fiche.md.
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event
from sqlalchemy.orm import Session

from app.main import app
from app.models import Item, User

T0 = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def _titres(response) -> list[str]:
    assert response.status_code == 200
    return [item["titre"] for item in response.json()["items"]]


# ---------- AC-04.3 : le propriétaire retrouve ses objets indisponibles ----------

def _client_jeton_falsifie(user: User) -> TestClient:
    """Un jeton portant le sub de `user`, mais signé avec un autre secret."""
    maintenant = datetime.now(timezone.utc)
    jeton = jwt.encode(
        {"sub": str(user.id), "iat": maintenant, "exp": maintenant + timedelta(minutes=30)},
        "un-autre-secret-de-plus-de-32-caracteres", algorithm="HS256",
    )
    return TestClient(app, headers={"Authorization": f"Bearer {jeton}"})


@pytest.mark.parametrize("params", [{}, {"q": "tente"}])
@pytest.mark.parametrize(
    ("qui", "voit_la_tente"),
    [("client_carol", True), ("client", False), ("client_bob", False), ("jeton_falsifie", False)],
)
def test_ac_04_3_proprietaire_voit_ses_objets_indisponibles_sans_creneau(
    request, client: TestClient, carol: User, creer_item, qui: str, voit_la_tente: bool,
    params: dict,
) -> None:
    creer_item(carol, "Tente 2 places", disponible=False)
    appelant = _client_jeton_falsifie(carol) if qui == "jeton_falsifie" else request.getfixturevalue(qui)

    response = appelant.get("/items", params=params)

    assert ("Tente 2 places" in _titres(response)) is voit_la_tente
    if voit_la_tente:
        tente = response.json()["items"][0]
        assert tente["disponible"] is False   # le frontend l'affiche « Indisponible »


# ---------- AC-04.1 : disponibles seulement, les plus récents d'abord ----------

def test_ac_04_1_liste_sans_critere_disponibles_plus_recents_d_abord(
    client: TestClient, alice: User, carol: User, creer_item,
) -> None:
    creer_item(carol, "Tente", disponible=False, publie_le=T0 + timedelta(days=5))
    creer_item(alice, "Vélo", publie_le=T0)
    creer_item(carol, "Perceuse", publie_le=T0 + timedelta(days=1))

    assert _titres(client.get("/items")) == ["Perceuse", "Vélo"]


def test_liste_meme_date_de_publication_departagee_par_id(
    client: TestClient, alice: User, creer_item,
) -> None:
    premier = creer_item(alice, "Premier", publie_le=T0)
    second = creer_item(alice, "Second", publie_le=T0)

    ids = [item["id"] for item in client.get("/items").json()["items"]]

    assert ids == [second.id, premier.id]


# ---------- AC-04.2 : au plus 50 objets, les plus récents ----------

def _publier(db: Session, proprietaire: User, nombre: int, prefixe: str = "Objet") -> list[str]:
    """`nombre` objets disponibles, publiés à une heure d'écart.
    Renvoie leurs titres du plus récent au plus ancien."""
    db.add_all([
        Item(owner_id=proprietaire.id, titre=f"{prefixe} {k:02d}", tarif_jour=1,
             created_at=T0 + timedelta(hours=k))
        for k in range(nombre)
    ])
    db.flush()
    return [f"{prefixe} {k:02d}" for k in reversed(range(nombre))]


def test_ac_04_2_liste_limitee_aux_50_plus_recents(client: TestClient, db: Session, alice: User) -> None:
    attendus = _publier(db, alice, 60)

    corps = client.get("/items").json()

    assert [item["titre"] for item in corps["items"]] == attendus[:50]
    assert corps["tronque"] is True
    assert corps["limite"] == 50


def test_ac_04_2_recherche_limitee_aux_50_plus_recents(
    client: TestClient, db: Session, alice: User,
) -> None:
    attendus = _publier(db, alice, 60, prefixe="Outil")
    _publier(db, alice, 5, prefixe="Tente")

    corps = client.get("/items", params={"q": "outil"}).json()

    assert [item["titre"] for item in corps["items"]] == attendus[:50]
    assert corps["tronque"] is True


def test_liste_exactement_50_non_tronquee(client: TestClient, db: Session, alice: User) -> None:
    _publier(db, alice, 50)

    corps = client.get("/items").json()

    assert len(corps["items"]) == 50
    assert corps["tronque"] is False


# ---------- Performance et confidentialité ----------

def _peupler(db: Session, de: int, a: int) -> None:
    """Chaque objet a son propre propriétaire : sans chargement anticipé,
    chacun coûterait une requête de plus."""
    for k in range(de, a):
        proprietaire = User(email=f"proprio{k}@exemple.fr", display_name=f"Proprio {k}",
                            password_hash="x")
        db.add(proprietaire)
        db.flush()
        db.add(Item(owner_id=proprietaire.id, titre=f"Objet {k}", tarif_jour=1))
    db.flush()


def _compter_requetes(engine: Engine, db: Session, client: TestClient) -> tuple[int, int]:
    db.flush()
    db.expire_all()   # recharger depuis la base, comme le ferait une nouvelle requête
    requetes: list[str] = []

    def compter(conn, cursor, statement, *args) -> None:
        requetes.append(statement)

    event.listen(engine, "before_cursor_execute", compter)
    try:
        nombre_objets = len(client.get("/items").json()["items"])
    finally:
        event.remove(engine, "before_cursor_execute", compter)
    return len(requetes), nombre_objets


def test_liste_nombre_de_requetes_constant(engine: Engine, db: Session, client: TestClient) -> None:
    _peupler(db, 0, 1)
    avec_un, objets = _compter_requetes(engine, db, client)
    assert objets == 1

    _peupler(db, 1, 10)
    avec_dix, objets = _compter_requetes(engine, db, client)
    assert objets == 10

    assert avec_dix == avec_un


def test_liste_ne_revele_aucune_reservation(
    client: TestClient, reservation_bob: dict, item_perceuse: Item,
) -> None:
    items = client.get("/items").json()["items"]

    assert len(items) == 2
    for item in items:
        assert set(item) == {"id", "titre", "description", "tarif_jour", "disponible", "owner"}
        assert set(item["owner"]) == {"id", "display_name"}
