"""Rich table output for CLI display."""

from __future__ import annotations

from rich.console import Console
from rich.table import Table

from f1_fantasy.models import (
    Constructor,
    Driver,
    FantasyTeam,
    LeagueEntry,
    RacePrediction,
)
from f1_fantasy.optimizer.solver import OptimalTeam

console = Console()


def print_drivers(drivers: list[Driver]) -> None:
    """Print driver prices table."""
    table = Table(title="F1 Fantasy Drivers")
    table.add_column("Name", style="cyan")
    table.add_column("Team", style="white")
    table.add_column("Price ($M)", justify="right", style="green")
    table.add_column("Season Pts", justify="right", style="yellow")

    for d in sorted(drivers, key=lambda x: x.price, reverse=True):
        table.add_row(d.name, d.team, f"{d.price:.1f}", f"{d.season_points:.0f}")

    console.print(table)


def print_constructors(constructors: list[Constructor]) -> None:
    """Print constructor prices table."""
    table = Table(title="F1 Fantasy Constructors")
    table.add_column("Name", style="cyan")
    table.add_column("Price ($M)", justify="right", style="green")
    table.add_column("Season Pts", justify="right", style="yellow")

    for c in sorted(constructors, key=lambda x: x.price, reverse=True):
        table.add_row(c.name, f"{c.price:.1f}", f"{c.season_points:.0f}")

    console.print(table)


def print_predictions(predictions: list[RacePrediction]) -> None:
    """Print predicted points table."""
    drivers = [p for p in predictions if p.entity_type == "driver"]
    constructors = [p for p in predictions if p.entity_type == "constructor"]

    if drivers:
        table = Table(title="Driver Predictions")
        table.add_column("Driver", style="cyan")
        table.add_column("Predicted Pts", justify="right", style="green")
        table.add_column("Race", justify="right")
        table.add_column("Quali", justify="right")
        table.add_column("Gained", justify="right")
        table.add_column("Streak", justify="right")

        for p in sorted(drivers, key=lambda x: x.predicted_points, reverse=True):
            b = p.breakdown
            table.add_row(
                p.entity_name,
                f"{p.predicted_points:.1f}",
                f"{b.get('race_finish', 0):.1f}",
                f"{b.get('qualifying', 0):.1f}",
                f"{b.get('positions_gained', 0):.1f}",
                f"{b.get('streak_bonus', 0):.1f}",
            )
        console.print(table)

    if constructors:
        table = Table(title="Constructor Predictions")
        table.add_column("Constructor", style="cyan")
        table.add_column("Predicted Pts", justify="right", style="green")

        for p in sorted(constructors, key=lambda x: x.predicted_points, reverse=True):
            table.add_row(p.entity_name, f"{p.predicted_points:.1f}")
        console.print(table)


def print_optimal_teams(results: list[OptimalTeam]) -> None:
    """Print optimizer results."""
    for i, result in enumerate(results, 1):
        team = result.team
        turbo = team.turbo_driver

        table = Table(title=f"Optimal Team #{i}")
        table.add_column("Role", style="white")
        table.add_column("Name", style="cyan")
        table.add_column("Price ($M)", justify="right", style="green")

        for d in team.drivers:
            role = "[bold magenta]TURBO[/]" if d.id == team.turbo_driver_id else "Driver"
            table.add_row(role, d.name, f"{d.price:.1f}")

        for c in team.constructors:
            table.add_row("Constructor", c.name, f"{c.price:.1f}")

        console.print(table)
        console.print(
            f"  Total cost: [green]${team.total_cost:.1f}M[/] | "
            f"Predicted: [yellow]{result.predicted_points:.1f}[/] pts | "
            f"With turbo: [bold yellow]{result.turbo_predicted_points:.1f}[/] pts"
        )
        console.print()


def print_league(entries: list[LeagueEntry]) -> None:
    """Print league standings."""
    table = Table(title="League Standings")
    table.add_column("#", justify="right", style="white")
    table.add_column("Player", style="cyan")
    table.add_column("Team", style="white")
    table.add_column("Points", justify="right", style="green")

    for e in entries:
        table.add_row(str(e.rank), e.player_name, e.team_name, f"{e.total_points:.0f}")

    console.print(table)


def print_my_team(team_data: dict, drivers: list[Driver], constructors: list[Constructor]) -> None:
    """Print the user's current team."""
    table = Table(title="My Fantasy Team")
    table.add_column("Role", style="white")
    table.add_column("Name", style="cyan")
    table.add_column("Price ($M)", justify="right", style="green")

    # Parse picked team data
    picked = team_data.get("picked_teams", [team_data] if "players" in team_data else [])
    if not picked:
        console.print("[yellow]No team data found.[/]")
        return

    current = picked[0] if isinstance(picked, list) else picked
    player_ids = current.get("players", [])
    team_ids = current.get("teams", [])

    driver_map = {d.id: d for d in drivers}
    constructor_map = {c.id: c for c in constructors}

    turbo_id = current.get("turbo_driver_id")

    for pid in player_ids:
        d = driver_map.get(pid)
        if d:
            role = "[bold magenta]TURBO[/]" if pid == turbo_id else "Driver"
            table.add_row(role, d.name, f"{d.price:.1f}")

    for tid in team_ids:
        c = constructor_map.get(tid)
        if c:
            table.add_row("Constructor", c.name, f"{c.price:.1f}")

    console.print(table)
