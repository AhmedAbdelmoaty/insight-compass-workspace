"""Conservative semantic roles for automatic analysis."""

import re

import pandas as pd


def field_role(name: str, series: pd.Series) -> str:
    words = set(re.findall(r"[^\W_]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", name).lower()))
    if words & {"id", "identifier", "uuid", "sku", "zip", "postal", "code", "معرف", "كود", "رمز"} or name.lower().endswith("_key"):
        return "identifier"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
        return "measure"
    return "dimension"
