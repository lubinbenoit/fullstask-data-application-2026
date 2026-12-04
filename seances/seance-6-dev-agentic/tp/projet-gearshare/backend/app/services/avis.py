# app/services/avis.py
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse, ConflitReservation, RessourceIntrouvable
from app.models.avis import Avis
from app.repositories.avis import AvisRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate


class AvisService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AvisRepository(db)
        self.reservations = ReservationRepository(db)

    def creer(self, reservation_id: int, data: AvisCreate, *, current_user_id: int) -> Avis:
        """L'emprunteur note un prêt terminé, une seule fois (US-02)."""
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        if current_user_id != reservation.borrower_id:
            raise AccesRefuse("Seul l'emprunteur peut laisser un avis sur ce prêt")
        if reservation.statut != "terminee":
            raise ConflitReservation("Seul un prêt terminé peut recevoir un avis")
        if self.repo.get_by_reservation(reservation_id) is not None:
            raise ConflitReservation("Un avis a déjà été laissé sur ce prêt")
        try:
            # Point de sauvegarde : si deux envois arrivent en même temps, la contrainte
            # uq_avis_reservation tranche sans casser la transaction de la requête.
            with self.db.begin_nested():
                # reservation= (et non reservation_id=) : la relation Reservation.avis
                # est mise à jour en mémoire des deux côtés.
                return self.repo.add(Avis(reservation=reservation, **data.model_dump()))
        except IntegrityError:
            raise ConflitReservation("Un avis a déjà été laissé sur ce prêt")
