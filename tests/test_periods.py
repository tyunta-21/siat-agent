"""SIAT period keys (siat_normalizer.parse_period) and period labels in answers (siat_time)."""
import pytest

from siat_normalizer import parse_period
from siat_time import period_label, school_years, sub_label


def P(period, freq, year, quarter=None, month=None):
    return {"period": period, "freq": freq, "year": year, "quarter": quarter, "month": month}


@pytest.mark.parametrize("key, expected", [
    ("2020", P("2020", "A", 2020)),
    (" 2024 ", P("2024", "A", 2024)),
    ("2020-Q3", P("2020-Q3", "Q", 2020, quarter=3)),
    ("2025Q3", P("2025-Q1", "Q", 2025, quarter=1)),    # quarter named by its last month
    ("2025Q6", P("2025-Q2", "Q", 2025, quarter=2)),
    ("2025Q9", P("2025-Q3", "Q", 2025, quarter=3)),
    ("2025Q12", P("2025-Q4", "Q", 2025, quarter=4)),
    ("2020-M09", P("2020-09", "M", 2020, month=9)),
    ("2020-M12", P("2020-12", "M", 2020, month=12)),
    ("2016/2017", P("2016/2017", "S", 2016)),
    ("2016 / 2017", P("2016/2017", "S", 2016)),
    ("2026-D1", P("2026-D1", "D", 2026, quarter=1)),
    ("2026-D2", P("2026-D2", "D", 2026, quarter=2)),
])
def test_parse_period(key, expected):
    assert parse_period(key) == expected


@pytest.mark.parametrize("key", ["", "abc", "2016/2018", "2025Q5", "2025-Q5", "20201", "2020-M9", "klass_id"])
def test_parse_period_rejects(key):
    assert parse_period(key) is None


def test_school_years():
    assert school_years("2016/2017 o‘quv yili") == [2016]
    assert school_years("2016/2017 va 2018 / 2019") == [2016, 2018]
    assert school_years("2016/2018") == []
    assert school_years("2020-2025") == []


@pytest.mark.parametrize("freq, sub, cumulative, expected", [
    ("Q", 3, True, "yanvar–sentabr"),
    ("Q", 1, True, "yanvar–mart"),
    ("Q", 3, False, "III chorak"),
    ("Q", 4, False, "IV chorak"),
    ("M", 9, False, "sentabr"),
    ("M", 9, True, "yanvar–sentabr"),
    ("M", 1, True, "yanvar"),
    ("A", None, False, ""),
])
def test_sub_label(freq, sub, cumulative, expected):
    assert sub_label(freq, sub, cumulative) == expected


@pytest.mark.parametrize("args, kwargs, expected", [
    (("A", 2025), {}, "2025-yil"),
    (("A", 2025), {"short": True}, "2025"),
    (("S", 2016), {}, "2016/2017 o‘quv yili"),
    (("S", 2016), {"short": True}, "2016/2017"),
    (("D", 2026, 1), {}, "2026-yil 1-davr"),
    (("D", 2026, 1), {"short": True}, "2026 1-davr"),
    (("Q", 2025, 3), {"cumulative": True}, "2025-yil yanvar–sentabr"),
    (("Q", 2025, 2), {"short": True}, "2025 II chorak"),
    (("M", 2024, 12), {}, "2024-yil dekabr"),
])
def test_period_label(args, kwargs, expected):
    assert period_label(*args, **kwargs) == expected
