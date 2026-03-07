"""Tests for F1 Fantasy 2026 scoring rules."""

from f1_fantasy.scoring import (
    constructor_qualifying_points,
    constructor_streak_bonus,
    driver_streak_bonus,
    pit_stop_bonus,
    pit_stop_points,
    positions_gained_points,
    qualifying_points,
    race_finish_points,
    sprint_finish_points,
    total_driver_race_points,
)


class TestRaceFinish:
    def test_winner(self):
        assert race_finish_points(1) == 25

    def test_p10(self):
        assert race_finish_points(10) == 1

    def test_p11_no_points(self):
        assert race_finish_points(11) == 0

    def test_dnf(self):
        assert race_finish_points(None, dnf=True) == -20

    def test_none_no_dnf(self):
        assert race_finish_points(None) == 0


class TestSprintFinish:
    def test_winner(self):
        assert sprint_finish_points(1) == 8

    def test_p8(self):
        assert sprint_finish_points(8) == 1

    def test_p9_no_points(self):
        assert sprint_finish_points(9) == 0

    def test_dnf(self):
        assert sprint_finish_points(None, dnf=True) == -10


class TestQualifying:
    def test_pole(self):
        assert qualifying_points(1) == 10

    def test_p5(self):
        assert qualifying_points(5) == 6

    def test_p10(self):
        assert qualifying_points(10) == 1

    def test_p11_no_points(self):
        assert qualifying_points(11) == 0

    def test_disqualified(self):
        assert qualifying_points(None, disqualified=True) == -5


class TestConstructorQualifying:
    def test_both_q3(self):
        assert constructor_qualifying_points("Q3", "Q3") == 10

    def test_one_q3(self):
        assert constructor_qualifying_points("Q3", "Q2") == 3

    def test_both_q2(self):
        assert constructor_qualifying_points("Q2", "Q2") == 5

    def test_one_q2(self):
        assert constructor_qualifying_points("Q2", "Q1") == 1

    def test_both_q1_eliminated(self):
        assert constructor_qualifying_points("Q1", "Q1") == -1

    def test_dq_penalty(self):
        assert constructor_qualifying_points("Q3", "Q3", driver2_dq=True) == 5  # 10 - 5


class TestPositionsGained:
    def test_gained_five(self):
        assert positions_gained_points(grid_pos=10, finish_pos=5) == 5

    def test_lost_positions_scores_zero(self):
        assert positions_gained_points(grid_pos=1, finish_pos=5) == 0

    def test_same_position(self):
        assert positions_gained_points(grid_pos=3, finish_pos=3) == 0


class TestPitStops:
    def test_under_2s(self):
        assert pit_stop_points(1.9) == 10

    def test_2_to_2_19(self):
        assert pit_stop_points(2.1) == 10

    def test_2_2_to_2_49(self):
        assert pit_stop_points(2.3) == 5

    def test_2_5_to_2_99(self):
        assert pit_stop_points(2.7) == 2

    def test_3_plus(self):
        assert pit_stop_points(3.5) == 0

    def test_fastest_bonus(self):
        assert pit_stop_bonus(fastest=True) == 5

    def test_record_bonus(self):
        assert pit_stop_bonus(world_record=True) == 15

    def test_both_bonuses(self):
        assert pit_stop_bonus(fastest=True, world_record=True) == 20


class TestDriverStreak:
    def test_both_streaks(self):
        quali = [1, 3, 5, 7, 9]
        finish = [2, 4, 6, 8, 10]
        assert driver_streak_bonus(quali, finish) == 15  # 5 + 10

    def test_quali_streak_only(self):
        quali = [1, 3, 5, 7, 9]
        finish = [2, 4, 6, 8, 11]
        assert driver_streak_bonus(quali, finish) == 5

    def test_finish_streak_only(self):
        quali = [1, 3, 5, 7, 11]
        finish = [2, 4, 6, 8, 10]
        assert driver_streak_bonus(quali, finish) == 10

    def test_no_streak_too_short(self):
        assert driver_streak_bonus([1, 2, 3], [1, 2, 3]) == 0

    def test_streak_broken_by_none(self):
        quali = [1, 3, None, 7, 9]
        finish = [2, 4, 6, 8, 10]
        assert driver_streak_bonus(quali, finish) == 10  # only finish streak


class TestConstructorStreak:
    def test_both_streaks(self):
        quali = [True, True, True]
        finish = [True, True, True]
        assert constructor_streak_bonus(quali, finish) == 15

    def test_finish_streak_only(self):
        quali = [True, False, True]
        finish = [True, True, True]
        assert constructor_streak_bonus(quali, finish) == 10

    def test_too_short(self):
        assert constructor_streak_bonus([True, True], [True, True]) == 0


class TestTotalDriverPoints:
    def test_race_winner_from_pole(self):
        # P1 finish (25) + pole quali (10) + 0 gained + 0 overtakes
        pts = total_driver_race_points(
            race_pos=1, grid_pos=1, quali_pos=1,
        )
        assert pts == 35.0

    def test_with_fastest_lap_and_dotd(self):
        # P1 (25) + pole (10) + fastest lap (10) + DotD (10)
        pts = total_driver_race_points(
            race_pos=1, grid_pos=1, quali_pos=1,
            fastest_lap=True, driver_of_the_day=True,
        )
        assert pts == 55.0

    def test_turbo_doubles(self):
        # (P1 (25) + pole (10)) * 2 = 70
        pts = total_driver_race_points(
            race_pos=1, grid_pos=1, quali_pos=1,
            is_turbo=True,
        )
        assert pts == 70.0

    def test_positions_gained_and_overtakes(self):
        # P5 (10) + Q6 (5) + 5 positions gained (5) + 3 overtakes (3) = 23
        pts = total_driver_race_points(
            race_pos=5, grid_pos=10, quali_pos=6,
            overtakes=3,
        )
        assert pts == 23.0

    def test_dnf(self):
        # DNF (-20) + Q5 (6) = -14
        pts = total_driver_race_points(
            race_pos=None, grid_pos=5, quali_pos=5,
            dnf=True,
        )
        assert pts == -14.0

    def test_dnf_turbo(self):
        # (DNF (-20) + Q5 (6)) * 2 = -28
        pts = total_driver_race_points(
            race_pos=None, grid_pos=5, quali_pos=5,
            dnf=True, is_turbo=True,
        )
        assert pts == -28.0
