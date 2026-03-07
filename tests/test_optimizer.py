"""Tests for ILP team optimizer."""

from f1_fantasy.models import Constructor, Driver, RacePrediction
from f1_fantasy.optimizer.solver import optimize_team


def _make_drivers(n: int = 10) -> list[Driver]:
    """Create test drivers with varying prices."""
    return [
        Driver(
            id=i,
            name=f"Driver {i}",
            team=f"Team {i % 5}",
            price=3.0 + i * 1.5,  # 4.5, 6, 7.5, ..., 18
        )
        for i in range(1, n + 1)
    ]


def _make_constructors(n: int = 5) -> list[Constructor]:
    return [
        Constructor(
            id=100 + i,
            name=f"Constructor {i}",
            price=8.0 + i * 3.0,  # 11, 14, 17, 20, 23
        )
        for i in range(1, n + 1)
    ]


def _make_predictions(drivers, constructors) -> dict[int, RacePrediction]:
    preds = {}
    for d in drivers:
        # Higher-priced drivers get more predicted points
        preds[d.id] = RacePrediction(
            entity_id=d.id,
            entity_name=d.name,
            entity_type="driver",
            predicted_points=d.price * 2,
        )
    for c in constructors:
        preds[c.id] = RacePrediction(
            entity_id=c.id,
            entity_name=c.name,
            entity_type="constructor",
            predicted_points=c.price * 1.5,
        )
    return preds


class TestOptimizer:
    def test_returns_valid_team(self):
        drivers = _make_drivers()
        constructors = _make_constructors()
        predictions = _make_predictions(drivers, constructors)

        results = optimize_team(drivers, constructors, predictions)
        assert len(results) == 1

        team = results[0].team
        assert len(team.drivers) == 5
        assert len(team.constructors) == 2
        assert team.total_cost <= 100.0

    def test_selects_turbo_under_price_cap(self):
        drivers = _make_drivers()
        constructors = _make_constructors()
        predictions = _make_predictions(drivers, constructors)

        results = optimize_team(drivers, constructors, predictions)
        team = results[0].team

        assert team.turbo_driver_id is not None
        turbo = team.turbo_driver
        assert turbo is not None
        assert turbo.price < 20.0

    def test_top_n_returns_distinct_teams(self):
        drivers = _make_drivers()
        constructors = _make_constructors()
        predictions = _make_predictions(drivers, constructors)

        results = optimize_team(drivers, constructors, predictions, top_n=3)
        assert len(results) >= 2  # at least 2 distinct teams

        # Each team should be different
        selections = []
        for r in results:
            ids = frozenset(
                [d.id for d in r.team.drivers] + [c.id for c in r.team.constructors]
            )
            selections.append(ids)

        assert len(set(selections)) == len(selections), "Teams should be distinct"

    def test_budget_constraint(self):
        drivers = _make_drivers()
        constructors = _make_constructors()
        predictions = _make_predictions(drivers, constructors)

        # Tight budget
        results = optimize_team(drivers, constructors, predictions, budget=60.0)
        if results:
            assert results[0].team.total_cost <= 60.0

    def test_excluded_drivers(self):
        drivers = _make_drivers()
        constructors = _make_constructors()
        predictions = _make_predictions(drivers, constructors)

        results = optimize_team(
            drivers, constructors, predictions,
            excluded_driver_ids=[1, 2, 3],
        )
        team = results[0].team
        selected_ids = {d.id for d in team.drivers}
        assert selected_ids.isdisjoint({1, 2, 3})
