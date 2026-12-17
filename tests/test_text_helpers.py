"""Number formatting, value cleaning and name fixes (pure functions)."""
import math

import pytest

import query_agent as qa
from siat_normalizer import clean_unit, cyr_to_latin, fix_cyrillic, fix_latin, table_cells, to_number
from siat_search import same_stem, words


@pytest.mark.parametrize("v, digits, expected", [
    (1234567.89, 1, "1 234 567,9"),
    (98482, 1, "98 482,0"),
    (0.5, 2, "0,50"),
    (None, 1, "—"),
])
def test_fmt_num(v, digits, expected):
    assert qa.fmt_num(v, digits) == expected


def test_decimals_of():
    assert qa.decimals_of([98482, 77246.5, None]) == 1
    assert qa.decimals_of([1, 2, 3]) == 0
    assert qa.decimals_of([1.12345]) == 2


def test_fmt_pct():
    assert qa.fmt_pct(3.24) == "+3,2%"
    assert qa.fmt_pct(-1.0) == "-1,0%"
    assert qa.fmt_pct(0) == "0,0%"


@pytest.mark.parametrize("v, expected", [
    (5, (5.0, None)),
    (2.5, (2.5, None)),
    ("1 234,5", (1234.5, None)),
    ("-", (None, "special:-")),
    ("…", (None, "special:…")),
    (None, (None, "missing")),
    ("abc", (None, "text:abc")),
])
def test_to_number(v, expected):
    assert to_number(v) == expected


def test_to_number_nan():
    assert to_number(math.nan) == (None, "nan")


def test_clean_unit():
    assert clean_unit("Ming kishi") == "ming kishi"
    assert clean_unit("  mlrd.   so'm ") == "mlrd. so‘m"
    assert clean_unit("USD") == "USD"
    assert clean_unit(None) is None


def test_lookalike_letters():
    assert fix_latin("Сhakana savdo") == "Chakana savdo"      # Cyrillic С inside a Latin word
    assert fix_cyrillic("Aндижон") == "Андижон"                # Latin A inside a Cyrillic word
    assert fix_latin("Андижон") == "Андижон"
    assert cyr_to_latin("Нукус шаҳри") == "Nukus shahri"
    assert cyr_to_latin("Янгиер") == "Yangiyer"


def test_table_cells_drops_all_zero_column():
    table = [{"klass_id": c, "data": [{"2023": 1.0, "2024/2025": 0, "x": 5}]} for c in ("1703", "1706", "1708")]
    cells = table_cells(table)
    assert {p["period"] for _, p, _ in cells} == {"2023"}
    assert len(cells) == 3


def test_search_words_and_stems():
    assert words("aholi soni, 2024-yil") == ["aholi", "soni", "2024", "yil"]
    assert same_stem("don", "donli")
    assert same_stem("мясо", "мяса")
    assert not same_stem("aholi", "sanoat")
