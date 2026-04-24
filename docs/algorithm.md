# Algorithm Documentation — Phenology Metrics V3 Robust

## Overview

This document describes the algorithm used to extract phenological metrics from
NDVI (Normalized Difference Vegetation Index) time series of rice crop parcels.

The algorithm is designed for **smoothed and interpolated** NDVI series derived
from Sentinel-2 satellite imagery.

---

## 1. Input

- A time series of NDVI values indexed by date for each parcel
- A sowing (seed) date per parcel
- Configuration parameters: `ratio`, `seed_buffer_days`, `confirm_points`

## 2. Preprocessing

1. Remove NaN values
2. Sort observations chronologically
3. Identify the sowing date for each parcel via partial ID matching

## 3. Peak Detection

The **global maximum** of the NDVI series is taken as the peak:

```
pos_max = argmax(NDVI)
max_val = NDVI[pos_max]
max_date = dates[pos_max]
```

## 4. Onset Detection

### 4.1 Search Window

The search starts from `seed_date - seed_buffer_days` up to `pos_max`:

```
search_start = seed_date - seed_buffer_days
left_window = series[search_start : pos_max]
```

### 4.2 Threshold Computation

The threshold is computed using the minimum value within the left window:

```
min_left = min(left_window)
threshold_onset = min_left + ratio × (max_val - min_left)
```

### 4.3 Crossing Detection

The algorithm searches for the **first ascending crossing** of `threshold_onset`:

```
For each pair of consecutive points (i, i+1):
  If NDVI[i] ≤ threshold AND NDVI[i+1] ≥ threshold AND NDVI[i+1] ≥ NDVI[i]:
    → Potential crossing found
```

### 4.4 Confirmation

A crossing is validated only if the next `confirm_points` consecutive observations
remain **above** the threshold:

```
Validate: NDVI[i+1], NDVI[i+2], ..., NDVI[i+confirm_points] ≥ threshold
```

### 4.5 Interpolation

The exact crossing date is linearly interpolated:

```
fraction = (threshold - NDVI[i]) / (NDVI[i+1] - NDVI[i])
onset_date = date[i] + fraction × (date[i+1] - date[i])
onset_value = threshold
```

### 4.6 Fallback

If no confirmed crossing is found, the point closest to the threshold value
within the search window is used.

## 5. Offset Detection

### 5.1 Search Window

From `pos_max` to the end of the series.

### 5.2 Threshold Computation

Independent right-side threshold using the minimum after the peak:

```
min_right = min(series[pos_max:])
threshold_offset = min_right + ratio × (max_val - min_right)
```

### 5.3 Crossing Detection

First **descending crossing** of `threshold_offset`:

```
For each pair (i, i+1) after peak:
  If NDVI[i] ≥ threshold AND NDVI[i+1] ≤ threshold AND NDVI[i+1] ≤ NDVI[i]:
    → Potential crossing
```

### 5.4 Confirmation

Next `confirm_points` consecutive observations must remain **below** threshold.

### 5.5 Interpolation

Same linear interpolation as onset.

### 5.6 Fallback

First point ≤ threshold after the peak.

## 6. Season Metrics

### 6.1 Growing Season

```
season = series[onset_date : offset_date]
length_gs = offset_time - onset_time  (in days from sowing)
```

### 6.2 Slopes

```
green_up_slope = (max_val - onset_val) / (max_time - onset_time)
brown_down_slope = (max_val - offset_val) / (offset_time - max_time)
```

### 6.3 Time-Integrated NDVI (TINDVI)

A **linear baseline** is drawn from onset to offset:

```
baseline(t) = onset_val + (offset_val - onset_val) / (offset_time - onset_time) × (t - onset_time)
```

The corrected signal is clipped to zero:

```
NDVI_corrected(t) = max(0, NDVI(t) - baseline(t))
```

Integration uses the **trapezoidal rule**:

```
TINDVI = ∫ NDVI_corrected(t) dt   (from onset to offset)
```

### 6.4 Asymmetry

```
TINDVI_before = ∫ NDVI_corrected(t) dt   (onset to max)
TINDVI_after  = ∫ NDVI_corrected(t) dt   (max to offset)
asymmetry = TINDVI_before - TINDVI_after
```

Positive asymmetry → faster senescence than greenup.

---

## 7. Diagram

```
    NDVI
     ▲
     │          ●── Max
     │         / \
     │        /   \
     │       /     \
  thr├──●──/───────\──●── threshold
     │  onset       offset
     │ /               \
     │/                 \──
     └──────────────────────► Days from sowing
         ↑               ↑
       onset_t         offset_t
```

---

## References

- Jönsson & Eklundh (2004). TIMESAT — Computers & Geosciences.
- de Beurs & Henebry (2010). Spatio-temporal statistical methods — Springer.
