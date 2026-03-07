"""CLI entrypoint for f1f commands."""

from __future__ import annotations

import sys

import click
from rich.console import Console

from f1_fantasy.config import CURRENT_SEASON, LEAGUE_CODE

console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="f1f")
def cli() -> None:
    """F1 Fantasy team optimizer and race points predictor."""


@cli.command()
def prices() -> None:
    """List driver and constructor prices."""
    from f1_fantasy.api.fantasy import FantasyClient
    from f1_fantasy.display.tables import print_constructors, print_drivers

    client = FantasyClient()
    try:
        with console.status("Fetching prices..."):
            drivers = client.get_players()
            constructors = client.get_constructors()
        print_drivers(drivers)
        console.print()
        print_constructors(constructors)
    except Exception as e:
        console.print(f"[red]Error fetching prices:[/] {e}")
        sys.exit(1)
    finally:
        client.close()


@cli.command()
def login() -> None:
    """Test authentication and verify credentials."""
    from f1_fantasy.api.auth import F1Session
    from f1_fantasy.config import F1_FANTASY_EMAIL, F1_FANTASY_PASSWORD

    if not F1_FANTASY_EMAIL or not F1_FANTASY_PASSWORD:
        console.print("[red]Set F1_FANTASY_EMAIL and F1_FANTASY_PASSWORD in .env[/]")
        sys.exit(1)

    session = F1Session()
    try:
        with console.status("Authenticating..."):
            session.login(F1_FANTASY_EMAIL, F1_FANTASY_PASSWORD)
        console.print("[green]Login successful![/]")
    except Exception as e:
        console.print(f"[red]Login failed:[/] {e}")
        sys.exit(1)
    finally:
        session.close()


@cli.command()
@click.option("--code", default=LEAGUE_CODE, help="League code.")
def league(code: str) -> None:
    """Show league standings."""
    from f1_fantasy.api.auth import F1Session
    from f1_fantasy.api.fantasy import FantasyClient
    from f1_fantasy.config import F1_FANTASY_EMAIL, F1_FANTASY_PASSWORD
    from f1_fantasy.display.tables import print_league

    if not F1_FANTASY_EMAIL or not F1_FANTASY_PASSWORD:
        console.print("[red]Set F1_FANTASY_EMAIL and F1_FANTASY_PASSWORD in .env[/]")
        sys.exit(1)

    session = F1Session()
    try:
        with console.status("Authenticating..."):
            session.login(F1_FANTASY_EMAIL, F1_FANTASY_PASSWORD)
        client = FantasyClient(session=session)
        with console.status("Fetching league..."):
            entries = client.get_league(league_code=code)
        print_league(entries)
        client.close()
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        sys.exit(1)
    finally:
        session.close()


@cli.command("my-team")
def my_team() -> None:
    """Show your current fantasy team."""
    from f1_fantasy.api.auth import F1Session
    from f1_fantasy.api.fantasy import FantasyClient
    from f1_fantasy.config import F1_FANTASY_EMAIL, F1_FANTASY_PASSWORD
    from f1_fantasy.display.tables import print_my_team

    if not F1_FANTASY_EMAIL or not F1_FANTASY_PASSWORD:
        console.print("[red]Set F1_FANTASY_EMAIL and F1_FANTASY_PASSWORD in .env[/]")
        sys.exit(1)

    session = F1Session()
    try:
        with console.status("Authenticating..."):
            session.login(F1_FANTASY_EMAIL, F1_FANTASY_PASSWORD)
        client = FantasyClient(session=session)
        with console.status("Fetching data..."):
            team_data = client.get_my_team()
            drivers = client.get_players()
            constructors = client.get_constructors()
        print_my_team(team_data, drivers, constructors)
        client.close()
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        sys.exit(1)
    finally:
        session.close()


@cli.command()
@click.option("--season", default=CURRENT_SEASON, help="Season year.")
@click.option("--races", default=5, help="Number of recent races to analyze.")
def predict(season: int, races: int) -> None:
    """Predict fantasy points for the next race."""
    from f1_fantasy.api.fantasy import FantasyClient
    from f1_fantasy.api.historical import get_recent_results
    from f1_fantasy.display.tables import print_predictions
    from f1_fantasy.predictor.engine import predict_constructor_points, predict_driver_points
    from f1_fantasy.predictor.features import build_driver_features

    client = FantasyClient()
    try:
        with console.status("Fetching current prices..."):
            drivers = client.get_players()
            constructors = client.get_constructors()

        with console.status(f"Loading last {races} race results (this may take a while)..."):
            # Use previous season if current season hasn't started
            hist_season = season - 1 if season == CURRENT_SEASON else season
            results = get_recent_results(hist_season, last_n_rounds=races)

        if not results:
            console.print("[yellow]No historical results found.[/]")
            sys.exit(1)

        with console.status("Computing predictions..."):
            predictions = []

            # Build a map of team → drivers for constructor predictions
            team_drivers: dict[str, list[tuple[Driver, RacePrediction]]] = {}

            for driver in drivers:
                abbr = driver.short_name
                features = build_driver_features(results, abbr)
                pred = predict_driver_points(driver, features)
                predictions.append(pred)

                team_drivers.setdefault(driver.team, []).append((driver, pred))

            for constructor in constructors:
                driver_preds = [
                    pred for _, pred in team_drivers.get(constructor.name, [])
                ]
                c_pred = predict_constructor_points(constructor, driver_preds)
                predictions.append(c_pred)

        print_predictions(predictions)
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        sys.exit(1)
    finally:
        client.close()


@cli.command()
@click.option("--budget", default=100.0, help="Budget in millions.")
@click.option("--top", default=3, help="Number of optimal teams to show.")
@click.option("--season", default=CURRENT_SEASON, help="Season year.")
@click.option("--races", default=5, help="Number of recent races to analyze.")
def optimize(budget: float, top: int, season: int, races: int) -> None:
    """Find optimal fantasy team within budget."""
    from f1_fantasy.api.fantasy import FantasyClient
    from f1_fantasy.api.historical import get_recent_results
    from f1_fantasy.display.tables import print_optimal_teams
    from f1_fantasy.optimizer.solver import optimize_team
    from f1_fantasy.predictor.engine import predict_constructor_points, predict_driver_points
    from f1_fantasy.predictor.features import build_driver_features

    client = FantasyClient()
    try:
        with console.status("Fetching current prices..."):
            drivers = client.get_players()
            constructors = client.get_constructors()

        with console.status(f"Loading last {races} race results..."):
            hist_season = season - 1 if season == CURRENT_SEASON else season
            results = get_recent_results(hist_season, last_n_rounds=races)

        if not results:
            console.print("[yellow]No historical results found.[/]")
            sys.exit(1)

        with console.status("Computing predictions..."):
            pred_map: dict[int, object] = {}
            team_drivers: dict[str, list[object]] = {}

            for driver in drivers:
                abbr = driver.short_name
                features = build_driver_features(results, abbr)
                pred = predict_driver_points(driver, features)
                pred_map[driver.id] = pred
                team_drivers.setdefault(driver.team, []).append(pred)

            for constructor in constructors:
                driver_preds = team_drivers.get(constructor.name, [])
                c_pred = predict_constructor_points(constructor, driver_preds)
                pred_map[constructor.id] = c_pred

        with console.status("Optimizing team selection..."):
            results_opt = optimize_team(
                drivers, constructors, pred_map,
                budget=budget, top_n=top,
            )

        if not results_opt:
            console.print("[yellow]No feasible team found within budget.[/]")
            sys.exit(1)

        print_optimal_teams(results_opt)
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        sys.exit(1)
    finally:
        client.close()


if __name__ == "__main__":
    cli()
