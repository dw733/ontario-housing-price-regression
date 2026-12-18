"""Area-level asking-price benchmark. No address data is exported."""

from pathlib import Path
import hashlib, json, sys
from urllib.request import urlopen
from io import BytesIO
import pandas as pd
import numpy as np
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance

ROOT = Path(__file__).resolve().parent
URL = "https://api.kaggle.com/v1/datasets/download/mnabaee/ontarioproperties"


def run(path=None):
    raw = Path(path).read_bytes() if path else urlopen(URL, timeout=90).read()
    df = (
        pd.read_csv(
            BytesIO(raw),
            compression="zip",
            encoding="latin1",
            usecols=["lat", "lng", "AreaName", "Price ($)"],
        )
        .dropna()
        .drop_duplicates()
    )
    df = df[
        df.lat.between(41, 57)
        & df.lng.between(-95, -74)
        & df["Price ($)"].between(50000, 5000000)
    ].reset_index(drop=True)
    x = df[["lat", "lng"]]
    y = df["Price ($)"].to_numpy()
    groups = x.round(1).astype(str).agg("/".join, axis=1)
    pred = np.zeros(len(y))
    base = np.zeros(len(y))
    importance = []
    for train, test in GroupKFold(5).split(x, y, groups):
        assert set(groups.iloc[train]).isdisjoint(groups.iloc[test])
        model = RandomForestRegressor(
            n_estimators=60,
            min_samples_leaf=12,
            criterion="squared_error",
            random_state=42,
            n_jobs=2,
        )
        model.fit(x.iloc[train], np.log(y[train]))
        pred[test] = np.exp(model.predict(x.iloc[test]))
        base[test] = np.median(y[train])
        result = permutation_importance(
            model,
            x.iloc[test],
            np.log(y[test]),
            scoring="neg_mean_absolute_error",
            random_state=42,
            n_repeats=4,
        )
        importance.append(result.importances_mean)
    df["error"] = abs(y - pred)
    df["price"] = y
    areas = (
        df.groupby("AreaName")
        .agg(
            n=("lat", "size"),
            lat=("lat", "median"),
            lng=("lng", "median"),
            mae=("error", "mean"),
            median=("price", "median"),
        )
        .query("n>=30")
        .sort_values("n", ascending=False)
    )
    result = dict(
        source=URL,
        sha256=hashlib.sha256(raw).hexdigest(),
        n=len(df),
        cells=groups.nunique(),
        baseline=round(abs(y - base).mean()),
        mae=round(abs(y - pred).mean()),
        importance=np.mean(importance, axis=0).tolist(),
        areas=areas.round(3).reset_index().to_dict("records"),
    )
    (ROOT / "listings.json").write_text(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    run(*sys.argv[1:])
