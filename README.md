<p align="center">
  <img src="data/icons/hicolor/scalable/apps/io.github.woidboy.Dicepad.svg" width="128" alt="">
</p>

# Dicepad

The score sheet for the classic game with five dice, for Linux phones and
desktops. You roll real dice, the app keeps the scores. Written with GTK 4 and
libadwaita for GNOME 51.

<p align="center">
  <img src="data/screenshots/sheet.png" width="200" alt="The score sheet of the current player">
  <img src="data/screenshots/entry.png" width="200" alt="Entering a score with one tap">
  <img src="data/screenshots/standings.png" width="200" alt="The standings and past games">
</p>

## Features

- **One-tap entry:** tap a field, then the score. Only scores that five dice can
  make are offered
- Any number of players, with their totals always in view. After an entry the
  turn passes to the next player; this can be switched off in the main menu
- Totals and bonus are added up for you. The bonus row shows the points still
  missing, and whether you are ahead of or behind three of each number
- Undo for every change, also for removed players and new games
- The game is saved after every entry and is still there after a restart
- Standings, and a list of past games
- Tap the selected player to rename, move or remove them
- Both sections side by side on wide windows
- English and German

## Scoring

| Field | Points |
| --- | --- |
| Ones to Sixes | The sum of the dice with that number |
| Bonus | 35, from 63 points in the upper section |
| Three of a Kind, Four of a Kind, Chance | The sum of all dice |
| Full House | 25 |
| Small Straight / Large Straight | 30 / 40 |
| Five of a Kind | 50 |

## Install on a phone

Download `dicepad-aarch64.flatpak` from the
[latest release](https://github.com/woidboy/dicepad/releases/latest), then:

```sh
flatpak install --user dicepad-aarch64.flatpak
```

## Build and run with Flatpak

```sh
flatpak install flathub org.gnome.Sdk//51 org.gnome.Platform//51
flatpak-builder --user --install --force-clean _build build-aux/flatpak/io.github.woidboy.Dicepad.yml
flatpak run io.github.woidboy.Dicepad
```

To build an aarch64 bundle for a phone on an x86_64 machine, install
`qemu-user-static` and add `--arch=aarch64`. Then make a single-file bundle:

```sh
flatpak-builder --arch=aarch64 --repo=repo --force-clean _build-arm build-aux/flatpak/io.github.woidboy.Dicepad.yml
flatpak build-bundle --arch=aarch64 --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo \
  repo dicepad-aarch64.flatpak io.github.woidboy.Dicepad
```

The GitHub Actions workflow in `.github/workflows/flatpak.yml` builds the
aarch64 bundle on every pushed branch, on GitHub's native Arm runner, and
uploads it as an artifact.

## Develop without Flatpak

Requires Python 3, PyGObject, GTK 4, libadwaita 1.5 or newer, Meson and gettext.

```sh
meson setup _build --prefix="$PWD/_install"
meson install -C _build
XDG_DATA_DIRS="$PWD/_install/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}" _install/bin/dicepad
```

Tests: `python3 -m pytest tests` and `meson test -C _build`

## Release

1. Set the version in `meson.build` and add a `<release>` to
   `data/io.github.woidboy.Dicepad.metainfo.xml`
2. Commit as "Release 0.2.0" and push
3. `git tag -a v0.2.0 -m "Dicepad 0.2.0" && git push origin v0.2.0`

The workflow then builds the bundle, runs the tests and publishes the GitHub
release with the bundle attached. The release notes come from the metainfo
file; the release job stops if the versions do not match.

## Layout

| File | Purpose |
| --- | --- |
| `src/dicepad/game.py` | Rules, players, undo and saving, without GTK |
| `src/dicepad/window.py` | The score sheet and its dialogs |
| `src/dicepad/main.py` | Application and About dialog |
| `po/` | Translations |
| `tools/release_notes.py` | Release notes from the metainfo file |
| `build-aux/flatpak/` | Flatpak manifest (GNOME 51 runtime) |

## Credits

Dicepad was developed with the help of
[Claude](https://claude.ai), an AI assistant by [Anthropic](https://www.anthropic.com).

## License

GPL-3.0-or-later
