import io

import pandas as pd


def parse_json(content: bytes) -> pd.DataFrame:
    return pd.read_json(io.BytesIO(content))
