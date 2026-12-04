"""Represent Arrow nanosecond instants without narrowing them to datetime."""

from datetime import datetime, timedelta

import pyarrow as pa


def is_nanosecond_timestamp(data_type: pa.DataType | None) -> bool:
    return data_type is not None and pa.types.is_timestamp(data_type) and data_type.unit == "ns"


def nanosecond_timestamp_text(epoch_ns: int, *, utc: bool) -> str:
    seconds, fraction = divmod(epoch_ns, 1_000_000_000)
    wall_time = datetime(1970, 1, 1) + timedelta(seconds=seconds)
    return f"{wall_time.isoformat(sep=' ')}.{fraction:09d}{'Z' if utc else ''}"
