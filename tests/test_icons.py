# SPDX-License-Identifier: GPL-3.0-or-later

import pathlib

import pytest

ICONS = sorted((pathlib.Path(__file__).parent.parent / "data" / "icons").rglob("*-symbolic.svg"))


@pytest.mark.parametrize("path", ICONS, ids=lambda path: path.stem)
def test_symbolic_icons_use_filled_shapes_only(path):
    """GTK recolours symbolic icons by filling every shape, so outlines become solid squares."""
    svg = path.read_text(encoding="utf-8")
    assert "stroke" not in svg and 'fill="none"' not in svg


def test_icons_are_found():
    assert len(ICONS) == 8
