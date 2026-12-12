# app/schemas/reservation.py
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.schemas.item import ItemResumeRead
from app.schemas.user import OwnerRead

# Les statuts acceptés par le filtre de l'historique : toute autre valeur donne un 422.
StatutReservation = Literal["active", "terminee", "annulee"]


class ReservationCreate(BaseModel):
    item_id: int = Field(ge=1)
    date_debut: date
    date_fin: date

    @model_validator(mode="after")
    def dates_coherentes(self):
        if self.date_fin <= self.date_debut:
            raise ValueError("date_fin doit être postérieure à date_debut")
        return self


class ReservationUpdate(BaseModel):
    statut: Literal["annulee"]


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    item_id: int
    date_debut: date
    date_fin: date
    statut: str
    # Lu sur la relation Reservation.avis, jamais renvoyé tel quel (pas d'auteur exposé).
    avis: Any = Field(default=None, exclude=True)

    @computed_field
    @property
    def a_un_avis(self) -> bool:
        return self.avis is not None


# ---------- Historique (fiche historique, US-01, US-02, US-04) ----------

class _LigneHistorique(BaseModel):
    id: int
    item: ItemResumeRead
    date_debut: date
    date_fin: date
    statut: StatutReservation


class EmpruntRead(_LigneHistorique):
    """Une réservation où je suis l'emprunteur : l'autre partie est le prêteur."""
    preteur: OwnerRead
    avis_a_laisser: bool


class PretRead(_LigneHistorique):
    """Une réservation sur un de mes objets : l'autre partie est l'emprunteur."""
    emprunteur: OwnerRead
    a_cloturer: bool


class HistoriqueRead(BaseModel):
    emprunts: list[EmpruntRead]
    prets: list[PretRead]
    emprunts_tronques: bool   # vrai s'il existe plus de `limite` emprunts
    prets_tronques: bool
    limite: int
