"""F1 Fantasy 2026 scoring rules as pure functions."""

from __future__ import annotations

# ── Points tables ──────────────────────────────────────────────────────

RACE_POINTS = {
    1: 25, 2: 18, 3: 15, 4: 12, 5: 10,
    6: 8, 7: 6, 8: 4, 9: 2, 10: 1,
}

SPRINT_POINTS = {
    1: 8, 2: 7, 3: 6, 4: 5, 5: 4,
    6: 3, 7: 2, 8: 1,
}

QUALIFYING_POINTS = {
    1: 10, 2: 9, 3: 8, 4: 7, 5: 6,
    6: 5, 7: 4, 8: 3, 9: 2, 10: 1,
}

QUALIFYING_NO_TIME_PENALTY = -5

POSITION_GAINED_POINTS = 1  # per position gained (race and sprint)

DNF_PENALTY_RACE = -20
DNF_PENALTY_SPRINT = -10

FASTEST_LAP_BONUS = 10
FASTEST_LAP_SPRINT_BONUS = 5
DRIVER_OF_THE_DAY_BONUS = 10
OVERTAKE_POINTS = 1  # per overtake

# ── Constructor qualifying ─────────────────────────────────────────────
CONSTRUCTOR_BOTH_Q3 = 10
CONSTRUCTOR_BOTH_Q2 = 5
CONSTRUCTOR_ONE_Q3 = 3
CONSTRUCTOR_ONE_Q2 = 1
CONSTRUCTOR_BOTH_Q1_ELIMINATED = -1
CONSTRUCTOR_DRIVER_DQ_PENALTY = -5

# ── Pit stop scoring (constructor) ────────────────────────────────────
PIT_STOP_TIERS = [
    (2.0, 10),   # < 2.0s
    (2.2, 10),   # 2.0 - 2.19s
    (2.5, 5),    # 2.2 - 2.49s
    (3.0, 2),    # 2.5 - 2.99s
]
FASTEST_PIT_STOP_BONUS = 5
PIT_STOP_RECORD_BONUS = 15
PIT_STOP_RECORD_THRESHOLD = 1.8  # seconds

# ── Streaks (drivers) ─────────────────────────────────────────────────
DRIVER_QUALI_STREAK_LENGTH = 5
DRIVER_QUALI_STREAK_BONUS = 5
DRIVER_FINISH_STREAK_LENGTH = 5
DRIVER_FINISH_STREAK_BONUS = 10

# ── Streaks (constructors: both drivers must be top-10) ────────────────
CONSTRUCTOR_QUALI_STREAK_LENGTH = 3
CONSTRUCTOR_QUALI_STREAK_BONUS = 5
CONSTRUCTOR_FINISH_STREAK_LENGTH = 3
CONSTRUCTOR_FINISH_STREAK_BONUS = 10


# ── Scoring functions ──────────────────────────────────────────────────

def race_finish_points(position: int | None, dnf: bool = False) -> int:
    """Points for a race finish position. Returns penalty if DNF."""
    if dnf:
        return DNF_PENALTY_RACE
    if position is None:
        return 0
    return RACE_POINTS.get(position, 0)


def sprint_finish_points(position: int | None, dnf: bool = False) -> int:
    """Points for a sprint finish position."""
    if dnf:
        return DNF_PENALTY_SPRINT
    if position is None:
        return 0
    return SPRINT_POINTS.get(position, 0)


def qualifying_points(position: int | None, disqualified: bool = False) -> int:
    """Points for a driver's qualifying position (1-10 scale)."""
    if disqualified:
        return QUALIFYING_NO_TIME_PENALTY
    if position is None:
        return 0
    return QUALIFYING_POINTS.get(position, 0)


def constructor_qualifying_points(
    driver1_session: str,
    driver2_session: str,
    driver1_dq: bool = False,
    driver2_dq: bool = False,
) -> int:
    """Constructor qualifying points based on driver Q progression.

    Args:
        driver1_session: Highest qualifying session reached ("Q1", "Q2", or "Q3").
        driver2_session: Same for driver 2.
        driver1_dq: Whether driver 1 was disqualified.
        driver2_dq: Whether driver 2 was disqualified.
    """
    pts = 0
    dq_count = sum([driver1_dq, driver2_dq])
    pts += dq_count * CONSTRUCTOR_DRIVER_DQ_PENALTY

    sessions = [driver1_session, driver2_session]
    q3_count = sessions.count("Q3")
    q2_count = sessions.count("Q2")

    if q3_count == 2:
        pts += CONSTRUCTOR_BOTH_Q3
    elif q3_count == 1:
        pts += CONSTRUCTOR_ONE_Q3
    elif q2_count == 2:
        pts += CONSTRUCTOR_BOTH_Q2
    elif q2_count == 1:
        pts += CONSTRUCTOR_ONE_Q2
    elif q3_count == 0 and q2_count == 0:
        pts += CONSTRUCTOR_BOTH_Q1_ELIMINATED

    return pts


def positions_gained_points(grid_pos: int, finish_pos: int) -> int:
    """Points for positions gained from grid to finish. Only positive gains score."""
    gained = grid_pos - finish_pos
    return max(gained, 0) * POSITION_GAINED_POINTS


def pit_stop_points(time_seconds: float) -> int:
    """Constructor points for a single pit stop based on time."""
    for threshold, pts in PIT_STOP_TIERS:
        if time_seconds < threshold:
            return pts
    return 0


def pit_stop_bonus(fastest: bool = False, world_record: bool = False) -> int:
    """Additional constructor pit stop bonus points."""
    pts = 0
    if fastest:
        pts += FASTEST_PIT_STOP_BONUS
    if world_record:
        pts += PIT_STOP_RECORD_BONUS
    return pts


def driver_streak_bonus(
    recent_quali_positions: list[int | None],
    recent_finish_positions: list[int | None],
) -> int:
    """Bonus points for driver qualifying/finish streaks.

    Args:
        recent_quali_positions: Last N qualifying positions (most recent last).
        recent_finish_positions: Last N finish positions (most recent last).
    """
    pts = 0

    quali_window = recent_quali_positions[-DRIVER_QUALI_STREAK_LENGTH:]
    if (
        len(quali_window) >= DRIVER_QUALI_STREAK_LENGTH
        and all(p is not None and p <= 10 for p in quali_window)
    ):
        pts += DRIVER_QUALI_STREAK_BONUS

    finish_window = recent_finish_positions[-DRIVER_FINISH_STREAK_LENGTH:]
    if (
        len(finish_window) >= DRIVER_FINISH_STREAK_LENGTH
        and all(p is not None and p <= 10 for p in finish_window)
    ):
        pts += DRIVER_FINISH_STREAK_BONUS

    return pts


def constructor_streak_bonus(
    recent_quali_both_top10: list[bool],
    recent_finish_both_top10: list[bool],
) -> int:
    """Bonus points for constructor streaks (both drivers top-10)."""
    pts = 0

    quali_window = recent_quali_both_top10[-CONSTRUCTOR_QUALI_STREAK_LENGTH:]
    if (
        len(quali_window) >= CONSTRUCTOR_QUALI_STREAK_LENGTH
        and all(quali_window)
    ):
        pts += CONSTRUCTOR_QUALI_STREAK_BONUS

    finish_window = recent_finish_both_top10[-CONSTRUCTOR_FINISH_STREAK_LENGTH:]
    if (
        len(finish_window) >= CONSTRUCTOR_FINISH_STREAK_LENGTH
        and all(finish_window)
    ):
        pts += CONSTRUCTOR_FINISH_STREAK_BONUS

    return pts


def total_driver_race_points(
    race_pos: int | None,
    grid_pos: int | None,
    quali_pos: int | None,
    dnf: bool = False,
    overtakes: int = 0,
    fastest_lap: bool = False,
    driver_of_the_day: bool = False,
    is_turbo: bool = False,
) -> float:
    """Calculate total fantasy points for a driver in a single race weekend.

    Does NOT include streak bonuses (those require multi-race context).
    """
    pts = 0
    pts += race_finish_points(race_pos, dnf=dnf)
    pts += qualifying_points(quali_pos)
    if grid_pos is not None and race_pos is not None and not dnf:
        pts += positions_gained_points(grid_pos, race_pos)
    pts += overtakes * OVERTAKE_POINTS
    if fastest_lap:
        pts += FASTEST_LAP_BONUS
    if driver_of_the_day:
        pts += DRIVER_OF_THE_DAY_BONUS

    if is_turbo:
        pts *= 2

    return float(pts)
