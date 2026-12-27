#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Print the GitHub release notes for a tag, taken from the app's metainfo."""

import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
METAINFO = ROOT / "data" / "io.github.woidboy.Dicepad.metainfo.xml"


def notes(tag):
    version = tag.removeprefix("v")
    built = re.search(r"version: '([^']+)'", (ROOT / "meson.build").read_text(encoding="utf-8")).group(1)
    if built != version:
        sys.exit(f"The tag says {version}, but meson.build says {built}")
    release = ET.parse(METAINFO).find(f"releases/release[@version='{version}']")
    if release is None:
        sys.exit(f"The metainfo file has no release {version}")
    lines = []
    lang = "{http://www.w3.org/XML/1998/namespace}lang"
    for element in (e for e in release.find("description") if lang not in e.attrib):
        if element.tag == "ul":
            lines += [f"- {' '.join(item.text.split())}" for item in element if lang not in item.attrib] + [""]
        else:
            lines += [" ".join(element.text.split()), ""]
    lines += ["Install (aarch64):", "", "```sh", "flatpak install --user dicepad-aarch64.flatpak", "```"]
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: release_notes.py v1.2.3")
    print(notes(sys.argv[1]))
