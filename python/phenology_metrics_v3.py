# -*- coding: utf-8 -*-
"""
Versión robusta para métricas fenológicas con series NDVI ya interpoladas y suavizadas.

Mejoras principales respecto a V2:
1) Onset se busca desde la fecha de siembra (o seed_buffer_days) hasta el pico.
2) El umbral de onset usa el mínimo dentro de ese tramo útil, no valores previos ajenos a la campaña.
3) Offset se obtiene con el PRIMER cruce descendente del umbral después del pico,
   evitando que una curva secundaria posterior desplace el final de la temporada.
4) Se usa interpolación lineal entre fechas para onset/offset.
5) Se guardan columnas de depuración (thresholds, bases y fechas base).
"""

from __future__ import annotations

import pandas as pd
import numpy as np

# =========================
# CONFIG
# =========================
INPUT_XLSX = r"/mnt/data/S2_2023_soom.xlsx"
OUTPUT_XLSX = r"/mnt/data/phenology_metrics_S2_2023_robust.xlsx"
DATE_COL = "date"
RATIO = 0.15          # 0.10 = 10%, 0.15 = 15%
SEED_BUFFER_DAYS = 0  # días antes de la siembra que permites usar para onset
CONFIRM_POINTS = 2    # nº mínimo de puntos consecutivos al otro lado del umbral para validar el cruce

# Activa el mapa que corresponde a esta campaña.
# Este archivo S2_2023_soom.xlsx va de nov-2022 a jul-2023.
seed = {
    "FPF": "15/12/2022",
    "FSV-EC": "29/12/2022",
    "FSV-G": "29/12/2022",
    "FSV-SJ": "21/12/2022",
    "FSV-T": "13/12/2022",
}


def trapz(y, x):
    try:
        return np.trapezoid(y, x=x)
    except Exception:
        return np.trapz(y, x=x)


def find_seed_date(plot_id: str, seed_map: dict) -> pd.Timestamp | None:
    """
    Busca la fecha de siembra usando coincidencia parcial del ID de parcela.
    Permite IDs como 'FPF-01_S2', 'FSV-EC101_S2', etc.
    """
    pid = str(plot_id).replace("_S2", "")
    for key, value in seed_map.items():
        if key in pid:
            return pd.to_datetime(value, format="%d/%m/%Y")
    return None


def _interp_datetime(t1: pd.Timestamp, t2: pd.Timestamp, y1: float, y2: float, threshold: float) -> pd.Timestamp:
    """Interpolación lineal de la fecha de cruce."""
    if y2 == y1:
        return t1
    frac = (threshold - y1) / (y2 - y1)
    return pd.to_datetime(int(t1.value + frac * (t2.value - t1.value)))


# -------------------------
# Detección robusta de cruces
# -------------------------
def find_onset_crossing(
    dates: pd.Series,
    values: pd.Series,
    threshold: float,
    start_idx: int,
    end_idx: int,
    confirm_points: int = 2,
) -> tuple[pd.Timestamp | None, int | None, float | None]:
    """
    Primer cruce ascendente del umbral dentro de [start_idx, end_idx].
    Se valida exigiendo 'confirm_points' consecutivos >= threshold.
    """
    y = values.to_numpy(dtype=float)
    x = pd.to_datetime(dates).reset_index(drop=True)
    n = len(y)

    if end_idx <= start_idx:
        return None, None, None

    for i in range(start_idx, min(end_idx, n - 1)):
        y1, y2 = y[i], y[i + 1]
        crossed = (y1 <= threshold <= y2) and (y2 >= y1)
        if not crossed:
            continue

        j_end = min(i + confirm_points, n)
        if np.all(y[i + 1:j_end] >= threshold):
            dt = _interp_datetime(x.iloc[i], x.iloc[i + 1], y1, y2, threshold)
            return dt, i, threshold

    return None, None, None


def find_offset_crossing(
    dates: pd.Series,
    values: pd.Series,
    threshold: float,
    start_idx: int,
    end_idx: int,
    confirm_points: int = 2,
) -> tuple[pd.Timestamp | None, int | None, float | None]:
    """
    Primer cruce descendente del umbral dentro de [start_idx, end_idx].
    Se valida exigiendo 'confirm_points' consecutivos <= threshold.
    Esto evita que una curva secundaria posterior mueva el offset.
    """
    y = values.to_numpy(dtype=float)
    x = pd.to_datetime(dates).reset_index(drop=True)
    n = len(y)

    if end_idx <= start_idx:
        return None, None, None

    for i in range(start_idx, min(end_idx, n - 1)):
        y1, y2 = y[i], y[i + 1]
        crossed = (y1 >= threshold >= y2) and (y2 <= y1)
        if not crossed:
            continue

        j_end = min(i + 1 + confirm_points, n)
        if np.all(y[i + 1:j_end] <= threshold):
            dt = _interp_datetime(x.iloc[i], x.iloc[i + 1], y1, y2, threshold)
            return dt, i, threshold

    return None, None, None


# -------------------------
# Métricas principales
# -------------------------
def compute_metrics_total_robust(
    series: pd.Series,
    seed_date: pd.Timestamp,
    ratio: float,
    seed_buffer_days: int = 0,
    confirm_points: int = 2,
) -> dict | None:
    """
    Calcula métricas fenológicas de una sola temporada principal.

    Lógica:
    - MAX: máximo global de la curva.
    - ONSET: primer cruce ascendente del umbral desde el mínimo entre siembra y pico.
    - OFFSET: primer cruce descendente del umbral después del pico.
    - El umbral izquierdo y derecho se calculan con bases independientes.
    """
    s = series.dropna()
    if len(s) < 5:
        return None

    dates = pd.Series(pd.to_datetime(s.index), index=s.index)
    order = np.argsort(dates.values)
    s = s.iloc[order].reset_index(drop=True)
    dates = dates.iloc[order].reset_index(drop=True)

    # --------------------
    # Pico principal
    # --------------------
    pos_max = int(np.argmax(s.values))
    max_val = float(s.iloc[pos_max])
    max_date = dates.iloc[pos_max]
    max_time = int((max_date - seed_date).days)

    # --------------------
    # ONSET
    # --------------------
    search_start_date = seed_date - pd.Timedelta(days=seed_buffer_days)
    valid_left = np.where(dates >= search_start_date)[0]
    if len(valid_left) == 0:
        return None

    pos_left_start = int(valid_left[0])
    if pos_left_start >= pos_max:
        return None

    left = s.iloc[pos_left_start: pos_max + 1].reset_index(drop=True)
    left_dates = dates.iloc[pos_left_start: pos_max + 1].reset_index(drop=True)
    pos_min_left_rel = int(np.argmin(left.values))
    pos_min_left = pos_left_start + pos_min_left_rel
    min_left = float(s.iloc[pos_min_left])
    left_base_date = dates.iloc[pos_min_left]

    thr_onset = min_left + ratio * (max_val - min_left)

    onset_date, onset_seg_idx, _ = find_onset_crossing(
        dates=dates,
        values=s,
        threshold=thr_onset,
        start_idx=pos_min_left,
        end_idx=pos_max,
        confirm_points=confirm_points,
    )
    if onset_date is None:
        # fallback: punto más cercano al umbral dentro del tramo útil
        local = s.iloc[pos_min_left:pos_max + 1].to_numpy(dtype=float)
        idx_local = int(np.argmin(np.abs(local - thr_onset)))
        onset_idx = pos_min_left + idx_local
        onset_date = dates.iloc[onset_idx]
        onset_val = float(s.iloc[onset_idx])
    else:
        onset_idx = int(onset_seg_idx)
        onset_val = float(thr_onset)

    onset_time = int((onset_date - seed_date).days)

    # --------------------
    # OFFSET
    # --------------------
    right = s.iloc[pos_max:].reset_index(drop=True)
    right_dates = dates.iloc[pos_max:].reset_index(drop=True)
    if len(right) < 3:
        return None

    pos_min_right_rel = int(np.argmin(right.values))
    pos_min_right = pos_max + pos_min_right_rel
    min_right = float(s.iloc[pos_min_right])
    right_base_date = dates.iloc[pos_min_right]

    thr_offset = min_right + ratio * (max_val - min_right)

    offset_date, offset_seg_idx, _ = find_offset_crossing(
        dates=dates,
        values=s,
        threshold=thr_offset,
        start_idx=pos_max,
        end_idx=len(s) - 1,
        confirm_points=confirm_points,
    )
    if offset_date is None:
        # fallback: primer punto <= threshold después del pico
        below = np.where(s.iloc[pos_max:].to_numpy(dtype=float) <= thr_offset)[0]
        if len(below) == 0:
            return None
        offset_idx = pos_max + int(below[0])
        offset_date = dates.iloc[offset_idx]
        offset_val = float(s.iloc[offset_idx])
    else:
        offset_idx = int(offset_seg_idx)
        offset_val = float(thr_offset)

    offset_time = int((offset_date - seed_date).days)

    if offset_date <= onset_date:
        return None

    # --------------------
    # Temporada onset -> offset
    # --------------------
    season_mask = (dates >= onset_date) & (dates <= offset_date)
    season = s.loc[season_mask.values].reset_index(drop=True)
    season_dates = dates.loc[season_mask.values].reset_index(drop=True)

    if len(season) < 3:
        return None

    before_max = max_time - onset_time
    after_max = offset_time - max_time
    length_gs = offset_time - onset_time

    green_up = (max_val - onset_val) / before_max if before_max > 0 else np.nan
    brown_down = (max_val - offset_val) / after_max if after_max > 0 else np.nan

    # Integrales respecto a línea base lineal onset-offset
    x_days = (season_dates - seed_date).dt.days.astype(float).values
    y = season.values.astype(float)

    if offset_time == onset_time:
        return None

    baseline_line = onset_val + ((offset_val - onset_val) / (offset_time - onset_time)) * (x_days - onset_time)
    y_corr = np.clip(y - baseline_line, 0, None)

    tindvi = trapz(y_corr, x_days)

    pos_max_season = int(np.argmax(y))
    t_before = trapz(y_corr[:pos_max_season + 1], x_days[:pos_max_season + 1])
    t_after = trapz(y_corr[pos_max_season:], x_days[pos_max_season:])
    asym = (t_before - t_after) if np.isfinite(t_before) and np.isfinite(t_after) else np.nan

    return {
        "Seed_Date": seed_date.date(),
        "Onset_Date": onset_date.date(),
        "Onset_Value": onset_val,
        "Onset_Time_days": onset_time,
        "Max_Date": max_date.date(),
        "Max_Value": max_val,
        "Max_Time_days": max_time,
        "Offset_Date": offset_date.date(),
        "Offset_Value": offset_val,
        "Offset_Time_days": offset_time,
        "BeforeMaxT_days": before_max,
        "AfterMaxT_days": after_max,
        "LengthGS_days": length_gs,
        "GreenUpSlope": green_up,
        "BrownDownSlope": brown_down,
        "TINDVI": tindvi,
        "TINDVIBeforeMax": t_before,
        "TINDVIAfterMax": t_after,
        "Assymetry": asym,
        "N_obs_season": int(len(season)),
        # depuración útil
        "LeftBase_Date": left_base_date.date(),
        "LeftBase_Value": min_left,
        "RightBase_Date": right_base_date.date(),
        "RightBase_Value": min_right,
        "Threshold_Onset": thr_onset,
        "Threshold_Offset": thr_offset,
    }


# =========================
# MAIN
# =========================
if __name__ == "__main__":
    df_raw = pd.read_excel(INPUT_XLSX)

    dates = pd.to_datetime(df_raw[DATE_COL])
    wide = df_raw.drop(columns=[DATE_COL])
    wide.index = dates
    plots_df = wide.T  # index: Plot_ID, columns: dates

    results = []
    skipped = []

    for plot_id, row in plots_df.iterrows():
        seed_date = find_seed_date(plot_id, seed)
        if seed_date is None:
            skipped.append((plot_id, "no_seed_match"))
            continue

        metrics = compute_metrics_total_robust(
            series=row,
            seed_date=seed_date,
            ratio=RATIO,
            seed_buffer_days=SEED_BUFFER_DAYS,
            confirm_points=CONFIRM_POINTS,
        )
        if metrics is None:
            skipped.append((plot_id, "metrics_failed"))
            continue

        metrics["Plot_ID"] = plot_id
        results.append(metrics)

    metrics_df = pd.DataFrame(results).set_index("Plot_ID").sort_index()
    skipped_df = pd.DataFrame(skipped, columns=["Plot_ID", "Reason"]).set_index("Plot_ID")

    with pd.ExcelWriter(OUTPUT_XLSX, engine="openpyxl") as writer:
        metrics_df.to_excel(writer, sheet_name="metrics_total")
        skipped_df.to_excel(writer, sheet_name="skipped")
        df_raw.to_excel(writer, sheet_name="input_preview", index=False)

    print("Listo. Guardado en:", OUTPUT_XLSX)
    print("Parcelas calculadas:", metrics_df.shape[0], " | Omitidas:", skipped_df.shape[0])
