import io

import pandas as pd


def parse_xlsx(content: bytes) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(content), engine="openpyxl")
