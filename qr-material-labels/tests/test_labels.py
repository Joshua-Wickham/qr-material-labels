import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from labels import LabelError, Material, decode, encode, print_labels, validate_against_master  # noqa: E402
from time_study import compare  # noqa: E402

M = Material("MAT-10001", "L245001", 25, "KG", "A-01-1", date(2026, 12, 7), "Tungsten powder")


def test_round_trip():
    assert decode(encode(M)) == Material("MAT-10001", "L245001", 25.0, "KG", "A-01-1", date(2026, 12, 7))


def test_tampered_label_is_rejected():
    tampered = encode(M).replace("|25|", "|250|")
    with pytest.raises(LabelError, match="check value"):
        decode(tampered)


def test_wrong_format_is_rejected():
    with pytest.raises(LabelError, match="not a material label"):
        decode("hello world")


def test_separator_in_field_is_refused():
    with pytest.raises(LabelError):
        encode(Material("MAT|1", "L1", 1, "EA", "A-01-1", date(2026, 1, 1)))


def test_master_data_checks():
    master = {"MAT-10001": {"uom": "LB", "lot_controlled": "Y"}}
    assert validate_against_master(M, master) == ["UOM KG does not match item master UOM LB"]
    assert validate_against_master(M, {}) == ["item MAT-10001 is not in the item master"]


def test_pdf_is_written(tmp_path):
    out = tmp_path / "labels.pdf"
    print_labels([M, M], out)
    assert out.read_bytes()[:4] == b"%PDF"


def test_time_study_math():
    df = pd.DataFrame({"method": ["manual", "manual", "qr", "qr"], "seconds": [100, 100, 80, 80]})
    r = compare(df, weekly_volume=360)
    assert r["time_saved_pct"] == 20.0 and r["labor_hours_saved_per_week"] == 2.0
