# app/repositories/item.py
from datetime import date

from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.item import Item
from app.models.reservation import Reservation
from app.repositories.reservation import chevauchement_actif


class ItemRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def list(self, *, limit: int, search: str | None = None, available_only: bool = False,
             indisponibles_de: int | None = None,
             creneau: tuple[date, date] | None = None,
             exclure_owner_id: int | None = None) -> list[Item]:
        """Les objets du plus récent au plus ancien (l'id départage une même date).

        `indisponibles_de` : avec `available_only`, garde aussi les objets indisponibles
        de cet utilisateur. Le service décide quand le passer.
        `creneau` : exclut les objets ayant une réservation active qui le chevauche.
        `exclure_owner_id` : exclut les objets de cet utilisateur.
        """
        stmt = (
            select(Item)
            .options(joinedload(Item.owner))
            .order_by(Item.created_at.desc(), Item.id.desc())
            .limit(limit)
        )
        if search:
            stmt = stmt.where(Item.titre.ilike(f"%{search}%"))
        if available_only:
            if indisponibles_de is None:
                stmt = stmt.where(Item.disponible.is_(True))
            else:
                stmt = stmt.where(or_(Item.disponible.is_(True), Item.owner_id == indisponibles_de))
        if exclure_owner_id is not None:
            stmt = stmt.where(Item.owner_id != exclure_owner_id)
        if creneau is not None:
            debut, fin = creneau
            stmt = stmt.where(~exists(
                select(Reservation.id).where(
                    Reservation.item_id == Item.id, chevauchement_actif(debut, fin),
                )
            ))
        return list(self.db.scalars(stmt))

    def add(self, item: Item) -> Item:
        self.db.add(item)
        self.db.flush()
        return item

    def delete(self, item: Item) -> None:
        self.db.delete(item)