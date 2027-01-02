"""Play a whole match against a running app, with several players at once.

It is not a test of pytest, because a match takes from 10 to 17 minutes. Each
player reads only what the server sends to them, and fails if it says too much.

  docker compose up --build --detach --wait
  docker compose run --rm --no-deps backend \
    python -m tests.play_match --players 5 --ais 1

Restart the backend in the middle to see them come back:
  docker compose restart backend
"""

import argparse
import asyncio
import collections
import contextlib
import itertools
import json
import random
import time
from typing import Any
from typing import Final

import httpx
import websockets
from websockets.asyncio import client as ws

from src.transforms import station_map

_COOKIE: Final = "__Host-doubled"
_PHRASES: Final = (
    "yo estaba en la cocina",
    "quien reparo los motores?",
    "no se, me parece raro",
    "jaja yo no fui",
    "vi a alguien en el pasillo",
)
_WAITS_S: Final = (0.5, 1, 2, 4, 5)
_NO_SEAT: Final = 4001
_LIMIT_S: Final = 25 * 60

_START: Final = time.monotonic()


def _report(text: str) -> None:
    """Print something with the time since the start.

    Args:
        text: What happened.
    """
    print(f"[{time.monotonic() - _START:6.1f}] {text}", flush=True)


class Player:
    """Play like a page that taps at random.

    Attributes:
        name: Name of the player.
        cookie: Secret of the browser.
        received: Messages of each type.
        connections: Times that it connected.
        ending: Last message of the match.
        was_replaced: Whether an AI took the character at some moment.
    """

    def __init__(self, site: str, name: str, cookie: str, seed: int) -> None:
        """Create a player who has a seat.

        Args:
            site: Address of the page.
            name: Name of the player.
            cookie: Secret of the browser.
            seed: Origin of the choices.
        """
        self.name = name
        self.cookie = cookie
        self.received: collections.Counter[str] = collections.Counter()
        self.connections = 0
        self.ending: dict[str, Any] | None = None
        self.was_replaced = False
        self._address = site.replace("http", "ws", 1) + "/api/v1/play"
        self._chance = random.Random(seed)
        self._ids = (f"{name}-{i}" for i in itertools.count())
        self._view: dict[str, Any] = {}
        self._phase = ""
        self._last: tuple[int, int] = (0, 0)
        self._socket: ws.ClientConnection | None = None
        self.away_until = 0.0

    async def play(self) -> None:
        """Keep connected until the match ends."""
        failures = 0
        while self.ending is None:
            await asyncio.sleep(max(0.0, self.away_until - time.monotonic()))
            try:
                async with ws.connect(
                    self._address,
                    additional_headers={"Cookie": f"{_COOKIE}={self.cookie}"},
                ) as socket:
                    self.connections += 1
                    self._last = (0, 0)
                    self._socket = socket
                    tasks = [
                        asyncio.create_task(self._play_at_random(socket)),
                        asyncio.create_task(self._send_heartbeats(socket)),
                    ]
                    try:
                        async for text in socket:
                            failures = 0
                            self._read(json.loads(text))
                            if self.ending:
                                return
                    finally:
                        for task in tasks:
                            task.cancel()
                        await asyncio.gather(*tasks, return_exceptions=True)
                    code = socket.close_code
                    _report(f"{self.name}: closed with {code}")
                    if code == _NO_SEAT:
                        raise AssertionError(f"{self.name} lost the seat")
            except (OSError, websockets.WebSocketException) as error:
                _report(f"{self.name}: {type(error).__name__}")
            await asyncio.sleep(_WAITS_S[min(failures, len(_WAITS_S) - 1)])
            failures += 1

    async def leave_for(self, seconds: float) -> None:
        """Lose the connection for a while.

        Args:
            seconds: How long.
        """
        self.away_until = time.monotonic() + seconds
        if self._socket:
            await self._socket.close()

    def _read(self, event: dict[str, Any]) -> None:
        """Read a message, and check that it does not say too much.

        Args:
            event: The message.
        """
        kind = event["type"]
        self.received[kind] += 1
        gen, n = self._last
        if n == 0:
            assert kind in {"lobby", "view"}, f"{kind} came first"
        assert event["n"] == n + 1, f"{self.name}: a gap after {n}"
        assert n == 0 or kind == "view" or event["gen"] == gen
        self._last = (event["gen"], event["n"])
        if kind == "view":
            self._view = event["view"]
            self._phase = self._view["phase"]
            self._check(self._view["own"])
        elif kind == "own":
            self._view["own"] = event["own"]
            self._check(event["own"])
        elif kind == "phase":
            self._phase = event["phase"]
        elif kind == "ended":
            self.ending = event

    def _check(self, own: dict[str, Any]) -> None:
        """Check that a player in the match only knows what they may know.

        Args:
            own: Their secrets.
        """
        if own["standing"] == "replaced":
            if not self.was_replaced:
                _report(f"{self.name}: replaced")
            self.was_replaced = True
            assert own["ais"] == [own["character"]]
        if own["standing"] == "playing" and own["role"] == "crew":
            assert own["ais"] == [] and own["impostor"] is None
            assert not own["has_other_topic"]
        if own["standing"] in {"playing", "replaced"}:
            assert own["both_topics"] is None

    async def _send(
        self, socket: ws.ClientConnection, kind: str, **fields: object
    ) -> None:
        """Send an action.

        Args:
            socket: Connection.
            kind: Its type.
            **fields: Its content.
        """
        action = {"v": 1, "id": next(self._ids), "type": kind, **fields}
        await socket.send(json.dumps(action))

    async def _send_heartbeats(self, socket: ws.ClientConnection) -> None:
        """Tell that the page is still there.

        Args:
            socket: Connection.
        """
        while True:
            await asyncio.sleep(10)
            await self._send(socket, "heartbeat")

    async def _play_at_random(self, socket: ws.ClientConnection) -> None:
        """Walk, repair, answer the topic, talk and vote at random.

        Args:
            socket: Connection.
        """
        while True:
            await asyncio.sleep(self._chance.uniform(2, 7))
            if self._phase == "map":
                stop = self._chance.choice(
                    list(station_map.STATION.stops.values())
                )
                options: list[tuple[str, dict[str, object]]] = [
                    ("move", {"to": {"x": stop.x, "y": stop.y}}),
                    ("repair", {}),
                    ("talk", {"text": self._chance.choice(_PHRASES)}),
                ]
                kind, fields = self._chance.choice(options)
                await self._send(socket, kind, **fields)
            elif self._phase == "topic":
                own = self._view["own"]["character"]
                ids = [c["id"] for c in self._view["characters"]]
                named = self._chance.choice([i for i in ids if i != own])
                await self._send(socket, "answer_topic", named=named)
            elif self._phase == "meeting":
                names = [c["name"] for c in self._view["characters"]]
                text = self._chance.choice(_PHRASES)
                if self._chance.random() < 0.5:
                    text = f"{self._chance.choice(names)}, donde estabas?"
                await self._send(socket, "talk", text=text)
            elif self._phase == "vote":
                # Vote for nobody, so that the match reaches its last round.
                await self._send(socket, "vote", impostor=None, ai=None)


async def _fill_room(site: str, players: int, ais: int) -> list[Player]:
    """Create a room and enter with every player.

    Args:
        site: Address of the page.
        players: How many.
        ais: AIs of the match.

    Returns:
        The players. The first one is the host.
    """
    rooms = f"{site}/api/v1/rooms"
    found = []
    code = ""
    for i in range(players):
        async with httpx.AsyncClient() as page:
            body: dict[str, Any] = {"name": f"Bot {i}", "language": "es"}
            if i == 0:
                options = {"lives": 2, "ais": ais}
                body |= {"mode": "group", "options": options}
                response = await page.post(rooms, json=body)
                response.raise_for_status()
                code = response.json()["lobby"]["code"]
            else:
                response = await page.post(
                    f"{rooms}/join", json=body | {"key": code}
                )
            response.raise_for_status()
            cookie = response.cookies[_COOKIE]
            answer = await page.put(
                f"{rooms}/current/interview",
                json={"answers": ["si"] * 4, "accepts_notice": True},
                headers={"Cookie": f"{_COOKIE}={cookie}"},
            )
            answer.raise_for_status()
            found.append(Player(site, f"Bot {i}", cookie, i))
    return found


async def _ask(site: str, player: Player, path: str) -> None:
    """Ask for something as a player.

    Args:
        site: Address of the page.
        player: Who asks.
        path: What for.
    """
    async with httpx.AsyncClient() as page:
        response = await page.post(
            f"{site}/api/v1/rooms/current/{path}",
            headers={"Cookie": f"{_COOKIE}={player.cookie}"},
        )
        response.raise_for_status()


async def _play(options: argparse.Namespace) -> None:
    """Play the match.

    Args:
        options: What the command asked for.
    """
    site = options.site
    players = await _fill_room(site, options.players, options.ais)
    games = [asyncio.create_task(p.play()) for p in players]
    while not all(p.received["lobby"] for p in players):
        await asyncio.sleep(0.1)
    await _ask(site, players[0], "start")
    _report("started")
    await asyncio.sleep(options.drop_after)
    _report(f"{players[-1].name}: goes away for {options.drop_for} s")
    await players[-1].leave_for(options.drop_for)
    async with asyncio.timeout(_LIMIT_S):
        await asyncio.gather(*games)
    endings = {json.dumps(p.ending["enemies"]) for p in players if p.ending}
    assert len(endings) == 1, "they saw different endings"
    assert sum(p.was_replaced for p in players) == options.ais
    for player in players:
        _report(
            f"{player.name}: {player.connections} connections, "
            f"{dict(player.received)}"
        )
    if players[0].ending:
        _report(f"topics: {players[0].ending['topics']}")
    for enemy in json.loads(endings.pop()):
        said = [line["text"] for line in enemy["lines"]]
        _report(f"{enemy['role']}: won={enemy['has_won']}, said {said}")


def main() -> None:
    """Read the command and play."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", default="http://frontend")
    parser.add_argument("--players", type=int, default=4)
    parser.add_argument("--ais", type=int, default=1)
    parser.add_argument("--drop-after", type=float, default=30.0)
    parser.add_argument("--drop-for", type=float, default=15.0)
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(_play(parser.parse_args()))


if __name__ == "__main__":
    main()
