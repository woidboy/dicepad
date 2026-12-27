# SPDX-License-Identifier: GPL-3.0-or-later

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dicepad.game import CATEGORIES, LOWER, UPPER, Game, choices, face  # noqa: E402


def fill(game, scores):
    for category, points in scores.items():
        game.score(category, points)


BEST = {c: choices(c)[-1] for c in CATEGORIES}


def test_choices():
    assert choices("sixes") == [6, 12, 18, 24, 30]
    assert choices("full-house") == [25]
    assert choices("chance")[0] == 5 and choices("chance")[-1] == 30


@pytest.mark.parametrize("category,points", [("sixes", 7), ("ones", 6), ("full-house", 24), ("chance", 31),
                                             ("chance", 4), ("chance", -1), ("chance", True), ("chance", 10.0)])
def test_impossible_scores_are_refused(category, points):
    game = Game()
    with pytest.raises(ValueError):
        game.score(category, points)
    assert not game.can_undo


def test_bonus_starts_at_63():
    game = Game()
    fill(game, {c: 3 * face(c) for c in UPPER})
    assert (game.player.upper, game.player.bonus, game.player.total) == (63, 35, 98)
    game.score("ones", 2)
    assert (game.player.upper, game.player.bonus, game.player.bonus_missing) == (62, 0, 1)


def test_bonus_outlook():
    game = Game()
    assert game.player.bonus_reachable and game.player.bonus_lead == 0
    game.score("sixes", 24)
    assert game.player.bonus_lead == 6
    fill(game, {"sixes": 0, "fives": 0})
    assert not game.player.bonus_reachable  # at best 50


def test_best_possible_game():
    game = Game()
    fill(game, BEST)
    assert game.finished and game.player.total == 105 + 35 + 60 + 25 + 30 + 40 + 50 + 30


def test_turn_passes_on_only_after_new_entries():
    game = Game(["A", "B"])
    game.score("ones", 3, advance=True)
    assert game.current == 1
    game.current = 0
    game.score("ones", 4, advance=True)
    assert game.current == 0


def test_turn_skips_full_sheets():
    game = Game(["A", "B", "C"])
    game.current = 1
    fill(game, BEST)
    game.current = 0
    game.score("ones", 1, advance=True)
    assert game.current == 2


def test_undo_restores_score_and_turn():
    game = Game(["A", "B"])
    game.score("ones", 3, advance=True)
    game.undo()
    assert game.current == 0 and not game.started and not game.can_undo


def test_remove_and_move_keep_the_selected_player():
    game = Game(["A", "B", "C"])
    game.current = 2
    game.remove_player(0)
    assert game.player.name == "C"
    game.edit_player(1, "Cleo", -1)
    assert game.player.name == "Cleo" and game.current == 0
    game.remove_player(0)
    assert game.player.name == "B"
    with pytest.raises(ValueError):
        game.remove_player(0)
    game.undo()
    assert [p.name for p in game.players] == ["Cleo", "B"]
    game.undo()
    assert [p.name for p in game.players] == ["B", "C"]


def test_ties_share_a_place():
    game = Game(["A", "B", "C"])
    game.players[0].scores = {"ones": 1}
    game.players[1].scores = {"chance": 20}
    game.players[2].scores = {"threes": 0, "chance": 20}
    assert [(place, p.name) for place, p in game.standings()] == [(1, "B"), (1, "C"), (3, "A")]
    assert [p.name for p in game.winners()] == ["B", "C"]


def test_only_finished_games_enter_the_history():
    game = Game(["A"])
    game.score("ones", 3)
    game.new_game()
    assert game.history == [] and not game.started
    fill(game, BEST)
    game.new_game(now=1000)
    assert game.history == [{"date": 1000, "results": [["A", 375]]}]
    game.undo()
    assert game.finished and game.history == []


def test_save_and_load(tmp_path):
    path = str(tmp_path / "data" / "game.json")
    assert Game.load(path) is None
    game = Game(["Zoë", "B"])
    game.score("sixes", 24, advance=True)
    game.score("full-house", 0)
    game.save(path)
    assert Game.load(path).to_dict() == game.to_dict()


@pytest.mark.parametrize("content", ["", "{", "[]", "null", '{"players": []}', '{"players": [{"name": "A"}]}'])
def test_broken_file_is_set_aside(tmp_path, content):
    path = tmp_path / "game.json"
    path.write_text(content)
    assert Game.load(str(path)) is None
    assert (tmp_path / "game.json.broken").read_text() == content


def test_impossible_saved_scores_are_dropped(tmp_path):
    path = tmp_path / "game.json"
    path.write_text(json.dumps({"players": [{"name": "A", "scores": {"sixes": 7, "ones": 3, "x": 1}}], "current": 9}))
    game = Game.load(str(path))
    assert game.player.scores == {"ones": 3} and game.current == 0


def test_every_category_is_counted_once():
    assert len(set(CATEGORIES)) == 13 and set(UPPER) | set(LOWER) == set(CATEGORIES)
