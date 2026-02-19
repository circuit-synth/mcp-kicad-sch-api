"""Tests for add_wire functionality.

Validates that:
- add_wire() creates a valid wire in the WireCollection
- Wire has correct start/end points
- Wire UUID is returned and valid
- Wire appears in schematic data
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import kicad_sch_api as ksa


class TestAddWire:
    """Test the Schematic.add_wire() method."""

    def test_add_wire_returns_uuid(self):
        """add_wire should return a non-empty UUID string."""
        sch = ksa.create_schematic("Test")
        uuid = sch.add_wire(start=(50, 50), end=(100, 50))
        assert uuid is not None
        assert isinstance(uuid, str)
        assert len(uuid) > 0

    def test_add_wire_creates_wire_in_collection(self):
        """Wire should appear in the WireCollection."""
        sch = ksa.create_schematic("Test")
        sch.add_wire(start=(50, 50), end=(100, 50))
        assert len(sch.wires) == 1

    def test_add_wire_correct_endpoints(self):
        """Wire start and end points should match what was provided."""
        sch = ksa.create_schematic("Test")
        sch.add_wire(start=(50, 50), end=(100, 50))
        wire = list(sch.wires)[0]
        assert abs(wire.start.x - 50) < 0.001
        assert abs(wire.start.y - 50) < 0.001
        assert abs(wire.end.x - 100) < 0.001
        assert abs(wire.end.y - 50) < 0.001

    def test_add_multiple_wires(self):
        """Adding multiple wires should all appear in the collection."""
        sch = ksa.create_schematic("Test")
        u1 = sch.add_wire(start=(0, 0), end=(10, 0))
        u2 = sch.add_wire(start=(20, 20), end=(30, 20))
        u3 = sch.add_wire(start=(40, 40), end=(50, 40))
        assert len(sch.wires) == 3
        assert u1 != u2 != u3

    def test_add_wire_vertical(self):
        """Vertical wire should be recognized as vertical."""
        sch = ksa.create_schematic("Test")
        sch.add_wire(start=(50, 10), end=(50, 90))
        wire = list(sch.wires)[0]
        assert wire.is_vertical()
        assert not wire.is_horizontal()

    def test_add_wire_horizontal(self):
        """Horizontal wire should be recognized as horizontal."""
        sch = ksa.create_schematic("Test")
        sch.add_wire(start=(10, 50), end=(90, 50))
        wire = list(sch.wires)[0]
        assert wire.is_horizontal()
        assert not wire.is_vertical()

    def test_add_wire_with_point_objects(self):
        """add_wire should accept Point objects too."""
        from kicad_sch_api.core.types import Point
        sch = ksa.create_schematic("Test")
        sch.add_wire(start=Point(25, 30), end=Point(75, 30))
        wire = list(sch.wires)[0]
        assert abs(wire.start.x - 25) < 0.001
        assert abs(wire.end.x - 75) < 0.001


class TestRemoveLabel:
    """Test remove_label works now that parser populates UUIDs."""

    def test_remove_label_by_uuid(self):
        """Labels added via add_label should be removable by UUID."""
        sch = ksa.create_schematic("Test")
        uuid = sch.add_label(text="TEST_NET", position=(50, 50))
        assert uuid is not None

        # Label should exist in data
        labels = sch._data.get("labels", [])
        found = [l for l in labels if l.get("uuid") == uuid]
        assert len(found) == 1

        # Remove it
        result = sch.remove_label(uuid)
        assert result is True

        # Should be gone
        labels = sch._data.get("labels", [])
        found = [l for l in labels if l.get("uuid") == uuid]
        assert len(found) == 0

    def test_remove_nonexistent_label(self):
        """Removing a label with a nonexistent UUID should return False."""
        sch = ksa.create_schematic("Test")
        result = sch.remove_label("nonexistent-uuid")
        assert result is False
