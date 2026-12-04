import threading
import uuid
from datetime import datetime, timezone

import pyarrow as pa
import pyarrow.parquet as pq

from app.core.config import load_config
from app.core.db import close_quietly, connect, count_table, driver_code, table_exists
from app.core.errors import PBError
from app.core.flatten import plan_tables
from app.core.jobs import execute_load


def _round_trip(profile, dialect, tmp_path):
    table_name = f"PB_TEST_{uuid.uuid4().hex[:10].upper()}"
    parquet_path = tmp_path / "round_trip.parquet"
    pq.write_table(
        pa.table({
            "id": [1, 2],
            "label": ["한글", "왕복"],
            "event_ts": pa.array(
                [
                    datetime(2024, 1, 1, 12, tzinfo=timezone.utc),
                    datetime(2024, 1, 2, 18, 30, tzinfo=timezone.utc),
                ],
                type=pa.timestamp("us", tz="UTC"),
            ),
            "nano_ts": pa.array([123_456_789, None], type=pa.timestamp("ns")),
            "nano_zoned_ts": pa.array([123_456_789, -1], type=pa.timestamp("ns", tz="UTC")),
        }),
        parquet_path,
    )
    with pq.ParquetFile(parquet_path) as parquet:
        models = plan_tables(
            parquet.schema_arrow,
            table_name=table_name,
            dialect=dialect,
            string_strategy="max",
        )
        source_rows = parquet.metadata.num_rows

    try:
        result = execute_load(
            path=parquet_path,
            tables=models,
            profile=profile,
            source_rows=source_rows,
            batch_size=10_000,
            existing_policy="fail",
            cancel_event=threading.Event(),
            progress=lambda *_: None,
        )
        report = result["tables"][0]
        assert report["expected_rows"] == report["actual_rows"] == 2
        assert report["matched"] is True

        connection = connect(profile)
        try:
            # The driver-reported count must agree with what the table actually holds.
            assert count_table(connection, profile, table_name) == 2
            cursor = connection.cursor()
            try:
                if dialect in {"oracle", "postgres"}:
                    name = '"label"' if dialect == "postgres" else '"LABEL"'
                else:
                    name = "`LABEL`"
                cursor.execute(f"SELECT {name} FROM {table_name} ORDER BY ID")
                assert [row[0] for row in cursor.fetchall()] == ["한글", "왕복"]
                if dialect == "oracle":
                    cursor.execute(
                        "SELECT TO_CHAR(EVENT_TS, 'YYYY-MM-DD\"T\"HH24:MI:SS.FF6 TZH:TZM') "
                        f"FROM {table_name} ORDER BY ID"
                    )
                    actual_timestamps = [
                        datetime.strptime(row[0], "%Y-%m-%dT%H:%M:%S.%f %z").astimezone(timezone.utc)
                        for row in cursor.fetchall()
                    ]
                elif dialect == "postgres":
                    cursor.execute(f"SELECT EVENT_TS FROM {table_name} ORDER BY ID")
                    actual_timestamps = [row[0].astimezone(timezone.utc) for row in cursor.fetchall()]
                else:
                    cursor.execute(f"SELECT EVENT_TS FROM {table_name} ORDER BY ID")
                    actual_timestamps = [row[0].replace(tzinfo=timezone.utc) for row in cursor.fetchall()]
                assert actual_timestamps == [
                    datetime(2024, 1, 1, 12, tzinfo=timezone.utc),
                    datetime(2024, 1, 2, 18, 30, tzinfo=timezone.utc),
                ]
                if dialect == "oracle":
                    # Reading the value into a driver datetime would also lose nanos.
                    cursor.execute(
                        "SELECT TO_CHAR(NANO_TS, 'YYYY-MM-DD HH24:MI:SS.FF9'), "
                        "TO_CHAR(NANO_ZONED_TS, 'YYYY-MM-DD HH24:MI:SS.FF9 TZH:TZM') "
                        f"FROM {table_name} ORDER BY ID"
                    )
                    assert cursor.fetchall() == [
                        ("1970-01-01 00:00:00.123456789", "1970-01-01 00:00:00.123456789 +00:00"),
                        (None, "1969-12-31 23:59:59.999999999 +00:00"),
                    ]
                else:
                    cursor.execute(f"SELECT NANO_TS, NANO_ZONED_TS FROM {table_name} ORDER BY ID")
                    actual_nanos = [
                        (naive, zoned.astimezone(timezone.utc).replace(tzinfo=None) if zoned.tzinfo else zoned)
                        for naive, zoned in cursor.fetchall()
                    ]
                    assert actual_nanos == [
                        (datetime(1970, 1, 1, 0, 0, 0, 123456), datetime(1970, 1, 1, 0, 0, 0, 123456)),
                        (None, datetime(1969, 12, 31, 23, 59, 59, 999999)),
                    ]
            finally:
                cursor.close()
        finally:
            close_quietly(connection)
    finally:
        # Test code only addresses this generated PB_TEST_ table.
        connection = None
        try:
            connection = connect(profile)
            if table_exists(connection, profile, table_name):
                cursor = connection.cursor()
                try:
                    drop_suffix = " PURGE" if dialect == "oracle" else ""
                    cursor.execute(f"DROP TABLE {table_name}{drop_suffix}")
                    connection.commit()
                finally:
                    cursor.close()
        except PBError:
            raise
        except Exception as exc:
            raise PBError("E_DB_OPERATION_FAILED", driver_code=driver_code(dialect, exc)) from None
        finally:
            if connection is not None:
                close_quietly(connection)


def test_create_insert_count_korean_round_trip_and_drop(db_profile, tmp_path):
    _round_trip(db_profile, db_profile.kind, tmp_path)


INSERT_TARGET_DDL = {
    "oracle": (
        'CREATE TABLE {name} (ID NUMBER(19) NOT NULL, "Label" VARCHAR2(20 CHAR), NOTE CLOB, '
        "NANO_ZONED_TS TIMESTAMP(9) WITH TIME ZONE, "
        "SEQ NUMBER GENERATED BY DEFAULT AS IDENTITY, "
        "CREATED_AT TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
        "DOUBLED NUMBER GENERATED ALWAYS AS (ID * 2) VIRTUAL)"
    ),
    "mysql": (
        "CREATE TABLE {name} (ID BIGINT NOT NULL, Label VARCHAR(20), NOTE LONGTEXT, "
        "NANO_ZONED_TS DATETIME(6), "
        "SEQ BIGINT AUTO_INCREMENT PRIMARY KEY, "
        "CREATED_AT DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, "
        "DOUBLED BIGINT GENERATED ALWAYS AS (ID * 2) VIRTUAL)"
    ),
    "postgres": (
        'CREATE TABLE {name} (id BIGINT NOT NULL, "Label" VARCHAR(20), note TEXT, '
        "nano_zoned_ts TIMESTAMPTZ(6), "
        "seq BIGINT GENERATED BY DEFAULT AS IDENTITY, "
        "created_at TIMESTAMPTZ DEFAULT now() NOT NULL, "
        "doubled BIGINT GENERATED ALWAYS AS (id * 2) STORED)"
    ),
}


def _insert_into_existing(profile, dialect, tmp_path):
    from app.core.insert_target import inspect_insert_target

    table_name = f"PB_TEST_{uuid.uuid4().hex[:10].upper()}"
    parquet_path = tmp_path / "insert_target.parquet"
    long_note = "가" * 5000  # Longer than a VARCHAR bind, so Oracle must bind a CLOB.
    pq.write_table(pa.table({
        "id": [1, 2],
        "label": ["한글", "왕복"],
        "note": [long_note, None],
        "extra": ["x", "y"],
        "nano_zoned_ts": pa.array([None, -1], type=pa.timestamp("ns", tz="UTC")),
    }), parquet_path)
    connection = connect(profile)
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(INSERT_TARGET_DDL[dialect].format(name=table_name))
            connection.commit()
        finally:
            cursor.close()
    finally:
        close_quietly(connection)
    try:
        # Lowercase input still finds the stored name in every dialect.
        model, report, source_rows = inspect_insert_target(parquet_path, profile, table_name.lower())
        matched = {column["name"].upper(): column["source"] for column in report["columns"]}
        assert matched == {
            "ID": "id", "LABEL": "label", "NOTE": "note", "NANO_ZONED_TS": "nano_zoned_ts",
            "SEQ": None, "CREATED_AT": None, "DOUBLED": None,
        }
        flags = {column["name"].upper(): column for column in report["columns"]}
        assert flags["SEQ"]["has_default"] and flags["CREATED_AT"]["has_default"]
        assert flags["DOUBLED"]["generated"]
        assert [name for name, column in flags.items() if column["required"]] == ["ID"]
        # ID is filled from the file, so no required column is left without a value.
        assert [item["code"] for item in report["warnings"]] == ["W_INSERT_FILE_COLUMNS_SKIPPED"]
        assert report["file_only"] == [{"source": "extra", "kind": "scalar"}]

        result = execute_load(
            path=parquet_path,
            tables=[model],
            profile=profile,
            source_rows=source_rows,
            batch_size=10_000,
            existing_policy="insert_only",
            cancel_event=threading.Event(),
            progress=lambda *_: None,
        )
        assert result["tables"][0]["actual_rows"] == 2
        assert result["tables"][0]["matched"] is True

        connection = connect(profile)
        try:
            cursor = connection.cursor()
            try:
                label = '"Label"' if dialect in {"oracle", "postgres"} else "Label"
                cursor.execute(f"SELECT {label}, NOTE, DOUBLED FROM {model.name} ORDER BY ID")
                rows = cursor.fetchall()
                notes = [value.read() if hasattr(value, "read") else value for _label, value, _doubled in rows]
                assert [row[0] for row in rows] == ["한글", "왕복"]
                assert notes == [long_note, None]
                assert [int(row[2]) for row in rows] == [2, 4]
                if dialect == "oracle":
                    cursor.execute(
                        "SELECT TO_CHAR(NANO_ZONED_TS, 'YYYY-MM-DD HH24:MI:SS.FF9 TZH:TZM') "
                        f"FROM {model.name} ORDER BY ID"
                    )
                    assert cursor.fetchall() == [(None,), ("1969-12-31 23:59:59.999999999 +00:00",)]
                else:
                    cursor.execute(f"SELECT NANO_ZONED_TS FROM {model.name} ORDER BY ID")
                    [(missing,), (zoned,)] = cursor.fetchall()
                    assert missing is None
                    if dialect == "postgres":
                        zoned = zoned.astimezone(timezone.utc).replace(tzinfo=None)
                    assert zoned == datetime(1969, 12, 31, 23, 59, 59, 999999)
            finally:
                cursor.close()
        finally:
            close_quietly(connection)
    finally:
        connection = None
        try:
            connection = connect(profile)
            cursor = connection.cursor()
            try:
                drop_suffix = " PURGE" if dialect == "oracle" else ""
                cursor.execute(f"DROP TABLE {table_name}{drop_suffix}")
                connection.commit()
            finally:
                cursor.close()
        except Exception as exc:
            raise PBError("E_DB_OPERATION_FAILED", driver_code=driver_code(dialect, exc)) from None
        finally:
            if connection is not None:
                close_quietly(connection)


def test_insert_into_existing_table_matches_names_and_skips_computed_columns(db_profile, tmp_path):
    _insert_into_existing(db_profile, db_profile.kind, tmp_path)
