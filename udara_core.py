from pathlib import Path
import json
import logging
import math

import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
RISK_THRESHOLD = 100
LOGGER = logging.getLogger(__name__)


def load_csv(name):
    path = DATA / name
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except (OSError, pd.errors.ParserError, UnicodeDecodeError, ValueError):
        LOGGER.exception("Gagal membaca artefak CSV: %s", path)
        return pd.DataFrame()


def load_json(name):
    path = DATA / name
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        LOGGER.exception("Gagal membaca artefak JSON: %s", path)
        return {}


def prepare_city():
    df = load_csv("city_daily_analyzed.csv")
    if df.empty:
        return df
    df = df.copy()
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    df["kategori"] = df["kategori"].fillna("Tidak tersedia")
    df["parameter_kritis"] = df["parameter_kritis"].fillna("Tidak tersedia")
    df["risk"] = pd.to_numeric(df["risk"], errors="coerce").fillna(0)
    df["max_ispu"] = pd.to_numeric(df["max_ispu"], errors="coerce")
    return df


def prepare_stations():
    df = load_csv("station_daily.csv")
    if df.empty:
        return df
    df = df.copy()
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    df["max_ispu"] = pd.to_numeric(df["max_ispu"], errors="coerce")
    df["kategori"] = df["kategori"].fillna("Tidak tersedia")
    return df


def apply_filters(df, date_range=None, station="Semua", categories=None, seasons=None):
    out = df.copy()
    if date_range:
        start, end = date_range
        out = out[(out["tanggal"] >= pd.Timestamp(start)) & (out["tanggal"] <= pd.Timestamp(end))]
    if station != "Semua":
        if "kode_stasiun" in out.columns:
            out = out[out["kode_stasiun"] == station]
        elif "stasiun_tertinggi" in out.columns:
            out = out[out["stasiun_tertinggi"] == station]
    if categories:
        out = out[out["kategori"].isin(categories)]
    if seasons and "musim" in out.columns:
        out = out[out["musim"].isin(seasons)]
    return out


def category_color(category):
    return {
        "BAIK": "#2DD4BF",
        "SEDANG": "#FBBF24",
        "TIDAK SEHAT": "#FB7185",
        "SANGAT TIDAK SEHAT": "#A78BFA",
        "BERBAHAYA": "#F87171",
    }.get(str(category).upper(), "#94A3B8")


def status_label(value):
    if pd.isna(value):
        return "Tidak tersedia"
    if value <= 50:
        return "Baik"
    if value <= 100:
        return "Sedang"
    if value <= 200:
        return "Tidak Sehat"
    if value <= 300:
        return "Sangat Tidak Sehat"
    return "Berbahaya"


def kpis(df):
    valid = df["max_ispu"].dropna()
    if valid.empty:
        return {"mean": None, "median": None, "risk_pct": None, "observations": 0}
    return {
        "mean": round(valid.mean(), 1),
        "median": round(valid.median(), 1),
        "risk_pct": round((valid > RISK_THRESHOLD).mean() * 100, 1),
        "observations": int(valid.count()),
    }


def summarize_stations(records, comparison_records=None):
    if records is None or records.empty:
        return pd.DataFrame()
    valid = records.dropna(subset=["max_ispu"]).copy()
    if valid.empty:
        return pd.DataFrame()
    summary = valid.groupby("kode_stasiun").agg(
        n_valid_5st=("max_ispu", "count"),
        median_ispu=("max_ispu", "median"),
        iqr_ispu=("max_ispu", lambda values: values.quantile(0.75) - values.quantile(0.25)),
        hari_berisiko=("max_ispu", lambda values: int((values > RISK_THRESHOLD).sum())),
        pct_hari_berisiko=("max_ispu", lambda values: (values > RISK_THRESHOLD).mean() * 100),
        mean_pm25=("pm25", "mean"),
    ).reset_index()
    summary["median_ispu"] = summary["median_ispu"].round(1)
    summary["iqr_ispu"] = summary["iqr_ispu"].round(1)
    summary["pct_hari_berisiko"] = summary["pct_hari_berisiko"].round(2)
    summary["mean_pm25"] = summary["mean_pm25"].round(2)
    comparison = (
        comparison_records.dropna(subset=["max_ispu"]).copy()
        if comparison_records is not None
        else valid
    )
    daily_max = comparison.groupby("tanggal")["max_ispu"].transform("max")
    ties = comparison.loc[comparison["max_ispu"].eq(daily_max)].copy()
    ties["_share"] = 1 / ties.groupby("tanggal")["kode_stasiun"].transform("count")
    top_share = ties.groupby("kode_stasiun")["_share"].sum().div(valid["tanggal"].nunique()).mul(100)
    summary["porsi_tertinggi_5st_pct"] = (
        summary["kode_stasiun"].map(top_share).fillna(0).round(2)
    )
    return summary


def get_insights(city, station_summary):
    insights = []
    if city is not None and not city.empty:
        latest = city.sort_values("tanggal").dropna(subset=["max_ispu"]).tail(1)
        if not latest.empty:
            row = latest.iloc[0]
            insights.append({
                "title": "Observasi terbaru",
                "text": f"ISPU {row['max_ispu']:.0f}; kategori {row['kategori']}; parameter kritis {row['parameter_kritis']}.",
                "date": row["tanggal"].strftime("%d %B %Y"),
            })
    if station_summary is not None and not station_summary.empty:
        ranked = station_summary.dropna(subset=["porsi_tertinggi_5st_pct"]).sort_values(
            "porsi_tertinggi_5st_pct", ascending=False
        )
        if not ranked.empty:
            row = ranked.iloc[0]
            insights.append({
                "title": "Stasiun paling sering tertinggi",
                "text": f"{row['kode_stasiun']} menjadi stasiun tertinggi pada {row['porsi_tertinggi_5st_pct']:.2f}% dari observasi yang tersedia.",
            })
    valid_city = city.dropna(subset=["max_ispu"]) if city is not None and not city.empty else pd.DataFrame()
    if not valid_city.empty:
        risk_pct = (valid_city["risk"].fillna(0) > 0).mean() * 100
        insights.append({
            "title": "Cakupan hari berisiko",
            "text": f"{risk_pct:.1f}% hari memenuhi definisi risiko ISPU > {RISK_THRESHOLD}.",
        })
    return insights


def predict_risk(values):
    model = load_json("model_logreg.json")
    if not model:
        return None
    features = model["features"]
    scaled = []
    for i, feature in enumerate(features):
        mean = model["scaler_mean"][i]
        scale = model["scaler_scale"][i]
        value = float(values.get(feature, mean))
        scaled.append((value - mean) / scale)
    logit = float(model["intercept"])
    for coef, value in zip(model["coef"], scaled):
        logit += float(coef) * value
    probability = 1 / (1 + math.exp(-max(-50, min(50, logit))))
    return probability