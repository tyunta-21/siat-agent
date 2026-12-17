"""Rule-based reading of a question: time words, years, regions, indicators (no database)."""
import pytest

import query_agent as qa
from siat_dictionary import norm
from siat_time import parse_time


@pytest.mark.parametrize("q, freq, month, every", [
    ("2025-yil yanvar-sentabr oylarida sanoat", None, 9, False),
    ("III chorak", None, 9, False),
    ("3-chorak", None, 9, False),
    ("Q3 2025", None, 9, False),
    ("birinchi chorak", None, 3, False),
    ("birinchi yarim yil", None, 6, False),
    ("9 oyda", None, 9, False),
    ("sentabr oyida", None, 9, False),
    ("за 9 месяцев", None, 9, False),
    ("1 квартал", None, 3, False),
    ("первый квартал", None, 3, False),
    ("за полугодие", None, 6, False),
    ("choraklar bo'yicha", "Q", None, True),
    ("choraklik ma'lumot", "Q", None, False),
    ("по кварталам", "Q", None, True),
    ("oylar bo‘yicha", "M", None, True),
    ("по месяцам", "M", None, True),
    ("2016/2017 o‘quv yili", "S", None, False),
    ("учебный год", "S", None, False),
    ("oylik ish haqi", None, None, False),   # average monthly wage is an annual indicator
    ("2020-2025 yillarda aholi soni", None, None, False),
])
def test_parse_time(q, freq, month, every):
    t = parse_time(q)
    assert (t.freq, t.month, t.every) == (freq, month, every)
    assert t.any == bool(freq or month or every)


@pytest.mark.parametrize("q, expected", [
    ("2020–2025-yillarda", (2020, 2025)),
    ("2019-2024 yillarda", (2019, 2024)),
    ("2023 yilda", (2023, 2023)),
    ("2016/2017 o'quv yili", (2016, 2016)),
    ("1975 yil", (None, None)),            # outside the supported range
    ("12345 so'm", (None, None)),
    ("aholi soni", (None, None)),
])
def test_find_years(q, expected):
    assert qa.find_years(q) == expected


@pytest.mark.parametrize("q, expected", [
    ("Toshkent viloyatida aholi soni", ["1727"]),
    ("Toshkent shahrida yahm", ["1726"]),
    ("Toshkent shahri va Toshkent viloyati", ["1726", "1727"]),
    ("Samarqand viloyatida", ["1718"]),
    ("Андижан", ["1703"]),
    ("Qoraqalpog'iston", ["1735"]),
    ("barcha viloyatlar kesimida", ["*"]),
    ("по областям", ["*"]),
    ("aholi soni", ["1700"]),                # no region -> whole republic
])
def test_find_regions(q, expected):
    assert qa.find_regions(norm(q)) == expected


@pytest.mark.parametrize("q", ["Toshkentda aholi soni", "tumanlar bo'yicha aholi soni"])
def test_find_regions_asks_to_clarify(q):
    with pytest.raises(qa.NeedClarification):
        qa.find_regions(norm(q))


def test_explicit_regions():
    assert qa.explicit_regions(norm("Samarqand viloyatida")) is True
    assert qa.explicit_regions(norm("Toshkentda")) is True
    assert qa.explicit_regions(norm("aholi soni")) is False


@pytest.mark.parametrize("q, expected", [
    ("aholi soni", [246]),
    ("jon boshiga yahm", [660]),                  # the specific indicator wins over plain "yahm"
    ("o'rtacha oylik ish haqi", [500]),
    ("численность населения", [246]),
    ("ob-havo", []),
])
def test_find_indicators(q, expected):
    assert qa.find_indicators(norm(q)) == expected


def test_template_sql_params():
    sql, params = qa.template_sql([246], ["1727"], 2020, 2025)
    assert qa.check_sql(sql) == sql
    assert params == {"inds": [246], "freq": "A", "regions": ["1727"], "y1": 2020, "y2": 2025}
    assert "%(regions)s" in sql and "%(y1)s" in sql


def test_template_sql_all_regions_and_sub():
    sql, params = qa.template_sql([552], ["*"], 2025, None, freq="Q", sub=3)
    assert "region_level <> 'district'" in sql
    assert "regions" not in params
    assert params["sub"] == 3 and params["y2"] == 2025 and params["freq"] == "Q"
    qa.check_sql(sql)


def test_template_sql_no_years():
    sql, params = qa.template_sql([246], ["1700"], None, None)
    assert "year BETWEEN" not in sql and "y1" not in params
