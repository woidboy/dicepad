# SPDX-License-Identifier: GPL-3.0-or-later
"""The rules and the state of a game. Nothing in here depends on GTK."""

import copy
import json
import os
import time

UPPER = ("ones", "twos", "threes", "fours", "fives", "sixes")
LOWER = ("three-of-a-kind", "four-of-a-kind", "full-house", "small-straight",
         "large-straight", "five-of-a-kind", "chance")
CATEGORIES = UPPER + LOWER
FIXED = {"full-house": 25, "small-straight": 30, "large-straight": 40, "five-of-a-kind": 50}

DICE = 5
BONUS = 35
BONUS_FROM = 63  # three of each number
MAX_UNDO = 100
MAX_NAME = 30


def face(category):
    """The number on the dice that counts in an upper category."""
    return UPPER.index(category) + 1


def choices(category):
    """Every score that five dice can make in a category, without the zero."""
    if category in UPPER:
        return [face(category) * count for count in range(1, DICE + 1)]
    if category in FIXED:
        return [FIXED[category]]
    return list(range(DICE, DICE * 6 + 1))


def is_valid(category, points):
    return type(points) is int and (points == 0 or points in choices(category))


class Player:
    def __init__(self, name, scores=None):
        self.name = name
        self.scores = dict(scores or {})  # category -> points; 0 means struck out

    @property
    def upper(self):
        return sum(self.scores.get(category, 0) for category in UPPER)

    @property
    def bonus(self):
        return BONUS if self.upper >= BONUS_FROM else 0

    @property
    def lower(self):
        return sum(self.scores.get(category, 0) for category in LOWER)

    @property
    def total(self):
        return self.upper + self.bonus + self.lower

    @property
    def filled(self):
        return len(self.scores)

    @property
    def complete(self):
        return self.filled == len(CATEGORIES)

    @property
    def bonus_missing(self):
        return max(0, BONUS_FROM - self.upper)

    @property
    def bonus_reachable(self):
        best = sum(face(category) * DICE for category in UPPER if category not in self.scores)
        return self.upper + best >= BONUS_FROM

    @property
    def bonus_lead(self):
        """Points ahead of (or behind) three of each number, so far."""
        return sum(self.scores[category] - 3 * face(category) for category in UPPER if category in self.scores)


class Game:
    def __init__(self, names=("Player 1",)):
        self.players = [Player(name) for name in names]
        self.current = 0
        self.history = []  # finished games, newest first
        self._undo = []

    # -- State -----------------------------------------------------------

    def to_dict(self):
        return {
            "version": 1,
            "players": [{"name": p.name, "scores": dict(p.scores)} for p in self.players],
            "current": self.current,
            "history": copy.deepcopy(self.history),
        }

    def _restore(self, data):
        players = []
        for entry in data["players"]:
            scores = {c: v for c, v in entry["scores"].items() if c in CATEGORIES and is_valid(c, v)}
            players.append(Player(str(entry["name"]), scores))
        if not players:
            raise ValueError("a game needs at least one player")
        history = [{"date": int(past["date"]),
                    "results": [[str(name), int(total)] for name, total in past["results"]]}
                   for past in data.get("history", []) if past["results"]]
        current = int(data.get("current", 0))
        self.players = players
        self.current = min(max(current, 0), len(players) - 1)
        self.history = history

    @classmethod
    def from_dict(cls, data):
        game = cls()
        game._restore(data)
        return game

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        temporary = path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(self.to_dict(), file, ensure_ascii=False, indent=1)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)

    @classmethod
    def load(cls, path):
        """The saved game, or None. An unreadable file is set aside, not overwritten."""
        try:
            with open(path, encoding="utf-8") as file:
                return cls.from_dict(json.load(file))
        except FileNotFoundError:
            return None
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"Could not read {path}: {error}")
            try:
                os.replace(path, path + ".broken")
            except OSError:
                pass
            return None

    # -- Undo ------------------------------------------------------------

    def _remember(self):
        self._undo.append(self.to_dict())
        del self._undo[:-MAX_UNDO]

    @property
    def can_undo(self):
        return bool(self._undo)

    def undo(self):
        if self._undo:
            self._restore(self._undo.pop())

    # -- Players ---------------------------------------------------------

    @property
    def player(self):
        return self.players[self.current]

    def add_player(self, name):
        self._remember()
        self.players.append(Player(name))

    def edit_player(self, index, name, offset=0):
        """Rename a player and move them by some places, as one undo step."""
        target = min(max(index + offset, 0), len(self.players) - 1)
        if name == self.players[index].name and target == index:
            return
        self._remember()
        selected = self.player
        self.players[index].name = name
        self.players.insert(target, self.players.pop(index))
        self.current = self.players.index(selected)

    def remove_player(self, index):
        if len(self.players) == 1:
            raise ValueError("a game needs at least one player")
        self._remember()
        del self.players[index]
        if self.current > index or self.current == len(self.players):
            self.current -= 1

    # -- Scores ----------------------------------------------------------

    def score(self, category, points, advance=False):
        """Enter points for the current player. A new entry can pass the turn on."""
        if not is_valid(category, points):
            raise ValueError(f"{points} points are not possible in {category}")
        self._remember()
        is_new = category not in self.player.scores
        self.player.scores[category] = points
        if advance and is_new:
            self._next_player()

    def clear(self, category):
        if category in self.player.scores:
            self._remember()
            del self.player.scores[category]

    def _next_player(self):
        count = len(self.players)
        for step in range(1, count + 1):
            index = (self.current + step) % count
            if not self.players[index].complete:
                self.current = index
                return

    @property
    def started(self):
        return any(player.scores for player in self.players)

    @property
    def finished(self):
        return all(player.complete for player in self.players)

    def standings(self):
        """(place, player) from first to last; equal totals share a place."""
        ranked = sorted(self.players, key=lambda player: -player.total)
        totals = [player.total for player in ranked]
        return [(totals.index(player.total) + 1, player) for player in ranked]

    def winners(self):
        return [player for place, player in self.standings() if place == 1]

    def new_game(self, now=None):
        """Empty all sheets. A finished game goes to the history first."""
        self._remember()
        if self.finished:
            self.history.insert(0, {
                "date": int(time.time() if now is None else now),
                "results": [[player.name, player.total] for _, player in self.standings()],
            })
        for player in self.players:
            player.scores.clear()
        self.current = 0

    def clear_history(self):
        self._remember()
        self.history = []
