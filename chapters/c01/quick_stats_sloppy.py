import os, sys
from typing import List, Optional
import pandas as pd

def mean_pm25(values: List[float], default: Optional[float]=None) -> float:
    if values == []:
        return default
    total = 0
    for v in values: total += v
    return total / len(values)

def load(path, cities=[]):
    try:
        df = pd.read_csv(path)
    except:
        print(f"could not read file")
        return None
    return df[df["city"].isin(cities)]

print(mean_pm25(["12.5", 30.1]))
