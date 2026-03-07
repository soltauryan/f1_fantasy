"""Pydantic data models for F1 Fantasy."""

from __future__ import annotations

from pydantic import BaseModel


class Driver(BaseModel):
    """A driver available in F1 Fantasy."""

    id: int
    name: str
    team: str
    price: float
    season_points: float = 0.0
    is_active: bool = True

    @property
    def short_name(self) -> str:
        parts = self.name.split()
        return parts[-1].upper()[:3] if parts else ""


class Constructor(BaseModel):
    """A constructor (team) available in F1 Fantasy."""

    id: int
    name: str
    price: float
    season_points: float = 0.0


class FantasyTeam(BaseModel):
    """A selected fantasy team."""

    drivers: list[Driver]
    constructors: list[Constructor]
    turbo_driver_id: int | None = None

    @property
    def total_cost(self) -> float:
        return sum(d.price for d in self.drivers) + sum(
            c.price for c in self.constructors
        )

    @property
    def turbo_driver(self) -> Driver | None:
        if self.turbo_driver_id is None:
            return None
        return next(
            (d for d in self.drivers if d.id == self.turbo_driver_id), None
        )


class RacePrediction(BaseModel):
    """Predicted fantasy points for a driver or constructor at a race."""

    entity_id: int
    entity_name: str
    entity_type: str  # "driver" or "constructor"
    predicted_points: float
    breakdown: dict[str, float] = {}


class LeagueEntry(BaseModel):
    """A league participant."""

    team_name: str
    player_name: str
    total_points: float
    rank: int
