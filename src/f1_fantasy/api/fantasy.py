"""F1 Fantasy API client.

Public endpoints (no auth): players, teams
Authenticated endpoints: picked_teams, league_entrants

TODO: Add response caching with TTL to avoid redundant API calls
TODO: Connect to live_stats websocket for real-time race-day scoring
TODO: Fetch per-driver game_periods_scores for detailed scoring breakdowns
TODO: Pull ownership percentages for differential pick analysis
"""

from __future__ import annotations

import httpx

from f1_fantasy.api.auth import F1Session
from f1_fantasy.config import CURRENT_SEASON, FANTASY_BASE_URL, LEAGUE_CODE
from f1_fantasy.models import Constructor, Driver, LeagueEntry


def _base_url(season: int | None = None) -> str:
    return f"{FANTASY_BASE_URL}/{season or CURRENT_SEASON}"


class FantasyClient:
    """Client for the F1 Fantasy API."""

    def __init__(self, session: F1Session | None = None) -> None:
        self._session = session
        self._client = httpx.Client(timeout=30)

    # ── Public endpoints ───────────────────────────────────────────────

    def get_players(self) -> list[Driver]:
        """Fetch all available drivers with current prices."""
        url = f"{_base_url()}/players"
        resp = self._client.get(url)
        resp.raise_for_status()
        data = resp.json()

        drivers = []
        for p in data.get("players", data if isinstance(data, list) else []):
            if not p.get("is_constructor", False):
                drivers.append(
                    Driver(
                        id=p["id"],
                        name=p.get("display_name", p.get("first_name", "") + " " + p.get("last_name", "")),
                        team=p.get("team_name", p.get("team", {}).get("name", "")),
                        price=p.get("price", 0) / 1_000_000 if p.get("price", 0) > 1000 else p.get("price", 0),
                        season_points=p.get("season_score", 0),
                        is_active=p.get("is_active", True),
                    )
                )
        return drivers

    def get_constructors(self) -> list[Constructor]:
        """Fetch all available constructors with current prices."""
        url = f"{_base_url()}/teams"
        resp = self._client.get(url)
        resp.raise_for_status()
        data = resp.json()

        constructors = []
        for t in data.get("teams", data if isinstance(data, list) else []):
            constructors.append(
                Constructor(
                    id=t["id"],
                    name=t.get("name", t.get("display_name", "")),
                    price=t.get("price", 0) / 1_000_000 if t.get("price", 0) > 1000 else t.get("price", 0),
                    season_points=t.get("season_score", 0),
                )
            )
        return constructors

    # ── Authenticated endpoints ────────────────────────────────────────

    def _auth_get(self, path: str) -> dict:
        if not self._session:
            raise RuntimeError("Authentication required. Pass an F1Session.")
        url = f"{_base_url()}/{path}"
        resp = self._client.get(url, cookies=self._session.cookies)
        resp.raise_for_status()
        return resp.json()

    def get_my_team(self) -> dict:
        """Fetch the current user's picked team."""
        return self._auth_get("picked_teams")

    def get_league(self, league_code: str = LEAGUE_CODE) -> list[LeagueEntry]:
        """Fetch league standings."""
        data = self._auth_get(f"leagues/{league_code}/entrants")
        entries = []
        for i, e in enumerate(data.get("league_entrants", data if isinstance(data, list) else []), start=1):
            entries.append(
                LeagueEntry(
                    team_name=e.get("team_name", ""),
                    player_name=e.get("player_name", e.get("user_name", "")),
                    total_points=e.get("total_score", e.get("score", 0)),
                    rank=e.get("rank", i),
                )
            )
        return sorted(entries, key=lambda x: x.rank)

    def close(self) -> None:
        self._client.close()
