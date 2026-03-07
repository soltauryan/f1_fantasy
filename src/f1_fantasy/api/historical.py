"""FastF1 wrapper for historical race data."""

from __future__ import annotations

from pathlib import Path

import fastf1
import pandas as pd

from f1_fantasy.config import FASTF1_CACHE_DIR


def _ensure_cache() -> None:
    """Enable FastF1 cache."""
    Path(FASTF1_CACHE_DIR).mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(FASTF1_CACHE_DIR))


def get_race_results(year: int, round_num: int | None = None, gp_name: str | None = None) -> pd.DataFrame:
    """Get race results for a given event.

    Args:
        year: Season year.
        round_num: Round number (1-indexed).
        gp_name: Grand Prix name (e.g. 'Bahrain').

    Returns:
        DataFrame with columns: DriverNumber, Abbreviation, TeamName,
        GridPosition, Position, Status, Points.
    """
    _ensure_cache()
    event = round_num if round_num else gp_name
    session = fastf1.get_session(year, event, "R")
    session.load()

    results = session.results[
        ["DriverNumber", "Abbreviation", "TeamName", "GridPosition", "Position", "Status", "Points"]
    ].copy()
    results["Year"] = year
    results["Round"] = session.event["RoundNumber"]
    return results


def get_qualifying_results(year: int, round_num: int | None = None, gp_name: str | None = None) -> pd.DataFrame:
    """Get qualifying results for a given event."""
    _ensure_cache()
    event = round_num if round_num else gp_name
    session = fastf1.get_session(year, event, "Q")
    session.load()

    results = session.results[
        ["DriverNumber", "Abbreviation", "TeamName", "Position"]
    ].copy()
    results["Year"] = year
    results["Round"] = session.event["RoundNumber"]
    return results


def get_sprint_results(year: int, round_num: int | None = None, gp_name: str | None = None) -> pd.DataFrame | None:
    """Get sprint results. Returns None if no sprint at this event."""
    _ensure_cache()
    event = round_num if round_num else gp_name
    try:
        session = fastf1.get_session(year, event, "S")
        session.load()
    except Exception:
        return None

    results = session.results[
        ["DriverNumber", "Abbreviation", "TeamName", "GridPosition", "Position", "Status", "Points"]
    ].copy()
    results["Year"] = year
    results["Round"] = session.event["RoundNumber"]
    return results


def get_season_calendar(year: int) -> pd.DataFrame:
    """Get the event schedule for a season."""
    _ensure_cache()
    schedule = fastf1.get_event_schedule(year)
    return schedule


def get_recent_results(year: int, last_n_rounds: int = 5) -> list[pd.DataFrame]:
    """Get race results for the last N rounds of the season."""
    _ensure_cache()
    schedule = fastf1.get_event_schedule(year)
    # Filter to completed rounds (those with session dates in the past)
    completed = schedule[schedule["EventFormat"] != "testing"]

    results = []
    rounds = completed["RoundNumber"].tolist()
    for rnd in rounds[-last_n_rounds:]:
        if rnd == 0:
            continue
        try:
            results.append(get_race_results(year, round_num=rnd))
        except Exception:
            continue
    return results
