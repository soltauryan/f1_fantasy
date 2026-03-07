"""ILP team optimizer using OR-Tools CP-SAT solver.

Selects 5 drivers + 2 constructors to maximize predicted points
subject to a budget constraint and turbo driver rules.

TODO: Multi-race planning — optimize across upcoming races with price change forecasts
TODO: Chip strategy — model Wildcard, Limitless, etc. and recommend optimal timing
TODO: Transfer planning — minimize -10pt penalty while maximizing weekly gain
TODO: Monte Carlo simulation — confidence intervals on team scores
TODO: Differential picks — factor in ownership % for low-owned high-upside players
"""

from __future__ import annotations

from dataclasses import dataclass

from ortools.sat.python import cp_model

from f1_fantasy.config import BUDGET, MAX_CONSTRUCTORS, MAX_DRIVERS, TURBO_PRICE_CAP
from f1_fantasy.models import Constructor, Driver, FantasyTeam, RacePrediction


@dataclass
class OptimalTeam:
    """Result from the optimizer."""

    team: FantasyTeam
    predicted_points: float
    turbo_predicted_points: float  # points with turbo driver doubled


def optimize_team(
    drivers: list[Driver],
    constructors: list[Constructor],
    predictions: dict[int, RacePrediction],
    budget: float = BUDGET,
    top_n: int = 1,
    excluded_driver_ids: list[int] | None = None,
    excluded_constructor_ids: list[int] | None = None,
) -> list[OptimalTeam]:
    """Find the top-N optimal fantasy teams using ILP.

    Args:
        drivers: Available drivers.
        constructors: Available constructors.
        predictions: Mapping of entity ID → RacePrediction.
        budget: Budget cap in millions.
        top_n: Number of distinct optimal teams to return.
        excluded_driver_ids: Driver IDs to exclude.
        excluded_constructor_ids: Constructor IDs to exclude.

    Returns:
        List of OptimalTeam results, sorted by predicted points descending.
    """
    excluded_d = set(excluded_driver_ids or [])
    excluded_c = set(excluded_constructor_ids or [])

    active_drivers = [d for d in drivers if d.id not in excluded_d and d.is_active]
    active_constructors = [c for c in constructors if c.id not in excluded_c]

    results: list[OptimalTeam] = []
    prev_selections: list[set[int]] = []

    for _ in range(top_n):
        result = _solve_once(
            active_drivers, active_constructors, predictions,
            budget, prev_selections,
        )
        if result is None:
            break
        results.append(result)
        # Track selection to forbid duplicates
        selected_ids = {d.id for d in result.team.drivers} | {c.id for c in result.team.constructors}
        prev_selections.append(selected_ids)

    return results


def _solve_once(
    drivers: list[Driver],
    constructors: list[Constructor],
    predictions: dict[int, RacePrediction],
    budget: float,
    prev_selections: list[set[int]],
) -> OptimalTeam | None:
    """Solve a single ILP instance."""
    model = cp_model.CpModel()

    # Scale prices/points to integers (multiply by 10 for 0.1M precision)
    SCALE = 10

    # Decision variables
    d_vars = {d.id: model.new_bool_var(f"d_{d.id}") for d in drivers}
    c_vars = {c.id: model.new_bool_var(f"c_{c.id}") for c in constructors}
    turbo_vars = {d.id: model.new_bool_var(f"turbo_{d.id}") for d in drivers}

    # Exactly 5 drivers
    model.add(sum(d_vars.values()) == MAX_DRIVERS)

    # Exactly 2 constructors
    model.add(sum(c_vars.values()) == MAX_CONSTRUCTORS)

    # Budget constraint
    budget_scaled = int(budget * SCALE)
    cost_expr = (
        sum(int(d.price * SCALE) * d_vars[d.id] for d in drivers)
        + sum(int(c.price * SCALE) * c_vars[c.id] for c in constructors)
    )
    model.add(cost_expr <= budget_scaled)

    # Exactly one turbo driver
    model.add(sum(turbo_vars.values()) == 1)

    # Turbo driver must be selected
    for d in drivers:
        model.add(turbo_vars[d.id] <= d_vars[d.id])

    # Turbo driver must cost < $20M
    for d in drivers:
        if d.price >= TURBO_PRICE_CAP:
            model.add(turbo_vars[d.id] == 0)

    # Forbid previous selections (at least one different pick)
    for prev in prev_selections:
        prev_driver_ids = [did for did in prev if did in d_vars]
        prev_constructor_ids = [cid for cid in prev if cid in c_vars]
        overlap = (
            [d_vars[did] for did in prev_driver_ids]
            + [c_vars[cid] for cid in prev_constructor_ids]
        )
        if overlap:
            model.add(sum(overlap) <= len(overlap) - 1)

    # Objective: maximize predicted points (with turbo doubling)
    POINTS_SCALE = 100  # scale to integer
    obj_terms = []
    for d in drivers:
        pred = predictions.get(d.id)
        pts = int((pred.predicted_points if pred else 0) * POINTS_SCALE)
        # Base points for selection
        obj_terms.append(pts * d_vars[d.id])
        # Extra points for turbo (doubles = add another copy)
        obj_terms.append(pts * turbo_vars[d.id])

    for c in constructors:
        pred = predictions.get(c.id)
        pts = int((pred.predicted_points if pred else 0) * POINTS_SCALE)
        obj_terms.append(pts * c_vars[c.id])

    model.maximize(sum(obj_terms))

    # Solve
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10
    status = solver.solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    # Extract solution
    selected_drivers = [d for d in drivers if solver.value(d_vars[d.id]) == 1]
    selected_constructors = [c for c in constructors if solver.value(c_vars[c.id]) == 1]
    turbo_id = next(
        (d.id for d in drivers if solver.value(turbo_vars[d.id]) == 1),
        None,
    )

    team = FantasyTeam(
        drivers=selected_drivers,
        constructors=selected_constructors,
        turbo_driver_id=turbo_id,
    )

    # Calculate actual predicted points
    base_pts = sum(
        predictions.get(d.id, RacePrediction(
            entity_id=d.id, entity_name=d.name, entity_type="driver", predicted_points=0,
        )).predicted_points
        for d in selected_drivers
    ) + sum(
        predictions.get(c.id, RacePrediction(
            entity_id=c.id, entity_name=c.name, entity_type="constructor", predicted_points=0,
        )).predicted_points
        for c in selected_constructors
    )

    turbo_bonus = 0.0
    if turbo_id:
        turbo_pred = predictions.get(turbo_id)
        if turbo_pred:
            turbo_bonus = turbo_pred.predicted_points

    return OptimalTeam(
        team=team,
        predicted_points=round(base_pts, 1),
        turbo_predicted_points=round(base_pts + turbo_bonus, 1),
    )
