"""Feature engineering from historical race data.

TODO: Add circuit-specific features (track type, historical performance per circuit)
TODO: Add teammate head-to-head qualifying stats
TODO: Add overtake probability per circuit from historical data
TODO: Add price change momentum (PPM trend) as a feature
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def rolling_average_position(
    positions: list[float | None],
    window: int = 5,
) -> float:
    """Compute rolling average finishing position, ignoring None (DNFs)."""
    valid = [p for p in positions if p is not None]
    if not valid:
        return 15.0  # pessimistic default
    recent = valid[-window:]
    return float(np.mean(recent))


def dnf_rate(statuses: list[str], window: int = 10) -> float:
    """Fraction of recent races where driver DNF'd."""
    recent = statuses[-window:]
    if not recent:
        return 0.0
    dnfs = sum(1 for s in recent if "Finished" not in s and s not in ("", "+1 Lap", "+2 Laps", "+3 Laps"))
    return dnfs / len(recent)


def quali_top10_rate(positions: list[int | None], window: int = 5) -> float:
    """Fraction of recent qualifyings where driver was top-10."""
    recent = positions[-window:]
    if not recent:
        return 0.0
    top10 = sum(1 for p in recent if p is not None and p <= 10)
    return top10 / len(recent)


def finish_top10_rate(positions: list[int | None], window: int = 5) -> float:
    """Fraction of recent races where driver finished top-10."""
    recent = positions[-window:]
    if not recent:
        return 0.0
    top10 = sum(1 for p in recent if p is not None and p <= 10)
    return top10 / len(recent)


def positions_gained_avg(
    grid_positions: list[int | None],
    finish_positions: list[int | None],
    window: int = 5,
) -> float:
    """Average positions gained per race."""
    gains = []
    for g, f in zip(grid_positions[-window:], finish_positions[-window:]):
        if g is not None and f is not None:
            gains.append(g - f)
    return float(np.mean(gains)) if gains else 0.0


def build_driver_features(results: list[pd.DataFrame], abbreviation: str) -> dict:
    """Build feature dict for a driver from historical race results.

    Args:
        results: List of race result DataFrames (chronological order).
        abbreviation: Driver abbreviation (e.g. "VER").

    Returns:
        Dict of feature values.
    """
    race_positions: list[float | None] = []
    grid_positions: list[int | None] = []
    statuses: list[str] = []

    for df in results:
        driver_rows = df[df["Abbreviation"] == abbreviation]
        if driver_rows.empty:
            continue
        row = driver_rows.iloc[0]

        pos = row.get("Position")
        grid = row.get("GridPosition")
        status = str(row.get("Status", ""))

        pos_val = None if pd.isna(pos) else float(pos)
        grid_val = None if pd.isna(grid) else int(grid)

        race_positions.append(pos_val)
        grid_positions.append(grid_val)
        statuses.append(status)

    finish_positions = [int(p) if p is not None else None for p in race_positions]

    return {
        "avg_finish": rolling_average_position(race_positions),
        "avg_grid": rolling_average_position([float(g) if g else None for g in grid_positions]),
        "dnf_rate": dnf_rate(statuses),
        "quali_top10_rate": quali_top10_rate(
            [int(g) if g is not None else None for g in grid_positions]
        ),
        "finish_top10_rate": finish_top10_rate(finish_positions),
        "avg_positions_gained": positions_gained_avg(
            [int(g) if g is not None else None for g in grid_positions],
            finish_positions,
        ),
        "recent_finish_positions": finish_positions[-5:],
        "recent_quali_positions": [
            int(g) if g is not None else None for g in grid_positions[-5:]
        ],
        "races_counted": len(race_positions),
    }
