"""Tests for the vendored kicad-sch-api parser fixes.

Tests cover:
- _parse_label: label text, position, rotation, size, uuid
- _parse_wire: points, stroke, uuid
- _parse_junction: position, diameter, color, uuid
- _parse_lib_symbols: raw S-expression passthrough per symbol
- Raw element passthrough for unknown types (global_label, text, etc.)
"""

import sys
from pathlib import Path

import pytest
import sexpdata

# Ensure vendored library is importable
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from kicad_sch_api.core.parser import SExpressionParser


@pytest.fixture
def parser():
    return SExpressionParser(preserve_format=False)


class TestParseLabel:
    """Test _parse_label parser method."""

    def test_basic_label(self, parser):
        """Parse a standard label with text, position, and uuid."""
        sexp = [
            sexpdata.Symbol("label"), "VCC",
            [sexpdata.Symbol("at"), 100.0, 50.0, 0],
            [sexpdata.Symbol("effects"),
             [sexpdata.Symbol("font"),
              [sexpdata.Symbol("size"), 1.27, 1.27]]],
            [sexpdata.Symbol("uuid"), "abc-123"],
        ]
        result = parser._parse_label(sexp)
        assert result is not None
        assert result["text"] == "VCC"
        assert result["position"]["x"] == 100.0
        assert result["position"]["y"] == 50.0
        assert result["rotation"] == 0
        assert result["size"] == 1.27
        assert result["uuid"] == "abc-123"

    def test_label_with_rotation(self, parser):
        """Parse a label with non-zero rotation."""
        sexp = [
            sexpdata.Symbol("label"), "SDA",
            [sexpdata.Symbol("at"), 75.0, 80.0, 90],
            [sexpdata.Symbol("effects"),
             [sexpdata.Symbol("font"),
              [sexpdata.Symbol("size"), 1.5, 1.5]]],
            [sexpdata.Symbol("uuid"), "def-456"],
        ]
        result = parser._parse_label(sexp)
        assert result["rotation"] == 90
        assert result["size"] == 1.5

    def test_label_without_rotation(self, parser):
        """Parse a label where (at x y) has no angle field."""
        sexp = [
            sexpdata.Symbol("label"), "GND",
            [sexpdata.Symbol("at"), 10.0, 20.0],
            [sexpdata.Symbol("uuid"), "gnd-uuid"],
        ]
        result = parser._parse_label(sexp)
        assert result["rotation"] == 0
        assert result["size"] == 1.27  # default

    def test_label_no_effects(self, parser):
        """Parse a label without effects block — should use default size."""
        sexp = [
            sexpdata.Symbol("label"), "CLK",
            [sexpdata.Symbol("at"), 0.0, 0.0, 180],
            [sexpdata.Symbol("uuid"), "clk-uuid"],
        ]
        result = parser._parse_label(sexp)
        assert result["text"] == "CLK"
        assert result["size"] == 1.27


class TestParseWire:
    """Test _parse_wire parser method."""

    def test_basic_wire(self, parser):
        """Parse a wire with two points and uuid."""
        sexp = [
            sexpdata.Symbol("wire"),
            [sexpdata.Symbol("pts"),
             [sexpdata.Symbol("xy"), 100.0, 50.0],
             [sexpdata.Symbol("xy"), 150.0, 50.0]],
            [sexpdata.Symbol("stroke"),
             [sexpdata.Symbol("width"), 0],
             [sexpdata.Symbol("type"), sexpdata.Symbol("default")]],
            [sexpdata.Symbol("uuid"), "wire-abc"],
        ]
        result = parser._parse_wire(sexp)
        assert result is not None
        assert len(result["points"]) == 2
        assert result["points"][0] == {"x": 100.0, "y": 50.0}
        assert result["points"][1] == {"x": 150.0, "y": 50.0}
        assert result["stroke_width"] == 0
        assert result["stroke_type"] == "default"
        assert result["uuid"] == "wire-abc"

    def test_wire_with_stroke(self, parser):
        """Parse a wire with non-zero stroke width."""
        sexp = [
            sexpdata.Symbol("wire"),
            [sexpdata.Symbol("pts"),
             [sexpdata.Symbol("xy"), 10.0, 20.0],
             [sexpdata.Symbol("xy"), 30.0, 40.0]],
            [sexpdata.Symbol("stroke"),
             [sexpdata.Symbol("width"), 0.5],
             [sexpdata.Symbol("type"), sexpdata.Symbol("solid")]],
            [sexpdata.Symbol("uuid"), "wire-stroke"],
        ]
        result = parser._parse_wire(sexp)
        assert result["stroke_width"] == 0.5
        assert result["stroke_type"] == "solid"

    def test_wire_fewer_than_two_points_returns_none(self, parser):
        """Wire with fewer than 2 points should return None."""
        sexp = [
            sexpdata.Symbol("wire"),
            [sexpdata.Symbol("pts"),
             [sexpdata.Symbol("xy"), 10.0, 20.0]],
            [sexpdata.Symbol("uuid"), "wire-bad"],
        ]
        result = parser._parse_wire(sexp)
        assert result is None

    def test_wire_no_stroke(self, parser):
        """Parse a wire without stroke section — should use defaults."""
        sexp = [
            sexpdata.Symbol("wire"),
            [sexpdata.Symbol("pts"),
             [sexpdata.Symbol("xy"), 0.0, 0.0],
             [sexpdata.Symbol("xy"), 10.0, 0.0]],
            [sexpdata.Symbol("uuid"), "wire-nostroke"],
        ]
        result = parser._parse_wire(sexp)
        assert result["stroke_width"] == 0
        assert result["stroke_type"] == "default"


class TestParseJunction:
    """Test _parse_junction parser method."""

    def test_basic_junction(self, parser):
        """Parse a junction with position, diameter, color, uuid."""
        sexp = [
            sexpdata.Symbol("junction"),
            [sexpdata.Symbol("at"), 50.0, 75.0],
            [sexpdata.Symbol("diameter"), 0],
            [sexpdata.Symbol("color"), 0, 0, 0, 0],
            [sexpdata.Symbol("uuid"), "junc-123"],
        ]
        result = parser._parse_junction(sexp)
        assert result is not None
        assert result["position"]["x"] == 50.0
        assert result["position"]["y"] == 75.0
        assert result["diameter"] == 0
        assert result["color"] == (0, 0, 0, 0)
        assert result["uuid"] == "junc-123"

    def test_junction_with_custom_color(self, parser):
        """Parse a junction with non-default color."""
        sexp = [
            sexpdata.Symbol("junction"),
            [sexpdata.Symbol("at"), 10.0, 20.0],
            [sexpdata.Symbol("diameter"), 1.5],
            [sexpdata.Symbol("color"), 255, 0, 0, 255],
            [sexpdata.Symbol("uuid"), "junc-red"],
        ]
        result = parser._parse_junction(sexp)
        assert result["diameter"] == 1.5
        assert result["color"] == (255, 0, 0, 255)

    def test_junction_minimal(self, parser):
        """Parse a junction with only position."""
        sexp = [
            sexpdata.Symbol("junction"),
            [sexpdata.Symbol("at"), 5.0, 10.0],
        ]
        result = parser._parse_junction(sexp)
        assert result["position"]["x"] == 5.0
        assert result["position"]["y"] == 10.0
        assert result["uuid"] is None  # no uuid provided


class TestParseLibSymbols:
    """Test _parse_lib_symbols parser method."""

    def test_stores_raw_sexp(self, parser):
        """lib_symbols should store raw S-expression per symbol name."""
        sym_r = [sexpdata.Symbol("symbol"), "Device:R",
                 [sexpdata.Symbol("pin_numbers")],
                 [sexpdata.Symbol("pin_names")]]
        sym_c = [sexpdata.Symbol("symbol"), "Device:C",
                 [sexpdata.Symbol("pin_numbers")]]
        sexp = [sexpdata.Symbol("lib_symbols"), sym_r, sym_c]

        result = parser._parse_lib_symbols(sexp)
        assert "Device:R" in result
        assert "Device:C" in result
        # Raw S-expression preserved
        assert result["Device:R"] is sym_r
        assert result["Device:C"] is sym_c

    def test_empty_lib_symbols(self, parser):
        """Empty lib_symbols block should return empty dict."""
        sexp = [sexpdata.Symbol("lib_symbols")]
        result = parser._parse_lib_symbols(sexp)
        assert result == {}

    def test_non_symbol_children_ignored(self, parser):
        """Non-symbol children in lib_symbols should be skipped."""
        sexp = [
            sexpdata.Symbol("lib_symbols"),
            [sexpdata.Symbol("not_a_symbol"), "foo"],
            [sexpdata.Symbol("symbol"), "Device:R", [sexpdata.Symbol("pin_numbers")]],
        ]
        result = parser._parse_lib_symbols(sexp)
        assert len(result) == 1
        assert "Device:R" in result


class TestRawElementPassthrough:
    """Test that unknown element types are preserved via _raw_elements."""

    def test_unknown_elements_collected(self, parser):
        """Elements not in _KNOWN_TYPES should end up in _raw_elements."""
        global_label = [sexpdata.Symbol("global_label"), "MISO",
                        [sexpdata.Symbol("shape"), sexpdata.Symbol("input")]]
        no_connect = [sexpdata.Symbol("no_connect"),
                      [sexpdata.Symbol("at"), 100, 100],
                      [sexpdata.Symbol("uuid"), "nc-1"]]
        text_elem = [sexpdata.Symbol("text"), "Note: check values"]

        sexp_data = [
            sexpdata.Symbol("kicad_sch"),
            [sexpdata.Symbol("version"), 20231120],
            [sexpdata.Symbol("generator"), "test"],
            [sexpdata.Symbol("uuid"), "test-uuid"],
            global_label,
            no_connect,
            text_elem,
        ]

        result = parser._sexp_to_schematic_data(sexp_data)
        raw = result["_raw_elements"]
        assert len(raw) == 3
        # Verify they're the exact same objects
        assert raw[0] is global_label
        assert raw[1] is no_connect
        assert raw[2] is text_elem

    def test_known_elements_not_in_raw(self, parser):
        """Known element types (wire, label, junction) should NOT be in _raw_elements."""
        wire = [sexpdata.Symbol("wire"),
                [sexpdata.Symbol("pts"),
                 [sexpdata.Symbol("xy"), 0, 0],
                 [sexpdata.Symbol("xy"), 10, 0]],
                [sexpdata.Symbol("uuid"), "w1"]]
        label = [sexpdata.Symbol("label"), "VCC",
                 [sexpdata.Symbol("at"), 0, 0, 0],
                 [sexpdata.Symbol("uuid"), "l1"]]

        sexp_data = [
            sexpdata.Symbol("kicad_sch"),
            [sexpdata.Symbol("version"), 20231120],
            [sexpdata.Symbol("uuid"), "test-uuid"],
            wire,
            label,
        ]

        result = parser._sexp_to_schematic_data(sexp_data)
        assert len(result["_raw_elements"]) == 0
        assert len(result["wires"]) == 1
        assert len(result["labels"]) == 1

    def test_raw_elements_survive_serialization(self, parser):
        """Raw elements should appear in the output of _schematic_data_to_sexp."""
        raw_elem = [sexpdata.Symbol("global_label"), "TEST_NET",
                    [sexpdata.Symbol("shape"), sexpdata.Symbol("output")]]

        schematic_data = {
            "version": "20231120",
            "generator": "test",
            "uuid": "test-uuid",
            "paper": "A4",
            "title_block": {},
            "components": [],
            "wires": [],
            "junctions": [],
            "labels": [],
            "lib_symbols": {},
            "sheet_instances": [],
            "symbol_instances": [],
            "embedded_fonts": None,
            "_raw_elements": [raw_elem],
        }

        sexp_out = parser._schematic_data_to_sexp(schematic_data)
        # The raw element should be in the output
        assert raw_elem in sexp_out
