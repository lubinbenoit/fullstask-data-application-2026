# app/routers/items.py
from datetime import date

from fastapi import APIRouter, Path, Response

from app.api.deps import CurrentUser, CurrentUserOptional, DbSession
from app.schemas.item import ItemCreate, ItemDetailRead, ItemListeRead, ItemRead, ItemUpdate
from app.services.item import ItemService

router = APIRouter(prefix="/items", tags=["items"])


# --- Routes publiques ---
# Identité facultative : un visiteur est servi ; un utilisateur connecté voit en plus
# ses propres objets indisponibles (fiche recherche-creneau, AC-04.3).
@router.get("", response_model=ItemListeRead)
def list_items(
    db: DbSession,
    current_user: CurrentUserOptional,
    q: str | None = None,
    date_debut: date | None = None,
    date_fin: date | None = None,
):
    return ItemService(db).rechercher(
        q=q, date_debut=date_debut, date_fin=date_fin,
        current_user_id=current_user.id if current_user else None,
    )


@router.get("/{item_id}", response_model=ItemDetailRead)
def get_item(db: DbSession, item_id: int = Path(ge=1)):
    return ItemService(db).get_detail(item_id)


# --- Routes protégées ---
@router.post("", response_model=ItemRead, status_code=201)
def create_item(payload: ItemCreate, db: DbSession, current_user: CurrentUser):
    return ItemService(db).create(payload, owner_id=current_user.id)


@router.put("/{item_id}", response_model=ItemRead)
def update_item(
    payload: ItemCreate,
    db: DbSession,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    return ItemService(db).replace(item_id, payload, current_user_id=current_user.id)


@router.patch("/{item_id}", response_model=ItemRead)
def patch_item(
    payload: ItemUpdate,
    db: DbSession,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    return ItemService(db).update(item_id, payload, current_user_id=current_user.id)


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(
    db: DbSession,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    ItemService(db).delete(item_id, current_user_id=current_user.id)
    return Response(status_code=204)