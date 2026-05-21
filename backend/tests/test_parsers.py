"""Edge-case tests for CSV / XLSX / JSON parsers.

Covers: round-trip, empty input, malformed input, large input (10k rows),
unicode, quoted commas, integer-only columns.
"""
from __future__ import annotations

import io

import pandas as pd
import pytest

from app.parsers.csv_parser import parse_csv
from app.parsers.json_parser import parse_json
from app.parsers.xlsx_parser import parse_xlsx


# ── CSV ─────────────────────────────────────────────────────────────────────

class TestCsvParser:
    def test_round_trip(self, csv_bytes: bytes, sample_df: pd.DataFrame) -> None:
        df = parse_csv(csv_bytes)
        assert len(df) == len(sample_df)
        assert list(df.columns) == list(sample_df.columns)

    def test_empty_input_raises(self) -> None:
        with pytest.raises(Exception):
            parse_csv(b"")

    def test_header_only_yields_zero_rows(self) -> None:
        df = parse_csv(b"a,b,c\n")
        assert len(df) == 0
        assert list(df.columns) == ["a", "b", "c"]

    def test_short_rows_padded_with_nan(self) -> None:
        # Pandas tolerates rows with *fewer* fields than the header — it
        # pads with NaN. Rows with extra fields raise (covered separately).
        df = parse_csv(b"a,b,c\n1,2,3\n4,5\n")
        assert len(df) == 2
        assert pd.isna(df.iloc[1]["c"])

    def test_too_many_fields_raises(self) -> None:
        with pytest.raises(Exception):
            parse_csv(b"a,b,c\n1,2,3\n6,7,8,9\n")

    def test_unicode_content(self) -> None:
        df = parse_csv("name,city\nÁlvaro,São Paulo\n李雷,北京\n".encode("utf-8"))
        assert df.shape == (2, 2)
        assert df.iloc[1]["city"] == "北京"

    def test_quoted_commas(self) -> None:
        df = parse_csv(b'a,b\n"hello, world",1\n"x,y,z",2\n')
        assert df.iloc[0]["a"] == "hello, world"
        assert df.iloc[1]["a"] == "x,y,z"

    def test_large_input_10k_rows(self) -> None:
        df_in = pd.DataFrame({"i": range(10_000), "v": range(10_000)})
        buf = io.StringIO()
        df_in.to_csv(buf, index=False)
        df_out = parse_csv(buf.getvalue().encode("utf-8"))
        assert len(df_out) == 10_000
        assert df_out["i"].iloc[-1] == 9_999


# ── XLSX ────────────────────────────────────────────────────────────────────

class TestXlsxParser:
    def test_round_trip(self, xlsx_bytes: bytes, sample_df: pd.DataFrame) -> None:
        df = parse_xlsx(xlsx_bytes)
        assert len(df) == len(sample_df)
        assert list(df.columns) == list(sample_df.columns)

    def test_empty_bytes_raises(self) -> None:
        with pytest.raises(Exception):
            parse_xlsx(b"")

    def test_malformed_not_xlsx_raises(self) -> None:
        # CSV bytes handed to the xlsx parser must fail loudly.
        with pytest.raises(Exception):
            parse_xlsx(b"a,b,c\n1,2,3\n")

    def test_single_sheet_with_mixed_types(self) -> None:
        df_in = pd.DataFrame({
            "int": [1, 2, 3],
            "float": [1.1, 2.2, 3.3],
            "str": ["a", "b", "c"],
        })
        buf = io.BytesIO()
        df_in.to_excel(buf, index=False, engine="openpyxl")
        df_out = parse_xlsx(buf.getvalue())
        assert df_out.shape == (3, 3)
        assert df_out["int"].dtype.kind in ("i", "f")


# ── JSON ────────────────────────────────────────────────────────────────────

class TestJsonParser:
    def test_round_trip_records(self, json_bytes: bytes, sample_df: pd.DataFrame) -> None:
        df = parse_json(json_bytes)
        assert len(df) == len(sample_df)
        assert set(df.columns) == set(sample_df.columns)

    def test_empty_array_yields_zero_rows(self) -> None:
        df = parse_json(b"[]")
        assert len(df) == 0

    def test_malformed_json_raises(self) -> None:
        with pytest.raises(Exception):
            parse_json(b"{not valid json")

    def test_array_of_objects(self) -> None:
        df = parse_json(b'[{"a":1,"b":"x"},{"a":2,"b":"y"}]')
        assert df.shape == (2, 2)
        assert list(df.columns) == ["a", "b"]

    def test_large_input_5k_rows(self) -> None:
        df_in = pd.DataFrame({"i": range(5_000), "v": [f"v{i}" for i in range(5_000)]})
        payload = df_in.to_json(orient="records").encode("utf-8")
        df_out = parse_json(payload)
        assert len(df_out) == 5_000
