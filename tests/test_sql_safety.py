"""check_sql (text checks) and run_sql (EXPLAIN check) must let only read-only queries over v_obs through."""
from contextlib import contextmanager

import pytest

import query_agent as qa


@pytest.mark.parametrize("sql", [
    "SELECT * FROM v_obs",
    "select year, value from siat.v_obs where indicator_id = 246",
    "SELECT * FROM v_obs;",
    "WITH t AS (SELECT * FROM v_obs WHERE year > 2020) SELECT * FROM t",
    "WITH a AS (SELECT * FROM v_obs), b AS (SELECT * FROM a) SELECT * FROM b",
    "SELECT o.value FROM v_obs o JOIN v_obs p ON p.region_code = o.region_code",
])
def test_allowed(sql):
    assert qa.check_sql(sql) == sql.strip().rstrip(";").strip()


@pytest.mark.parametrize("sql", [
    "DELETE FROM v_obs",
    "UPDATE v_obs SET value = 0",
    "INSERT INTO v_obs VALUES (1)",
    "DROP TABLE siat.observations",
    "TRUNCATE siat.observations",
    "SELECT * FROM v_obs; DROP TABLE siat.observations",
    "SELECT * FROM v_obs -- comment",
    "SELECT * FROM v_obs /* comment */",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT pg_sleep(10)",
    "SELECT * FROM dblink('host=x', 'select 1') AS t(a int)",
    "SELECT lo_import('/etc/passwd')",
    "COPY siat.observations TO '/tmp/x'",
    "SET statement_timeout = 0",
    "WITH d AS (DELETE FROM siat.observations RETURNING *) SELECT * FROM d",
    "EXPLAIN SELECT * FROM v_obs",
    "SELECT * FROM siat.observations",
    "SELECT * FROM pg_catalog.pg_user",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM v_obs JOIN siat.users u ON true",
    "SELECT * FROM v_obs_secret",
])
def test_blocked(sql):
    with pytest.raises(ValueError):
        qa.check_sql(sql)


def test_relations_walks_explain_plan():
    plan = [{"Plan": {"Relation Name": "observations", "Schema": "siat",
                      "Plans": [{"Relation Name": "indicators", "Schema": "siat"},
                                {"Plans": [{"Relation Name": "regions", "Schema": "siat"}]}]}}]
    assert qa._relations(plan) == {"siat.observations", "siat.indicators", "siat.regions"}


class FakeCursor:
    """Answers EXPLAIN with a plan that uses the given tables, and SELECT with one row."""

    def __init__(self, tables, log):
        self.tables, self.log = tables, log
        self.description = None
        self._row = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=None):
        self.log.append(sql)
        if sql.startswith("EXPLAIN"):
            plans = [{"Relation Name": t.split(".")[1], "Schema": t.split(".")[0]} for t in self.tables]
            self._row = ([{"Plan": {"Plans": plans}}],)
        elif sql.startswith("SELECT * FROM ("):
            self.description = [type("C", (), {"name": "year"}), type("C", (), {"name": "value"})]
            self._rows = [(2024, 1.5)]

    def fetchone(self):
        return self._row

    def fetchall(self):
        return self._rows


class FakeConn:
    def __init__(self, tables):
        self.tables, self.log = tables, []

    @contextmanager
    def transaction(self):
        yield

    def cursor(self):
        return FakeCursor(self.tables, self.log)


def _plan(sql="SELECT year, value FROM v_obs"):
    return qa.Plan(sql=sql, params={}, mode="llm")


def test_run_sql_read_only_and_limited():
    conn = FakeConn(["siat.observations", "siat.indicators"])
    rows = qa.run_sql(conn, _plan())
    assert rows == [{"year": 2024, "value": 1.5}]
    assert "SET TRANSACTION READ ONLY" in conn.log
    assert any("statement_timeout" in s for s in conn.log)
    assert any(s.endswith(f"LIMIT {qa.MAX_ROWS}") for s in conn.log)


def test_run_sql_blocks_table_outside_view():
    conn = FakeConn(["siat.observations", "public.secrets"])
    with pytest.raises(ValueError, match="outside v_obs"):
        qa.run_sql(conn, _plan())
    assert not any(s.startswith("SELECT * FROM (") for s in conn.log)  # the query itself never ran


def test_run_sql_checks_text_before_db():
    conn = FakeConn([])
    with pytest.raises(ValueError):
        qa.run_sql(conn, _plan("DELETE FROM v_obs"))
    assert conn.log == []
