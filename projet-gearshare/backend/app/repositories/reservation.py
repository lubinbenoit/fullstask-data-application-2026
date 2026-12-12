# app/repositories/reservation.py
from datetime import date

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.item import Item
from app.models.reservation import Reservation


def chevauchement_actif(debut: date, fin: date):
    """LA règle de chevauchement, écrite une seule fois (réservation et recherche).

    Une réservation active bloque [debut, fin[ : le jour de fin est le jour du retour,
    il ne bloque pas une réservation qui commence ce jour-là.
    """
    return and_(
        Reservation.statut == "active",
        Reservation.date_debut < fin,
        Reservation.date_fin > debut,
    )


class ReservationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def find_chevauchements(self, item_id: int, debut: date, fin: date) -> list[Reservation]:
        stmt = select(Reservation).where(
            Reservation.item_id == item_id, chevauchement_actif(debut, fin),
        )
        return list(self.db.scalars(stmt))

    def _historique(self, statut: str | None, limit: int):
        """Base des listes de l'historique : tri, limite, et liens chargés d'emblée (pas de N+1)."""
        stmt = (
            select(Reservation)
            .options(
                joinedload(Reservation.item).joinedload(Item.owner),
                joinedload(Reservation.borrower),
                joinedload(Reservation.avis),
            )
            .order_by(Reservation.date_debut.desc(), Reservation.id.desc())
            .limit(limit)
        )
        if statut is not None:
            stmt = stmt.where(Reservation.statut == statut)
        return stmt

    def list_emprunts(self, borrower_id: int, *, statut: str | None = None,
                      limit: int) -> list[Reservation]:
        stmt = self._historique(statut, limit).where(Reservation.borrower_id == borrower_id)
        return list(self.db.scalars(stmt))

    def list_prets(self, owner_id: int, *, statut: str | None = None,
                   limit: int) -> list[Reservation]:
        stmt = (
            self._historique(statut, limit)
            .join(Item, Reservation.item_id == Item.id)
            .where(Item.owner_id == owner_id)
        )
        return list(self.db.scalars(stmt))

    def add(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.flush()
        self.db.refresh(reservation)
        return reservation

    # Pas de lecture « toutes les réservations » : chaque liste est restreinte à un
    # utilisateur, pour qu'aucun appel ne puisse exposer les réservations d'autrui.
    def list_concernant(self, user_id: int, *, skip: int = 0, limit: int = 20,
                        item_id: int | None = None) -> list[Reservation]:
        """Réservations dont `user_id` est l'emprunteur ou le propriétaire de l'objet."""
        stmt = (
            select(Reservation)
            .join(Item, Reservation.item_id == Item.id)
            .where(or_(Reservation.borrower_id == user_id, Item.owner_id == user_id))
            .options(joinedload(Reservation.avis))
            .order_by(Reservation.id)
            .offset(skip)
            .limit(limit)
        )
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        return list(self.db.scalars(stmt))