# app/services/item.py
from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import (
    AccesRefuse, ConflitReservation, CreneauInvalide, RessourceIntrouvable,
)
from app.models.item import Item
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemDetailRead, ItemListeRead, ItemRead, ItemUpdate

# Nombre maximal d'objets renvoyés par la liste (fiche recherche-creneau, AC-04.2).
LIMITE_LISTE_ITEMS = 50


class ItemService:
    def __init__(self, db: Session):
        self.repo = ItemRepository(db)
        self.avis = AvisRepository(db)

    def get_or_404(self, item_id: int) -> Item:
        item = self.repo.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def _get_owned_or_403(self, item_id: int, current_user_id: int) -> Item:
        """404 si l'item n'existe pas, 403 si l'utilisateur n'en est pas propriétaire."""
        item = self.get_or_404(item_id)
        if item.owner_id != current_user_id:
            raise AccesRefuse("Vous n'êtes pas le propriétaire de ce matériel")
        return item

    def get_detail(self, item_id: int) -> ItemDetailRead:
        """L'annonce et la réputation de son propriétaire, calculée à la lecture."""
        item = self.get_or_404(item_id)
        moyenne, nombre = self.avis.reputation(item.owner_id)
        donnees = ItemRead.model_validate(item).model_dump()
        donnees["owner"] |= {
            "note_moyenne": round(moyenne, 1) if moyenne is not None else None,
            "nb_avis": nombre,
        }
        return ItemDetailRead.model_validate(donnees)

    def create(self, data: ItemCreate, owner_id: int) -> Item:
        item = Item(**data.model_dump(), owner_id=owner_id)
        return self.repo.add(item)

    @staticmethod
    def _valider_creneau(date_debut: date | None, date_fin: date | None) -> tuple[date, date] | None:
        """Le créneau de la recherche, ou None sans créneau. Un seul message, le premier qui
        échoue dans l'ordre de la fiche : incomplet, incohérent, passé."""
        if date_debut is None and date_fin is None:
            return None
        if date_debut is None or date_fin is None:
            raise CreneauInvalide("Indiquez une date de début et une date de fin.")
        if date_fin <= date_debut:
            raise CreneauInvalide("La date de fin doit être après la date de début.")
        if date_debut < date.today():
            raise CreneauInvalide("Le créneau ne peut pas commencer avant aujourd'hui.")
        return date_debut, date_fin

    def rechercher(self, *, q: str | None = None, date_debut: date | None = None,
                   date_fin: date | None = None,
                   current_user_id: int | None = None) -> ItemListeRead:
        """Les objets disponibles, les plus récents d'abord, au plus LIMITE_LISTE_ITEMS.

        Avec un créneau : seulement les objets sans réservation active qui le chevauche,
        et pas ceux de l'utilisateur identifié, qui ne réserve pas son propre matériel
        (AC-01.5). Sans créneau, un utilisateur identifié voit aussi ses propres objets indisponibles
        (AC-04.3), pour pouvoir les retrouver et les remettre en disponible.
        """
        creneau = self._valider_creneau(date_debut, date_fin)
        lignes = self.repo.list(
            limit=LIMITE_LISTE_ITEMS + 1, search=q, available_only=True,
            indisponibles_de=current_user_id if creneau is None else None,
            creneau=creneau,
            exclure_owner_id=current_user_id if creneau is not None else None,
        )
        return ItemListeRead(
            items=[ItemRead.model_validate(item) for item in lignes[:LIMITE_LISTE_ITEMS]],
            tronque=len(lignes) > LIMITE_LISTE_ITEMS,
            limite=LIMITE_LISTE_ITEMS,
        )

    def update(self, item_id: int, data: ItemUpdate, *, current_user_id: int) -> Item:
        item = self._get_owned_or_403(item_id, current_user_id)
        for champ, valeur in data.model_dump(exclude_unset=True).items():
            setattr(item, champ, valeur)
        return item

    def delete(self, item_id: int, *, current_user_id: int) -> None:
        item = self._get_owned_or_403(item_id, current_user_id)
        # Les réservations (même annulées) font partie de l'historique : on ne les efface pas.
        if item.reservations:
            raise ConflitReservation(
                "Ce matériel a des réservations : passez-le en indisponible plutôt que de le supprimer"
            )
        self.repo.delete(item)

    def replace(self, item_id: int, data: ItemCreate, *, current_user_id: int) -> Item:
        item = self._get_owned_or_403(item_id, current_user_id)
        for champ, valeur in data.model_dump().items():
            setattr(item, champ, valeur)
        return item