from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from threading import Event

import oracledb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from app.core import jobs
from app.core.config import DbProfile
from app.core.flatten import plan_tables, query_table_preview, sample_parent_key_duplicates
from app.core.insert_target import plan_insert_table
from app.core.inspect import inspect_parquet, preview_parquet
from app.core.typemap import measure_string_lengths


EPOCH_NS = [123_456_789, -123_456_789, -1, None]
EXACT_TEXT = [
    "1970-01-01 00:00:00.123456789",
    "1969-12-31 23:59:59.876543211",
    "1969-12-31 23:59:59.999999999",
    None,
]
MICROSECONDS = [
    datetime(1970, 1, 1, 0, 0, 0, 123456),
    datetime(1969, 12, 31, 23, 59, 59, 876543),
    datetime(1969, 12, 31, 23, 59, 59, 999999),
    None,
]


class CopyNotSupported(Exception):
    sqlstate = "0A000"


class CaptureConnection:
    rowcount = -1

    def __init__(self, *, fallback=False):
        self.fallback = fallback
        self.inserts = {}
        self.copy_rows = {}
        self.input_sizes = []

    def cursor(self):
        return self

    def setinputsizes(self, *types):
        self.input_sizes.append(types)

    def executemany(self, sql, rows, **_kwargs):
        self.inserts.setdefault(sql, []).extend(rows)

    @contextmanager
    def copy(self, sql):
        if self.fallback:
            raise CopyNotSupported
        self.copy_rows.setdefault(sql, [])
        self.current_copy = sql
        yield self

    def write_row(self, row):
        self.copy_rows[self.current_copy].append(row)

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


def _load(monkeypatch, path, tables, dialect="oracle", *, fallback=False, existing=False):
    connection = CaptureConnection(fallback=fallback)
    monkeypatch.setattr(jobs, "connect", lambda _profile: connection)
    monkeypatch.setattr(jobs, "_prepare_tables", lambda *_args: False)
    result = jobs.execute_load(
        path=path,
        tables=tables,
        profile=DbProfile(kind=dialect, host="db.invalid", port=1, target="test", user="test", password="test"),
        source_rows=len(EPOCH_NS),
        batch_size=2,
        existing_policy="insert_only" if existing else "fail",
        cancel_event=Event(),
        progress=lambda *_args: None,
    )
    assert all(report["matched"] for report in result["tables"])
    return connection


def _timestamps():
    return {
        "naive_ts": pa.array(EPOCH_NS, type=pa.timestamp("ns")),
        "zoned_ts": pa.array(EPOCH_NS, type=pa.timestamp("ns", tz="Asia/Seoul")),
    }


@pytest.mark.parametrize("existing", [False, True], ids=["create", "existing"])
@pytest.mark.parametrize(
    ("dialect", "fallback"),
    [("oracle", False), ("mysql", False), ("postgres", False), ("postgres", True)],
    ids=["oracle", "mysql", "postgres-copy", "postgres-insert"],
)
def test_nanosecond_load_driver_values(monkeypatch, tmp_path, dialect, fallback, existing):
    source = pa.table(_timestamps())
    path = tmp_path / "timestamps.parquet"
    pq.write_table(source, path, row_group_size=2)
    table_name = "PB_TEST_TIMESTAMP"
    (table,) = plan_tables(source.schema, table_name=table_name, dialect=dialect)
    if existing:
        chosen = [
            {"source": column.original_name, "name": name, "data_type": column.sql_type(dialect)}
            for column, name in zip(table.columns, ("Naive_TS", "Zoned_TS"))
        ]
        table = plan_insert_table(source.schema, table_name=table_name, dialect=dialect, chosen=chosen)

    connection = _load(monkeypatch, path, [table], dialect, fallback=fallback, existing=existing)
    statements = connection.copy_rows if dialect == "postgres" and not fallback else connection.inserts
    [(sql, rows)] = statements.items()
    if dialect == "oracle":
        assert rows == list(zip(EXACT_TEXT, EXACT_TEXT))
        assert "TO_TIMESTAMP(:1, 'YYYY-MM-DD HH24:MI:SS.FF9')" in sql
        assert "FROM_TZ(TO_TIMESTAMP(:2, 'YYYY-MM-DD HH24:MI:SS.FF9'), '+00:00')" in sql
        assert connection.input_sizes == [(oracledb.DB_TYPE_VARCHAR,) * 2] * 2
    else:
        zoned = MICROSECONDS
        if dialect == "postgres":
            zoned = [value.replace(tzinfo=timezone.utc) if value is not None else None for value in MICROSECONDS]
        assert rows == list(zip(MICROSECONDS, zoned))
    if existing:
        quote = "`" if dialect == "mysql" else '"'
        assert f"{quote}Naive_TS{quote}, {quote}Zoned_TS{quote}" in sql


@pytest.mark.parametrize("wide", [False, True], ids=["timestamps", "with-wide-decimal"])
@pytest.mark.parametrize("mode", ["child", "explode"])
def test_nanosecond_nested_projection_and_driver_values(monkeypatch, tmp_path, wide, mode):
    fields = _timestamps()
    payload = pa.StructArray.from_arrays(list(fields.values()), names=list(fields))
    source_columns = {
        "stamp_key": pa.array([1, 2, 3, 4], type=pa.timestamp("ns", tz="UTC")),
        "payload": payload,
        "items": pa.ListArray.from_arrays([0, 1, 2, 4, 4], payload),
    }
    if wide:
        source_columns["amount"] = pa.array([Decimal("1.05")] * 4, type=pa.decimal256(45, 2))
    source = pa.table(source_columns)
    path = tmp_path / "nested.parquet"
    pq.write_table(source, path, row_group_size=2)

    tables = plan_tables(
        source.schema, table_name="PB_TEST_NESTED_TIMESTAMP", mode=mode,
        parent_key="stamp_key" if mode == "child" else None,
        explode_column="items" if mode == "explode" else None,
    )
    connection = _load(monkeypatch, path, tables)
    for table, rows in zip(tables, connection.inserts.values()):
        def values(original_path):
            index = next(i for i, column in enumerate(table.columns) if column.original_path == original_path)
            return [row[index] for row in rows]

        if table.source_path == "items" or mode == "explode":
            expected = EXACT_TEXT + [None] if mode == "explode" else EXACT_TEXT
            assert values("items[].naive_ts") == values("items[].zoned_ts") == expected
        if not table.source_path and mode == "child":
            assert values("payload.naive_ts") == values("payload.zoned_ts") == EXACT_TEXT
        if mode == "child":
            last_key = 3 if table.source_path == "items" else 4
            assert values("stamp_key")[-1] == f"1970-01-01 00:00:00.00000000{last_key}"

    preview = query_table_preview(path, tables[-1], offset=2, limit=1)
    assert preview["expected_rows"] == preview["actual_rows"] == (5 if mode == "explode" else 4)
    preview_column = next(column.name for column in tables[-1].columns if column.original_path == "items[].zoned_ts")
    assert preview["rows"][0][preview_column] == EXACT_TEXT[2] + "Z"


def test_nanosecond_inspection_string_scans_and_parent_key_precision(tmp_path):
    source = pa.table({
        **_timestamps(),
        "label": ["simple", "longer text", "", None],
        "nested": pa.array([["abc"], ["x"], None, ["é"]]),
        "key_ts": pa.array([123_456_780, 123_456_789, -1, 0], type=pa.timestamp("ns")),
    })
    path = tmp_path / "inspect.parquet"
    pq.write_table(source, path, row_group_size=2)

    for scan in ("full", "sample"):
        lengths = measure_string_lengths(path, source.schema, length_scan=scan)
        assert lengths["label"].characters == len("longer text")
        assert lengths["nested[]"].bytes == len("abc")
    assert not sample_parent_key_duplicates(path, "key_ts")
    assert sample_parent_key_duplicates(path, "key_ts", dialect="mysql")
    assert sample_parent_key_duplicates(path, "key_ts", dialect="postgres")
    assert sample_parent_key_duplicates(path, "zoned_ts")  # NULL cannot be a parent key.

    metadata = {stat["column"]: stat for stat in inspect_parquet(path)["statistics"]}
    assert metadata["naive_ts"]["min"] == EXACT_TEXT[1]
    assert metadata["zoned_ts"]["max"] == EXACT_TEXT[0] + "Z"
    rows = preview_parquet(path, offset=2, limit=2)["rows"]
    assert [row["naive_ts"] for row in rows] == [EXACT_TEXT[2], None]
    assert [row["zoned_ts"] for row in rows] == [EXACT_TEXT[2] + "Z", None]
