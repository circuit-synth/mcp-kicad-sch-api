"""Tests for pin position calculation (Y-inversion, rotation, mirror).

KiCad coordinate systems:
- Symbol libraries (.kicad_sym): Y-axis points UP (mathematical convention)
- Schematics (.kicad_sch): Y-axis points DOWN (screen convention)

The get_pin_position() method must:
1. Invert Y (library → schematic)
2. Apply rotation (0/90/180/270)
3. Apply mirror (x or y)
4. Add component position offset
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from kicad_sch_api.core.types import Point, SchematicPin, SchematicSymbol


def make_symbol(position, rotation=0, mirror=None, pins=None):
    """Helper to create a SchematicSymbol with given transform and pins."""
    return SchematicSymbol(
        uuid="test-uuid",
        lib_id="Device:R",
        position=Point(*position),
        reference="R1",
        value="10k",
        rotation=rotation,
        mirror=mirror,
        pins=pins or [],
    )


def make_pin(number, position):
    """Helper to create a SchematicPin at given position (in library coords)."""
    return SchematicPin(
        number=number,
        name=f"Pin_{number}",
        position=Point(*position),
    )


class TestPinPositionNoRotation:
    """Test pin position with 0-degree rotation (Y-inversion only)."""

    def test_pin_at_origin(self):
        """Pin at library (0, 0) should map to component position."""
        sym = make_symbol((100, 50), rotation=0, pins=[make_pin("1", (0, 0))])
        pos = sym.get_pin_position("1")
        assert pos is not None
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 50) < 0.001

    def test_pin_positive_y_in_library(self):
        """Pin at library (0, 5) should map to (100, 45) — Y inverted."""
        sym = make_symbol((100, 50), rotation=0, pins=[make_pin("1", (0, 5))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 45) < 0.001  # 50 - 5 = 45

    def test_pin_negative_y_in_library(self):
        """Pin at library (0, -5) should map to (100, 55) — Y inverted."""
        sym = make_symbol((100, 50), rotation=0, pins=[make_pin("1", (0, -5))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 55) < 0.001  # 50 + 5 = 55

    def test_pin_with_x_offset(self):
        """Pin at library (3, 2) should map to (103, 48)."""
        sym = make_symbol((100, 50), rotation=0, pins=[make_pin("1", (3, 2))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 103) < 0.001
        assert abs(pos.y - 48) < 0.001  # 50 - 2 = 48


class TestPinPositionRotation90:
    """Test pin position with 90-degree rotation.

    After Y-inversion: local = (pin_x, -pin_y)
    After 90° rotation: dx = local_y, dy = -local_x
    """

    def test_pin_at_origin_90(self):
        sym = make_symbol((100, 50), rotation=90, pins=[make_pin("1", (0, 0))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 50) < 0.001

    def test_pin_positive_x_90(self):
        """Pin at library (5, 0): local=(5, 0), 90° → dx=0, dy=-5."""
        sym = make_symbol((100, 50), rotation=90, pins=[make_pin("1", (5, 0))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 45) < 0.001  # 50 + (-5) = 45

    def test_pin_positive_y_90(self):
        """Pin at library (0, 5): local=(0, -5), 90° → dx=-5, dy=0."""
        sym = make_symbol((100, 50), rotation=90, pins=[make_pin("1", (0, 5))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 95) < 0.001  # 100 + (-5) = 95
        assert abs(pos.y - 50) < 0.001


class TestPinPositionRotation180:
    """Test pin position with 180-degree rotation.

    After Y-inversion: local = (pin_x, -pin_y)
    After 180° rotation: dx = -local_x, dy = -local_y
    """

    def test_pin_positive_y_180(self):
        """Pin at library (0, 5): local=(0, -5), 180° → dx=0, dy=5."""
        sym = make_symbol((100, 50), rotation=180, pins=[make_pin("1", (0, 5))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 55) < 0.001  # 50 + 5 = 55

    def test_pin_positive_x_180(self):
        """Pin at library (3, 0): local=(3, 0), 180° → dx=-3, dy=0."""
        sym = make_symbol((100, 50), rotation=180, pins=[make_pin("1", (3, 0))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 97) < 0.001  # 100 - 3
        assert abs(pos.y - 50) < 0.001


class TestPinPositionRotation270:
    """Test pin position with 270-degree rotation.

    After Y-inversion: local = (pin_x, -pin_y)
    After 270° rotation: dx = -local_y, dy = local_x
    """

    def test_pin_positive_x_270(self):
        """Pin at library (5, 0): local=(5, 0), 270° → dx=0, dy=5."""
        sym = make_symbol((100, 50), rotation=270, pins=[make_pin("1", (5, 0))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 55) < 0.001  # 50 + 5

    def test_pin_positive_y_270(self):
        """Pin at library (0, 5): local=(0, -5), 270° → dx=5, dy=0."""
        sym = make_symbol((100, 50), rotation=270, pins=[make_pin("1", (0, 5))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 105) < 0.001  # 100 + 5
        assert abs(pos.y - 50) < 0.001


class TestPinPositionMirror:
    """Test pin position with mirror transforms."""

    def test_mirror_x(self):
        """Mirror X should negate dy."""
        # Pin at library (0, 5): local=(0, -5), 0° → dx=0, dy=-5
        # Mirror X: dy = -(-5) = 5
        sym = make_symbol((100, 50), rotation=0, mirror="x",
                          pins=[make_pin("1", (0, 5))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 55) < 0.001  # 50 + 5

    def test_mirror_y(self):
        """Mirror Y should negate dx."""
        # Pin at library (3, 0): local=(3, 0), 0° → dx=3, dy=0
        # Mirror Y: dx = -3
        sym = make_symbol((100, 50), rotation=0, mirror="y",
                          pins=[make_pin("1", (3, 0))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 97) < 0.001  # 100 - 3
        assert abs(pos.y - 50) < 0.001

    def test_no_mirror(self):
        """No mirror should not change anything."""
        sym = make_symbol((100, 50), rotation=0, mirror=None,
                          pins=[make_pin("1", (3, 5))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 103) < 0.001
        assert abs(pos.y - 45) < 0.001  # 50 - 5


class TestPinPositionEdgeCases:
    """Edge cases for pin positioning."""

    def test_nonexistent_pin(self):
        """Requesting a pin that doesn't exist should return None."""
        sym = make_symbol((100, 50), pins=[make_pin("1", (0, 0))])
        assert sym.get_pin_position("99") is None

    def test_no_pins(self):
        """Symbol with no pins, requesting any pin returns None."""
        sym = make_symbol((100, 50), pins=[])
        assert sym.get_pin_position("1") is None

    def test_rotation_with_mirror_combined(self):
        """Test rotation + mirror together."""
        # Pin at library (5, 0): local=(5, 0)
        # 90° rotation: dx=0, dy=-5
        # Mirror X: dy = -(-5) = 5
        sym = make_symbol((100, 50), rotation=90, mirror="x",
                          pins=[make_pin("1", (5, 0))])
        pos = sym.get_pin_position("1")
        assert abs(pos.x - 100) < 0.001
        assert abs(pos.y - 55) < 0.001  # 50 + 5
