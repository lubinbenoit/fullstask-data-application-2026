# tests/test_identification_facultative.py
# Feature « recherche par créneau », étape 1 du plan : identification facultative.
# La recherche est publique, mais elle doit reconnaître un utilisateur connecté (AC-01.5)
# et traiter un jeton invalide ou expiré comme une visite anonyme (AC-01.12).
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional
from app.core.config import settings
from app.core.security import create_access_token
from app.models import User


def _jeton(user_id: int | str, *, secret: str | None = None,
           expire_dans: timedelta = timedelta(minutes=30), avec_exp: bool = True) -> str:
    maintenant = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": maintenant}
    if avec_exp:
        payload["exp"] = maintenant + expire_dans
    return jwt.encode(payload, secret or settings.jwt_secret, algorithm="HS256")


def test_identification_sans_jeton_renvoie_none(db: Session, alice: User):
    # Alice existe : sans jeton, on ne doit pas pour autant la reconnaître.
    assert get_current_user_optional(None, db) is None


def test_identification_jeton_valide_renvoie_l_utilisateur(db: Session, alice: User):
    assert get_current_user_optional(create_access_token(alice.id), db) == alice


def test_identification_jeton_expire_renvoie_none(db: Session, alice: User):
    jeton = _jeton(alice.id, expire_dans=timedelta(minutes=-1))
    assert get_current_user_optional(jeton, db) is None


def test_identification_jeton_mal_signe_renvoie_none(db: Session, alice: User):
    # Le sub est celui d'Alice, mais la signature ne vient pas du serveur :
    # on ne doit pas pouvoir se faire passer pour Alice.
    jeton = _jeton(alice.id, secret="un-autre-secret-de-plus-de-32-caracteres")
    assert get_current_user_optional(jeton, db) is None


def test_identification_jeton_sans_exp_renvoie_none(db: Session, alice: User):
    assert get_current_user_optional(_jeton(alice.id, avec_exp=False), db) is None


def test_identification_jeton_sub_non_numerique_renvoie_none(db: Session, alice: User):
    # Bien signé, mais le sub n'est pas un identifiant : ValueError, traité comme un visiteur
    # (revue, défaut 1 : sans ce test, retirer ValueError laissait la suite verte).
    assert get_current_user_optional(_jeton("abc"), db) is None


def test_identification_jeton_illisible_renvoie_none(db: Session):
    assert get_current_user_optional("abc", db) is None


def test_identification_utilisateur_inexistant_renvoie_none(db: Session, alice: User):
    assert get_current_user_optional(create_access_token(alice.id + 1000), db) is None
