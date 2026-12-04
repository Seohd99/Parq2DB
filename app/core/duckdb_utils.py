"""DuckDB connection helpers shared by inspection, preview, and load paths."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from os import PathLike
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.compute as pc

from app.core.errors import PBError
from app.core.timestamps import is_nanosecond_timestamp

# Read physical columns even when a parent directory is named key=value.
PARQUET_SCAN = "read_parquet(?, hive_partitioning=false)"
PARQUET_SCAN_WITH_ROW_NUMBER = "read_parquet(?, hive_partitioning=false, file_row_number=true)"

_GLOB_CHARACTERS = frozenset("*?[]")


def connect_utc(*, database: str = ":memory:") -> Any:
    """Create a DuckDB connection whose timestamp behavior is independent of host TZ."""
    connection = duckdb.connect(database=database)
    try:
        connection.execute("SET TimeZone='UTC'")
    except Exception:
        connection.close()
        raise
    return connection


def literal_path(path: str | PathLike[str]) -> str:
    """Return a read_parquet argument that matches exactly this one file.

    DuckDB expands glob syntax in file paths, so a validated path such as
    ``root/[ab]/f.parquet`` would otherwise read ``root/a/f.parquet``. Wrapping
    each glob character in a one-character class makes it match only itself.
    """
    return "".join(f"[{char}]" if char in _GLOB_CHARACTERS else char for char in str(path))


def iter_parquet_columns(parquet: Any, columns: Sequence[str] | None, **kwargs: Any) -> Iterator[pa.RecordBatch]:
    """Yield ``ParquetFile.iter_batches`` batches holding exactly ``columns``, in that order.

    PyArrow treats a column name as a dotted prefix of leaf paths, so asking for a
    top-level ``a.b`` also returns struct ``a`` (trimmed to field ``b``) when one
    exists. Callers map batch columns to the plan by position, so drop those extras.
    The requested top-level columns themselves always come back whole. ``None`` reads
    every column; an empty sequence reads none, as ``iter_batches`` does.
    """
    if columns is None:
        yield from parquet.iter_batches(**kwargs)
        return
    wanted = list(columns)
    for batch in parquet.iter_batches(columns=wanted, **kwargs):
        yield batch if batch.schema.names == wanted else batch.select(wanted)


def quote_identifier(value: str) -> str:
    """Quote a DuckDB identifier."""
    return '"' + value.replace('"', '""') + '"'


def source_aliases(column_count: int) -> tuple[str, ...]:
    """Return positional internal names for a file's top-level columns.

    DuckDB resolves column names case-insensitively, so ``A`` and ``a`` in one
    file would both resolve to ``A``. Renaming every column by position with
    ``AS src(<aliases>)`` keeps each source column distinct.
    """
    return tuple(f"__pb_src_{index}" for index in range(column_count))


def alias_list(aliases: tuple[str, ...]) -> str:
    """Render a table-alias column list such as ``("__pb_src_0", "__pb_src_1")``."""
    return "(" + ", ".join(quote_identifier(alias) for alias in aliases) + ")" if aliases else ""


def _map_leaf_types(data_type: pa.DataType, convert: Callable[[pa.DataType], pa.DataType]) -> pa.DataType:
    def map_field(field: pa.Field) -> pa.Field:
        return field.with_type(_map_leaf_types(field.type, convert))

    if pa.types.is_struct(data_type):
        return pa.struct([map_field(field) for field in data_type])
    if pa.types.is_map(data_type):
        return pa.map_(
            map_field(data_type.key_field),
            map_field(data_type.item_field),
            keys_sorted=data_type.keys_sorted,
        )
    if pa.types.is_list(data_type):
        return pa.list_(map_field(data_type.value_field))
    if pa.types.is_large_list(data_type):
        return pa.large_list(map_field(data_type.value_field))
    if pa.types.is_fixed_size_list(data_type):
        return pa.list_(map_field(data_type.value_field), data_type.list_size)
    if pa.types.is_dictionary(data_type):
        return pa.dictionary(
            data_type.index_type,
            _map_leaf_types(data_type.value_type, convert),
            ordered=data_type.ordered,
        )
    return convert(data_type)


def _duckdb_leaf_type(data_type: pa.DataType) -> pa.DataType:
    if is_nanosecond_timestamp(data_type) or (pa.types.is_decimal(data_type) and data_type.precision > 38):
        return pa.string()
    return data_type


def _utc_leaf_type(data_type: pa.DataType) -> pa.DataType:
    if is_nanosecond_timestamp(data_type) and data_type.tz:
        return pa.timestamp("ns", tz="UTC")
    return data_type


def requires_arrow_batches(schema: pa.Schema) -> bool:
    """Check for leaves that must be converted before DuckDB reads their values."""
    return any(_map_leaf_types(field.type, _duckdb_leaf_type) != field.type for field in schema)


def duckdb_compatible_batch(batch: pa.RecordBatch) -> pa.RecordBatch:
    """Encode wide decimals and nanosecond timestamps as exact text, including inside containers."""
    fields = [field.with_type(_map_leaf_types(field.type, _duckdb_leaf_type)) for field in batch.schema]
    if all(field.type == original.type for field, original in zip(fields, batch.schema)):
        return batch
    arrays = []
    for array, field in zip(batch.columns, fields):
        if array.type != field.type:
            # Retagging the Arrow epoch values is exact and avoids a local timezone database lookup.
            utc_type = _map_leaf_types(array.type, _utc_leaf_type)
            if array.type != utc_type:
                array = pc.cast(array, utc_type)
            array = pc.cast(array, field.type)
        arrays.append(array)
    return pa.RecordBatch.from_arrays(arrays, schema=pa.schema(fields, metadata=batch.schema.metadata))


def validate_source_schema(schema: pa.Schema) -> None:
    """Reject field names that DuckDB cannot tell apart.

    Top-level columns are read by position, so only exact duplicates are a problem
    there. DuckDB matches struct fields case-insensitively and renames case-only
    duplicates (``x`` becomes ``x_1``), which would silently read or serialize the
    wrong field, so nested case-only duplicates are rejected.
    """
    seen: set[str] = set()
    for field in schema:
        if field.name in seen:
            raise PBError("E_SCHEMA_NAME_COLLISION", path=field.name)
        seen.add(field.name)

    def visit(data_type: pa.DataType, path: str) -> None:
        if pa.types.is_struct(data_type):
            folded: set[str] = set()
            for child in data_type:
                key = child.name.casefold()
                child_path = f"{path}.{child.name}"
                if key in folded:
                    raise PBError("E_SCHEMA_NAME_COLLISION", path=child_path)
                folded.add(key)
                visit(child.type, child_path)
        elif pa.types.is_list(data_type) or pa.types.is_large_list(data_type) or pa.types.is_fixed_size_list(data_type):
            visit(data_type.value_type, f"{path}[]")
        elif pa.types.is_map(data_type):
            visit(data_type.key_type, f"{path}.key")
            visit(data_type.item_type, f"{path}.value")

    for field in schema:
        visit(field.type, field.name)
