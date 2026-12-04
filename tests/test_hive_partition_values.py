import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from app.core.flatten import plan_tables, query_table_preview
from app.core.inspect import preview_parquet
from app.core.jobs import _stream_batches


@pytest.fixture
def hive_partitioned_path(tmp_path):
    path = tmp_path / "id=7" / "values.parquet"
    path.parent.mkdir()
    pq.write_table(pa.table({"id": [11, 22], "items": [[1, 2], [3]]}), path)
    return path


def test_raw_preview_keeps_physical_values_under_hive_directory(hive_partitioned_path):
    result = preview_parquet(hive_partitioned_path)
    assert result["rows"] == [{"id": 11, "items": [1, 2]}, {"id": 22, "items": [3]}]


def test_plain_plan_preview_keeps_physical_values_under_hive_directory(hive_partitioned_path):
    schema = pq.read_schema(hive_partitioned_path)
    (table,) = plan_tables(schema, table_name="PB_TEST_HIVE", mode="none")
    result = query_table_preview(hive_partitioned_path, table)
    assert result["rows"] == [{"ID": 11, "ITEMS": [1, 2]}, {"ID": 22, "ITEMS": [3]}]


@pytest.mark.parametrize(
    ("mode", "options", "table_index", "item_column"),
    [
        pytest.param("child", {"parent_key": "id"}, 1, "VALUE", id="child"),
        pytest.param("explode", {"explode_column": "items"}, 0, "ITEMS", id="explode"),
    ],
)
def test_transformed_preview_and_load_keep_physical_values_under_hive_directory(
    hive_partitioned_path, mode, options, table_index, item_column,
):
    schema = pq.read_schema(hive_partitioned_path)
    table = plan_tables(schema, table_name="PB_TEST_HIVE", mode=mode, **options)[table_index]
    preview = query_table_preview(hive_partitioned_path, table)
    batch_rows = [
        batch.to_pylist()
        for batch in _stream_batches(hive_partitioned_path, table, "oracle", batch_size=1)
    ]

    assert preview["actual_rows"] == preview["expected_rows"] == 3
    assert [len(rows) for rows in batch_rows] == [1, 1, 1]
    preview_values = sorted((row["ID"], row[item_column]) for row in preview["rows"])
    load_values = sorted((row["ID"], row[item_column]) for rows in batch_rows for row in rows)
    expected = [(11, 1), (11, 2), (22, 3)]
    assert (preview_values, load_values) == (expected, expected)
