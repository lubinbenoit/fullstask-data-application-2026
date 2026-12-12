# app/services/reservation.py
from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse, ConflitReservation, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository
from app.schemas.reservation import (
    EmpruntRead,
    HistoriqueRead,
    PretRead,
    ReservationCreate,
)

# Nombre maximal de lignes par liste de l'historique, tant que la pagination est hors périmètre.
LIMITE_HISTORIQUE = 50


def pret_commence(reservation: Reservation, aujourd_hui: date) -> bool:
    """Un prêt a commencé à partir de sa date de début (règle de la clôture et de « à clôturer »)."""
    return reservation.date_debut <= aujourd_hui


class ReservationService:
    def __init__(self, db: Session) -> None:
        self.repo = ReservationRepository(db)
        self.items = ItemRepository(db)
        self.users = UserRepository(db)

    def get_or_404(self, reservation_id: int) -> Reservation:
        reservation = self.repo.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        return reservation

    def consulter(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        """Une réservation n'est visible que par son emprunteur et le propriétaire de l'objet."""
        reservation = self.get_or_404(reservation_id)
        if current_user_id not in (reservation.borrower_id, reservation.item.owner_id):
            raise AccesRefuse("Vous n'avez pas accès à cette réservation")
        return reservation

    def list(self, *, current_user_id: int, skip: int = 0, limit: int = 20,
             item_id: int | None = None) -> list[Reservation]:
        """Seules les réservations dont l'utilisateur est l'emprunteur ou le propriétaire."""
        return self.repo.list_concernant(current_user_id, skip=skip, limit=limit, item_id=item_id)

    def create(self, data: ReservationCreate, borrower_id: int) -> Reservation:
        item = self.items.get(data.item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {data.item_id} introuvable")
        if self.users.get(borrower_id) is None:
            raise RessourceIntrouvable(f"Utilisateur {borrower_id} introuvable")
        if item.owner_id == borrower_id:
            raise AccesRefuse("Vous ne pouvez pas réserver votre propre matériel")
        if not item.disponible:
            raise ConflitReservation("Ce matériel n'est pas disponible")
        if self.repo.find_chevauchements(data.item_id, data.date_debut, data.date_fin):
            raise ConflitReservation("Ce créneau est déjà réservé")
        return self.repo.add(
            Reservation(**data.model_dump(), borrower_id=borrower_id, statut="active")
        )

    def cancel(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.get_or_404(reservation_id)
        # Annulation autorisée à l'emprunteur et au propriétaire du matériel
        if current_user_id not in (reservation.borrower_id, reservation.item.owner_id):
            raise AccesRefuse("Vous ne pouvez pas annuler cette réservation")
        if reservation.statut != "active":
            raise ConflitReservation("Seule une réservation active peut être annulée")
        reservation.statut = "annulee"
        return reservation

    def cloturer(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        """Le propriétaire de l'objet déclare le prêt terminé (US-01)."""
        reservation = self.get_or_404(reservation_id)
        if current_user_id != reservation.item.owner_id:
            raise AccesRefuse("Seul le propriétaire du matériel peut clôturer ce prêt")
        if reservation.statut != "active":
            raise ConflitReservation("Seul un prêt actif peut être clôturé")
        if not pret_commence(reservation, date.today()):
            raise ConflitReservation("Ce prêt n'a pas encore commencé")
        reservation.statut = "terminee"
        return reservation

    def historique(self, *, current_user_id: int, statut: str | None = None) -> HistoriqueRead:
        """Mes emprunts et mes prêts, du plus récent au plus ancien, 50 au plus par liste."""
        aujourd_hui = date.today()
        # On lit une ligne de plus que la limite pour savoir si la liste est tronquée.
        emprunts = self.repo.list_emprunts(
            current_user_id, statut=statut, limit=LIMITE_HISTORIQUE + 1
        )
        prets = self.repo.list_prets(current_user_id, statut=statut, limit=LIMITE_HISTORIQUE + 1)
        return HistoriqueRead(
            emprunts=[
                EmpruntRead(
                    id=r.id, item=r.item, date_debut=r.date_debut, date_fin=r.date_fin,
                    statut=r.statut, preteur=r.item.owner,
                    avis_a_laisser=r.statut == "terminee" and r.avis is None,
                )
                for r in emprunts[:LIMITE_HISTORIQUE]
            ],
            prets=[
                PretRead(
                    id=r.id, item=r.item, date_debut=r.date_debut, date_fin=r.date_fin,
                    statut=r.statut, emprunteur=r.borrower,
                    a_cloturer=r.statut == "active" and pret_commence(r, aujourd_hui),
                )
                for r in prets[:LIMITE_HISTORIQUE]
            ],
            emprunts_tronques=len(emprunts) > LIMITE_HISTORIQUE,
            prets_tronques=len(prets) > LIMITE_HISTORIQUE,
            limite=LIMITE_HISTORIQUE,
        )
