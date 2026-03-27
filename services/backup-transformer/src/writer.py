from typing import Dict, List

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def rows_to_table(rows: List[List[object]], columns: List[str]) -> pa.Table:
    dataframe = pd.DataFrame(rows, columns=columns)
    return pa.Table.from_pandas(dataframe, preserve_index=False)


def write_parquet_to_local_file(table: pa.Table, file_path: str) -> None:
    pq.write_table(table, file_path, compression="snappy")


def summarize_counts(row_count_by_table: Dict[str, int]) -> Dict[str, int]:
    return {table: int(count) for table, count in row_count_by_table.items()}
