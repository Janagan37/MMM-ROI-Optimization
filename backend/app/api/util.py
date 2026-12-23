import math

import numpy as np
import pandas as pd


def clean(obj):
    """Make pandas/numpy results JSON safe (NaN -> null)."""
    if isinstance(obj, pd.DataFrame):
        return clean(obj.reset_index().to_dict("records"))
    if isinstance(obj, pd.Series):
        if isinstance(obj.index, pd.MultiIndex):
            return clean(obj.to_frame().reset_index().to_dict("records"))
        return clean(obj.to_dict())
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v) for v in obj]
    if isinstance(obj, (pd.Timestamp,)):
        return obj.date().isoformat()
    if obj is pd.NA:
        return None
    if isinstance(obj, np.generic):
        obj = obj.item()
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj
