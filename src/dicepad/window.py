# SPDX-License-Identifier: GPL-3.0-or-later

import json
import os
from gettext import gettext as _
from gettext import ngettext

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from .game import BONUS, FIXED, LOWER, MAX_NAME, UPPER, Game, choices, face  # noqa: E402

DATA_PATH = os.path.join(GLib.get_user_data_dir(), "dicepad", "game.json")
CONFIG_PATH = os.path.join(GLib.get_user_config_dir(), "dicepad", "config.json")

# Short signs in front of the lower categories; the upper ones show a die.
SIGNS = {
    "three-of-a-kind": "3×",
    "four-of-a-kind": "4×",
    "full-house": "3+2",
    "small-straight": "1–4",
    "large-straight": "1–5",
    "five-of-a-kind": "5×",
    "chance": "Σ",
}


def title(category):
    return {
        "ones": _("Ones"),
        "twos": _("Twos"),
        "threes": _("Threes"),
        "fours": _("Fours"),
        "fives": _("Fives"),
        "sixes": _("Sixes"),
        "three-of-a-kind": _("Three of a Kind"),
        "four-of-a-kind": _("Four of a Kind"),
        "full-house": _("Full House"),
        "small-straight": _("Small Straight"),
        "large-straight": _("Large Straight"),
        "five-of-a-kind": _("Five of a Kind"),
        "chance": _("Chance"),
    }[category]


def hint(category):
    if category in UPPER:
        return _("How many did you roll?")
    return {
        "three-of-a-kind": _("At least three equal dice: the sum of all dice"),
        "four-of-a-kind": _("At least four equal dice: the sum of all dice"),
        "full-house": _("Three equal dice and a pair"),
        "small-straight": _("Four numbers in a row"),
        "large-straight": _("Five numbers in a row"),
        "five-of-a-kind": _("Five equal dice"),
        "chance": _("Any dice: the sum of all dice"),
    }[category]


def points_text(points):
    return ngettext("%d point", "%d points", points) % points


def load_config():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as file:
            config = json.load(file)
        return config if isinstance(config, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(config):
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as file:
            json.dump(config, file)
    except OSError as error:
        print(f"Could not save the settings: {error}")


class ScoreRow(Gtk.ListBoxRow):
    def __init__(self, category):
        super().__init__(activatable=True)
        self.category = category
        box = Gtk.Box(spacing=12)
        box.add_css_class("score-row")
        if category in UPPER:
            sign = Gtk.Image(icon_name=f"dicepad-die-{face(category)}-symbolic", pixel_size=24)
        else:
            sign = Gtk.Label(label=SIGNS[category])
            sign.add_css_class("sign")
        sign.set_size_request(36, -1)
        box.append(sign)
        box.append(Gtk.Label(label=title(category), xalign=0, hexpand=True, ellipsize=3))
        self.value = Gtk.Label(xalign=1)
        self.value.add_css_class("score-value")
        box.append(self.value)
        self.set_child(box)

    def show(self, points):
        for name in ("dim-label", "struck"):
            self.value.remove_css_class(name)
        if points is None:
            self.value.set_label("–")
            self.value.add_css_class("dim-label")
            state = _("empty")
        elif points == 0:
            self.value.set_label("✗")
            self.value.add_css_class("struck")
            state = _("struck out")
        else:
            self.value.set_label(str(points))
            state = points_text(points)
        self.update_property([Gtk.AccessibleProperty.LABEL], [f"{title(self.category)}: {state}"])


class ScoreDialog(Adw.Dialog):
    """All possible scores of a category as buttons: one tap enters the score."""

    def __init__(self, category, player, on_score, on_clear):
        super().__init__(title=title(category), content_width=360)
        self.on_score = on_score
        current = player.scores.get(category)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                          margin_start=18, margin_end=18, margin_top=6, margin_bottom=24)
        label = Gtk.Label(label=hint(category), wrap=True, justify=Gtk.Justification.CENTER)
        label.add_css_class("dim-label")
        content.append(label)

        columns = 5 if category in UPPER else 1 if category in FIXED else 6
        grid = Gtk.Grid(column_homogeneous=True, column_spacing=6, row_spacing=6)
        for index, points in enumerate(choices(category)):
            button = Gtk.Button()
            button.add_css_class("score-button")
            if category in UPPER:
                button.set_child(self.count_label(index + 1, points))
                button.update_property([Gtk.AccessibleProperty.LABEL],
                                       [f"{index + 1} × {title(category)}: {points_text(points)}"])
            elif category in FIXED:
                button.set_label(points_text(points))
            else:
                button.set_label(str(points))
            if points == current or (category in FIXED and current is None):
                button.add_css_class("suggested-action")
            button.connect("clicked", self.on_clicked, points)
            grid.attach(button, index % columns, index // columns, 1, 1)
        content.append(grid)

        actions = Gtk.Box(spacing=6, homogeneous=True)
        if current != 0:
            strike = Gtk.Button(label=_("Strike Out"))
            strike.add_css_class("strike")
            strike.connect("clicked", self.on_clicked, 0)
            actions.append(strike)
        if current is not None:
            clear = Gtk.Button(label=_("Clear Field"))
            clear.connect("clicked", lambda *args: (self.close(), on_clear()))
            actions.append(clear)
        content.append(actions)

        view = Adw.ToolbarView(content=content)
        view.add_top_bar(Adw.HeaderBar())
        self.set_child(view)

    @staticmethod
    def count_label(count, points):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        small = Gtk.Label(label=f"{count}×")
        small.add_css_class("caption")
        box.append(small)
        box.append(Gtk.Label(label=str(points)))
        return box

    def on_clicked(self, button, points):
        self.close()
        self.on_score(points)


class PlayerDialog(Adw.Dialog):
    def __init__(self, window, index):
        super().__init__(title=_("Player"), content_width=360)
        self.window = window
        self.player = window.game.players[index]

        page = Adw.PreferencesPage()
        group = Adw.PreferencesGroup()
        self.entry = Adw.EntryRow(title=_("Name"), text=self.player.name)
        self.entry.connect("entry-activated", self.on_save)
        self.entry.connect("notify::text", self.on_changed)
        group.add(self.entry)

        order = Adw.ActionRow(title=_("Position"))
        self.earlier = self.icon_button("go-previous-symbolic", _("Move Forward"), self.on_move, -1)
        self.later = self.icon_button("go-next-symbolic", _("Move Back"), self.on_move, 1)
        order.add_suffix(self.earlier)
        order.add_suffix(self.later)
        self.order = order
        group.add(order)
        page.add(group)

        if len(window.game.players) > 1:
            danger = Adw.PreferencesGroup()
            remove = Gtk.Button(label=_("Remove Player"), halign=Gtk.Align.CENTER)
            remove.add_css_class("destructive-action")
            remove.add_css_class("pill")
            remove.connect("clicked", self.on_remove)
            danger.add(remove)
            page.add(danger)

        header = Adw.HeaderBar(show_start_title_buttons=False, show_end_title_buttons=False)
        cancel = Gtk.Button(label=_("Cancel"))
        cancel.connect("clicked", lambda *args: self.close())
        header.pack_start(cancel)
        self.save = Gtk.Button(label=_("Save"))
        self.save.add_css_class("suggested-action")
        self.save.connect("clicked", self.on_save)
        header.pack_end(self.save)
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(header)
        self.set_child(view)
        self.offset = 0
        self.update_order()

    @staticmethod
    def icon_button(icon, tooltip, callback, *args):
        button = Gtk.Button(icon_name=icon, tooltip_text=tooltip, valign=Gtk.Align.CENTER)
        button.add_css_class("flat")
        button.connect("clicked", callback, *args)
        return button

    @property
    def index(self):
        return self.window.game.players.index(self.player)

    def update_order(self):
        count = len(self.window.game.players)
        position = self.index + self.offset
        self.order.set_subtitle(_("{position} of {count}").format(position=position + 1, count=count))
        self.order.set_visible(count > 1)
        self.earlier.set_sensitive(position > 0)
        self.later.set_sensitive(position < count - 1)

    def on_changed(self, *args):
        self.save.set_sensitive(bool(self.entry.get_text().strip()))

    def on_move(self, button, offset):
        self.offset += offset
        self.update_order()

    def on_save(self, *args):
        name = self.entry.get_text().strip()[:MAX_NAME]
        if not name:
            return
        self.window.game.edit_player(self.index, name, self.offset)
        self.close()
        self.window.changed()

    def on_remove(self, *args):
        name = self.player.name
        self.window.game.remove_player(self.index)
        self.close()
        self.window.changed()
        self.window.notify_user(_("{name} removed").format(name=name), undo=True)


class StandingsDialog(Adw.Dialog):
    def __init__(self, window):
        super().__init__(title=_("Standings"), content_width=420, content_height=560)
        self.window = window
        game = window.game
        page = Adw.PreferencesPage()

        current = Adw.PreferencesGroup()
        if game.finished:
            winners = game.winners()
            if len(game.players) == 1:
                current.set_title(_("Game finished"))
            elif len(winners) == 1:
                current.set_title(GLib.markup_escape_text(_("{name} wins!").format(name=winners[0].name)))
            else:
                current.set_title(_("It’s a tie!"))
        else:
            current.set_title(_("This Game"))
        for place, player in game.standings():
            row = Adw.ActionRow(title=player.name, use_markup=False)
            if not player.complete:
                row.set_subtitle(_("{filled} of 13 fields filled").format(filled=player.filled))
            elif player.bonus:
                row.set_subtitle(_("with bonus"))
            badge = Gtk.Label(label=str(place), valign=Gtk.Align.CENTER)
            badge.add_css_class("place")
            if place == 1 and game.started:
                badge.add_css_class("first")
            row.add_prefix(badge)
            total = Gtk.Label(label=str(player.total))
            total.add_css_class("title-2")
            total.add_css_class("numeric")
            row.add_suffix(total)
            current.add(row)
        page.add(current)

        if game.finished:
            group = Adw.PreferencesGroup()
            again = Gtk.Button(label=_("New Game"), halign=Gtk.Align.CENTER)
            again.add_css_class("suggested-action")
            again.add_css_class("pill")
            again.connect("clicked", self.on_again)
            group.add(again)
            page.add(group)

        if game.history:
            past = Adw.PreferencesGroup(title=_("Past Games"))
            clear = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=_("Delete Past Games"),
                               valign=Gtk.Align.CENTER)
            clear.add_css_class("flat")
            clear.connect("clicked", self.on_clear)
            past.set_header_suffix(clear)
            for entry in game.history:
                date = GLib.DateTime.new_from_unix_local(entry["date"])
                row = Adw.ActionRow(title=", ".join(f"{name} {total}" for name, total in entry["results"]),
                                    subtitle=date.format("%x"), use_markup=False)
                past.add(row)
            page.add(past)

        view = Adw.ToolbarView(content=page)
        view.add_top_bar(Adw.HeaderBar())
        self.set_child(view)

    def on_again(self, *args):
        self.close()
        self.window.new_game()

    def on_clear(self, *args):
        self.window.game.clear_history()
        self.close()
        self.window.changed()
        self.window.notify_user(_("Past games deleted"), undo=True)


class DicepadWindow(Adw.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(default_width=400, default_height=760, width_request=320, height_request=294,
                         title=_("Dicepad"), **kwargs)
        self.config = load_config()
        self.game = Game.load(DATA_PATH) or Game([self.default_name(1)])
        self.toast = None

        header = Adw.HeaderBar()
        self.undo_button = Gtk.Button(icon_name="edit-undo-symbolic", tooltip_text=_("Undo"),
                                      action_name="win.undo")
        header.pack_start(self.undo_button)
        menu = Gio.Menu()
        section = Gio.Menu()
        section.append(_("New Game"), "win.new-game")
        section.append(_("Add Player…"), "win.add-player")
        section.append(_("Edit Player…"), "win.edit-player")
        section.append(_("Pass the Turn Automatically"), "win.advance")
        menu.append_section(None, section)
        section = Gio.Menu()
        section.append(_("About Dicepad"), "app.about")
        menu.append_section(None, section)
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", tooltip_text=_("Main Menu"),
                                       menu_model=menu, primary=True))
        header.pack_end(Gtk.Button(icon_name="dicepad-standings-symbolic", tooltip_text=_("Standings"),
                                   action_name="win.standings"))

        # Players, side by side, with their totals
        self.chips = Gtk.Box(spacing=6, margin_start=12, margin_end=12, margin_top=3, margin_bottom=9)
        self.chip_scroller = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER,
                                                hscrollbar_policy=Gtk.PolicyType.EXTERNAL, child=self.chips)

        # The sheet: one column on phones, two on wide windows
        self.rows = {}
        upper, upper_list = self.section(_("Upper Section"), UPPER)
        upper_list.append(self.bonus_row())
        lower, lower_list = self.section(_("Lower Section"), LOWER)
        self.sheet = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                             margin_start=12, margin_end=12, margin_top=12, margin_bottom=18)
        self.sheet.append(upper)
        self.sheet.append(lower)
        self.clamp = Adw.Clamp(child=self.sheet, maximum_size=520)
        self.scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, child=self.clamp)
        self.toasts = Adw.ToastOverlay(child=self.scroller)

        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(header)
        view.add_top_bar(self.chip_scroller)
        self.set_content(view)

        wide = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("min-width: 680sp"))
        wide.add_setter(self.sheet, "orientation", Gtk.Orientation.HORIZONTAL)
        wide.add_setter(self.sheet, "homogeneous", True)
        wide.add_setter(self.clamp, "maximum-size", 900)
        self.add_breakpoint(wide)

        self.create_action("undo", self.on_undo, ["<Ctrl>z"])
        self.create_action("new-game", self.on_new_game, ["<Ctrl>n"])
        self.create_action("edit-player", self.on_edit_player, ["F2"])
        self.create_action("add-player", self.on_add_player, ["<Ctrl>plus", "<Ctrl>KP_Add"])
        self.create_action("standings", self.on_standings, ["<Ctrl>r"])
        self.create_action("next-player", lambda *args: self.step_player(1), ["<Ctrl>Page_Down", "<Alt>Right"])
        self.create_action("previous-player", lambda *args: self.step_player(-1), ["<Ctrl>Page_Up", "<Alt>Left"])
        self.create_action("close", lambda *args: self.close(), ["<Ctrl>w"])
        advance = Gio.SimpleAction.new_stateful("advance", None,
                                                GLib.Variant("b", bool(self.config.get("advance", True))))
        advance.connect("change-state", self.on_advance_changed)
        self.add_action(advance)
        self.refresh()

    @staticmethod
    def default_name(number):
        return _("Player {number}").format(number=number)

    def create_action(self, name, callback, shortcuts):
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", callback)
        self.add_action(action)
        self.get_application().set_accels_for_action(f"win.{name}", shortcuts)

    # -- Building the sheet ----------------------------------------------

    def section(self, name, categories):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        heading = Gtk.Box()
        label = Gtk.Label(label=name, xalign=0, hexpand=True)
        label.add_css_class("heading")
        heading.append(label)
        box.append(heading)
        listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START)
        listbox.add_css_class("boxed-list")
        listbox.connect("row-activated", self.on_row_activated)
        for category in categories:
            self.rows[category] = ScoreRow(category)
            listbox.append(self.rows[category])
        box.append(listbox)
        return box, listbox

    def bonus_row(self):
        row = Gtk.ListBoxRow(activatable=False, focusable=False)
        box = Gtk.Box(spacing=12)
        box.add_css_class("score-row")
        sign = Gtk.Label(label=f"+{BONUS}")
        sign.add_css_class("sign")
        sign.set_size_request(36, -1)
        box.append(sign)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, valign=Gtk.Align.CENTER)
        text.append(Gtk.Label(label=_("Bonus"), xalign=0))
        self.bonus_hint = Gtk.Label(xalign=0, ellipsize=3)
        self.bonus_hint.add_css_class("caption")
        self.bonus_hint.add_css_class("dim-label")
        text.append(self.bonus_hint)
        box.append(text)
        self.bonus_value = Gtk.Label(xalign=1)
        self.bonus_value.add_css_class("score-value")
        box.append(self.bonus_value)
        row.set_child(box)
        return row

    def bonus_text(self, player):
        if player.bonus:
            return _("{points} points in this section").format(points=player.upper)
        if not player.bonus_reachable:
            return _("Out of reach")
        text = _("{points} to go").format(points=player.bonus_missing)
        lead = player.bonus_lead
        if lead > 0:
            text += " · " + _("{points} ahead").format(points=lead)
        elif lead < 0:
            text += " · " + _("{points} behind").format(points=-lead)
        return text

    # -- Showing the game ------------------------------------------------

    def changed(self):
        """Show the game and save it."""
        self.refresh()
        try:
            self.game.save(DATA_PATH)
        except OSError as error:
            print(f"Could not save the game: {error}")
            self.notify_user(_("The game could not be saved"))

    def refresh(self):
        player = self.game.player
        for category, row in self.rows.items():
            row.show(player.scores.get(category))
        self.bonus_hint.set_label(self.bonus_text(player))
        self.bonus_value.set_label(str(player.bonus) if player.bonus else "–")
        if player.bonus:
            self.bonus_value.remove_css_class("dim-label")
        else:
            self.bonus_value.add_css_class("dim-label")
        self.lookup_action("undo").set_enabled(self.game.can_undo)
        self.lookup_action("new-game").set_enabled(self.game.started)
        self.refresh_chips()

    def refresh_chips(self):
        while child := self.chips.get_first_child():
            self.chips.remove(child)
        group = selected = None
        for index, player in enumerate(self.game.players):
            chip = Gtk.ToggleButton(active=index == self.game.current)
            chip.add_css_class("chip")
            if group:
                chip.set_group(group)
            group = group or chip
            if chip.get_active():
                selected = chip
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.append(Gtk.Label(label=player.name, ellipsize=3, max_width_chars=12))
            total = Gtk.Label(label=str(player.total))
            total.add_css_class("chip-total")
            box.append(total)
            chip.set_child(box)
            chip.update_property([Gtk.AccessibleProperty.LABEL], [f"{player.name}: {points_text(player.total)}"])
            chip.connect("clicked", self.on_chip_clicked, index)
            self.chips.append(chip)
        add = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=_("Add Player"), action_name="win.add-player",
                         valign=Gtk.Align.CENTER)
        add.add_css_class("flat")
        add.add_css_class("circular")
        self.chips.append(add)
        GLib.idle_add(self.show_chip, selected)

    def show_chip(self, chip):
        """Scroll the selected player into view, once the chips have their size."""
        if chip.get_parent() is self.chips:
            found, bounds = chip.compute_bounds(self.chips)
            if found and bounds.get_width() > 0:
                start = bounds.get_x()
                self.chip_scroller.get_hadjustment().clamp_page(start - 12, start + bounds.get_width() + 48)
        return GLib.SOURCE_REMOVE

    def notify_user(self, text, undo=False):
        if self.toast:
            self.toast.dismiss()
        self.toast = Adw.Toast(title=text, use_markup=False, timeout=5 if undo else 2)
        if undo:
            self.toast.set_button_label(_("Undo"))
            self.toast.set_action_name("win.undo")
        self.toast.connect("dismissed", self.on_toast_dismissed)
        self.toasts.add_toast(self.toast)

    def on_toast_dismissed(self, toast):
        if toast is self.toast:
            self.toast = None

    # -- Scores ----------------------------------------------------------

    def on_row_activated(self, listbox, row):
        category = row.category
        ScoreDialog(category, self.game.player,
                    lambda points: self.enter(category, points),
                    lambda: self.clear(category)).present(self)

    def enter(self, category, points):
        name, before = self.game.player.name, self.game.current
        was_finished = self.game.finished
        self.game.score(category, points, advance=self.lookup_action("advance").get_state().unpack())
        self.changed()
        if self.game.finished and not was_finished:
            StandingsDialog(self).present(self)
        elif self.game.current != before:
            entry = str(points) if points else _("struck out")
            self.notify_user(f"{name}: {title(category)}, {entry}")

    def clear(self, category):
        self.game.clear(category)
        self.changed()

    def on_undo(self, *args):
        self.game.undo()
        if self.toast:
            self.toast.dismiss()
        self.changed()

    # -- Players ---------------------------------------------------------

    def select_player(self, index):
        self.game.current = index
        self.changed()

    def step_player(self, offset):
        self.select_player((self.game.current + offset) % len(self.game.players))

    def on_chip_clicked(self, chip, index):
        if index == self.game.current:
            chip.set_active(True)
            self.on_edit_player()
        else:
            self.select_player(index)

    def on_edit_player(self, *args):
        PlayerDialog(self, self.game.current).present(self)

    def on_add_player(self, *args):
        fallback = self.default_name(len(self.game.players) + 1)
        entry = Gtk.Entry(placeholder_text=fallback, max_length=MAX_NAME, activates_default=True)
        dialog = Adw.AlertDialog(heading=_("Add Player"), extra_child=entry)
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("add", _("Add"))
        dialog.set_response_appearance("add", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("add")
        dialog.set_close_response("cancel")
        dialog.set_focus(entry)

        def on_response(dialog, response):
            if response == "add":
                self.game.add_player(entry.get_text().strip() or fallback)
                self.changed()

        dialog.connect("response", on_response)
        dialog.present(self)

    # -- Games -----------------------------------------------------------

    def new_game(self):
        self.game.new_game()
        self.changed()
        self.scroller.get_vadjustment().set_value(0)

    def on_new_game(self, *args):
        if self.game.finished:
            self.new_game()
            return
        dialog = Adw.AlertDialog(heading=_("Start a New Game?"),
                                 body=_("The players stay, and their sheets are emptied. "
                                        "This game is not finished, so it is not kept under Past Games."))
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("new", _("New Game"))
        dialog.set_response_appearance("new", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_close_response("cancel")
        dialog.connect("response", lambda dialog, response: response == "new" and self.new_game())
        dialog.present(self)

    def on_standings(self, *args):
        StandingsDialog(self).present(self)

    def on_advance_changed(self, action, value):
        action.set_state(value)
        self.config["advance"] = value.unpack()
        save_config(self.config)
