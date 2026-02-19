"""Round-trip test: load a real schematic, save it, reload it, verify nothing is lost.

Uses the track geometry car schematic as the reference file.
"""

import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import kicad_sch_api as ksa

# Reference schematic - the track geometry car
REFERENCE_SCH = Path("/Volumes/Files/claude/KiCAD-mcp-extensions/track_geometry_car.kicad_sch")


@pytest.fixture
def reference_schematic():
    """Load the reference schematic."""
    if not REFERENCE_SCH.exists():
        pytest.skip(f"Reference schematic not found: {REFERENCE_SCH}")
    return ksa.load_schematic(str(REFERENCE_SCH))


@pytest.fixture
def roundtrip_schematic(reference_schematic):
    """Save reference schematic to temp file and reload it."""
    with tempfile.NamedTemporaryFile(suffix=".kicad_sch", delete=False) as f:
        temp_path = f.name

    try:
        reference_schematic.save(temp_path)
        reloaded = ksa.load_schematic(temp_path)
        yield reference_schematic, reloaded
    finally:
        os.unlink(temp_path)


class TestRoundTrip:
    """Verify all data survives a load → save → reload cycle."""

    def test_component_count(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        assert len(reloaded._data["components"]) == len(original._data["components"])

    def test_component_count_is_16(self, roundtrip_schematic):
        """Sanity check: track geometry car has exactly 16 components."""
        _, reloaded = roundtrip_schematic
        assert len(reloaded._data["components"]) == 16

    def test_wire_count(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        assert len(reloaded._data["wires"]) == len(original._data["wires"])

    def test_wire_count_is_3(self, roundtrip_schematic):
        _, reloaded = roundtrip_schematic
        assert len(reloaded._data["wires"]) == 3

    def test_label_count(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        assert len(reloaded._data["labels"]) == len(original._data["labels"])

    def test_label_count_is_43(self, roundtrip_schematic):
        _, reloaded = roundtrip_schematic
        assert len(reloaded._data["labels"]) == 43

    def test_lib_symbol_count(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        assert len(reloaded._data["lib_symbols"]) == len(original._data["lib_symbols"])

    def test_lib_symbol_count_is_10(self, roundtrip_schematic):
        _, reloaded = roundtrip_schematic
        assert len(reloaded._data["lib_symbols"]) == 10

    def test_raw_element_count(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        assert len(reloaded._data["_raw_elements"]) == len(original._data["_raw_elements"])

    def test_raw_element_count_is_9(self, roundtrip_schematic):
        _, reloaded = roundtrip_schematic
        assert len(reloaded._data["_raw_elements"]) == 9

    def test_label_uuids_preserved(self, roundtrip_schematic):
        """Every label UUID in the original should exist in the reloaded version."""
        original, reloaded = roundtrip_schematic
        orig_uuids = {lbl["uuid"] for lbl in original._data["labels"]}
        reload_uuids = {lbl["uuid"] for lbl in reloaded._data["labels"]}
        assert orig_uuids == reload_uuids

    def test_label_texts_preserved(self, roundtrip_schematic):
        """All label texts should survive round-trip."""
        original, reloaded = roundtrip_schematic
        orig_texts = sorted(lbl["text"] for lbl in original._data["labels"])
        reload_texts = sorted(lbl["text"] for lbl in reloaded._data["labels"])
        assert orig_texts == reload_texts

    def test_wire_uuids_preserved(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        orig_uuids = {w["uuid"] for w in original._data["wires"]}
        reload_uuids = {w["uuid"] for w in reloaded._data["wires"]}
        assert orig_uuids == reload_uuids

    def test_wire_points_preserved(self, roundtrip_schematic):
        """Wire endpoints should survive round-trip."""
        original, reloaded = roundtrip_schematic
        for orig_wire in original._data["wires"]:
            # Find matching wire in reloaded by UUID
            matches = [w for w in reloaded._data["wires"] if w["uuid"] == orig_wire["uuid"]]
            assert len(matches) == 1, f"Wire {orig_wire['uuid']} not found after round-trip"
            assert len(matches[0]["points"]) == len(orig_wire["points"])
            for op, rp in zip(orig_wire["points"], matches[0]["points"]):
                assert abs(op["x"] - rp["x"]) < 0.001
                assert abs(op["y"] - rp["y"]) < 0.001

    def test_lib_symbol_keys_preserved(self, roundtrip_schematic):
        """All lib_symbol names should survive round-trip."""
        original, reloaded = roundtrip_schematic
        assert set(original._data["lib_symbols"].keys()) == set(reloaded._data["lib_symbols"].keys())

    def test_component_references_preserved(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        orig_refs = sorted(c["reference"] for c in original._data["components"])
        reload_refs = sorted(c["reference"] for c in reloaded._data["components"])
        assert orig_refs == reload_refs

    def test_component_values_preserved(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        orig_vals = sorted(
            (c["reference"], c["value"]) for c in original._data["components"]
        )
        reload_vals = sorted(
            (c["reference"], c["value"]) for c in reloaded._data["components"]
        )
        assert orig_vals == reload_vals

    def test_component_positions_preserved(self, roundtrip_schematic):
        original, reloaded = roundtrip_schematic
        for orig_comp in original._data["components"]:
            ref = orig_comp["reference"]
            matches = [c for c in reloaded._data["components"] if c["reference"] == ref]
            assert len(matches) == 1, f"Component {ref} not found after round-trip"
            rcomp = matches[0]
            # Position may be a Point object or a dict depending on parse path
            def get_xy(pos):
                if isinstance(pos, dict):
                    return pos["x"], pos["y"]
                return pos.x, pos.y
            ox, oy = get_xy(orig_comp["position"])
            rx, ry = get_xy(rcomp["position"])
            assert abs(ox - rx) < 0.001
            assert abs(oy - ry) < 0.001


class TestRoundTripNewElements:
    """Test that programmatically-added elements survive round-trip."""

    def test_added_wire_survives(self):
        """A wire added via add_wire() should survive save→load."""
        sch = ksa.create_schematic("Wire Round-Trip Test")
        wire_uuid = sch.add_wire(start=(50, 50), end=(100, 50))

        with tempfile.NamedTemporaryFile(suffix=".kicad_sch", delete=False) as f:
            temp_path = f.name

        try:
            sch.save(temp_path)
            sch2 = ksa.load_schematic(temp_path)
            wires = sch2._data.get("wires", [])
            assert len(wires) >= 1
            # Find our wire
            found = [w for w in wires if w.get("uuid") == wire_uuid]
            assert len(found) == 1
            assert len(found[0]["points"]) == 2
        finally:
            os.unlink(temp_path)

    def test_added_label_survives(self):
        """A label added via add_label() should survive save→load."""
        sch = ksa.create_schematic("Label Round-Trip Test")
        label_uuid = sch.add_label(text="MY_NET", position=(75, 75))

        with tempfile.NamedTemporaryFile(suffix=".kicad_sch", delete=False) as f:
            temp_path = f.name

        try:
            sch.save(temp_path)
            sch2 = ksa.load_schematic(temp_path)
            labels = sch2._data.get("labels", [])
            found = [l for l in labels if l.get("uuid") == label_uuid]
            assert len(found) == 1
            assert found[0]["text"] == "MY_NET"
        finally:
            os.unlink(temp_path)
