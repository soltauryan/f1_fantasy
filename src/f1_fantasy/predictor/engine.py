"""Points prediction engine using weighted moving averages.

TODO: Replace with ML model (XGBoost/LightGBM) trained on multi-season data
TODO: Add circuit-specific adjustments (street vs. high-speed track weighting)
TODO: Integrate weather forecasts for wet-weather specialist adjustments
TODO: Ingest FP1/FP2/FP3 pace data to refine race-weekend predictions
"""

from __future__ import annotations

from f1_fantasy.models import Constructor, Driver, RacePrediction
from f1_fantasy.scoring import (
    DRIVER_FINISH_STREAK_BONUS,
    DRIVER_QUALI_STREAK_BONUS,
    QUALIFYING_POINTS,
    RACE_POINTS,
)


def _expected_race_points(avg_finish: float) -> float:
    """Estimate race finish points from average finishing position."""
    # Interpolate between scoring positions
    if avg_finish <= 0:
        return 25.0
    if avg_finish >= 20:
        return 0.0

    # Weighted blend: for fractional positions, interpolate
    lower = int(avg_finish)
    upper = lower + 1
    frac = avg_finish - lower
    lower_pts = RACE_POINTS.get(lower, 0)
    upper_pts = RACE_POINTS.get(upper, 0)
    return lower_pts * (1 - frac) + upper_pts * frac


def _expected_quali_points(avg_grid: float) -> float:
    """Estimate qualifying points from average grid position."""
    if avg_grid <= 0:
        return 10.0
    if avg_grid >= 15:
        return 0.0
    lower = int(avg_grid)
    upper = lower + 1
    frac = avg_grid - lower
    lower_pts = QUALIFYING_POINTS.get(lower, 0)
    upper_pts = QUALIFYING_POINTS.get(upper, 0)
    return lower_pts * (1 - frac) + upper_pts * frac


def predict_driver_points(driver: Driver, features: dict) -> RacePrediction:
    """Predict fantasy points for a driver in the next race.

    Uses weighted moving average of historical features.
    """
    breakdown: dict[str, float] = {}

    # Race finish points
    avg_finish = features.get("avg_finish", 15.0)
    race_pts = _expected_race_points(avg_finish)
    breakdown["race_finish"] = race_pts

    # Qualifying points
    avg_grid = features.get("avg_grid", 15.0)
    quali_pts = _expected_quali_points(avg_grid)
    breakdown["qualifying"] = quali_pts

    # Position gained (expected)
    avg_gained = features.get("avg_positions_gained", 0.0)
    gained_pts = max(avg_gained, 0)
    breakdown["positions_gained"] = gained_pts

    # DNF risk (expected penalty)
    dnf_rate = features.get("dnf_rate", 0.0)
    dnf_expected = dnf_rate * -20
    breakdown["dnf_risk"] = dnf_expected

    # Streak bonus expectation
    streak_pts = 0.0
    if features.get("quali_top10_rate", 0) >= 0.8:
        streak_pts += DRIVER_QUALI_STREAK_BONUS * features["quali_top10_rate"]
    if features.get("finish_top10_rate", 0) >= 0.8:
        streak_pts += DRIVER_FINISH_STREAK_BONUS * features["finish_top10_rate"]
    breakdown["streak_bonus"] = streak_pts

    total = sum(breakdown.values())

    return RacePrediction(
        entity_id=driver.id,
        entity_name=driver.name,
        entity_type="driver",
        predicted_points=round(total, 1),
        breakdown=breakdown,
    )


def predict_constructor_points(
    constructor: Constructor,
    driver_predictions: list[RacePrediction],
) -> RacePrediction:
    """Predict constructor points based on its drivers' predictions.

    Constructor score ≈ sum of both drivers' race finish points
    + constructor qualifying bonus + pit stop expectation.
    """
    driver_total = sum(p.predicted_points for p in driver_predictions)

    # TODO: derive from actual driver grid predictions and Q-session progression
    constructor_quali = 5.0  # conservative middle estimate

    # TODO: use team-specific historical pit stop times for better estimates
    pit_estimate = 4.0

    total = driver_total + constructor_quali + pit_estimate

    return RacePrediction(
        entity_id=constructor.id,
        entity_name=constructor.name,
        entity_type="constructor",
        predicted_points=round(total, 1),
        breakdown={
            "driver_points_sum": driver_total,
            "constructor_qualifying": constructor_quali,
            "pit_stop_estimate": pit_estimate,
        },
    )
