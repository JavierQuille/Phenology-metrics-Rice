# 🌾 Phenology Metrics — Rice Crop Analysis Tool

> **Robust phenological metric extraction from NDVI time series for rice crop monitoring.**

A browser-based web application and companion Python script for computing phenological metrics (Onset, Peak, Offset, TINDVI, and more) from vegetation index time series — designed for precision agriculture and remote sensing research.

![Version](https://img.shields.io/badge/version-3.0--robust-green)
![License](https://img.shields.io/badge/license-MIT-blue)
![No Install](https://img.shields.io/badge/install-none_required-brightgreen)

---

## 🎯 Features

- **Zero installation** — Open `index.html` in any modern browser
- **Upload `.xlsx` / `.csv`** files with NDVI time series
- **Robust crossing detection** with linear interpolation for precise Onset/Offset dates
- **Configurable parameters**: threshold ratio, seed buffer days, confirmation points
- **Interactive charts** with Chart.js — visualize NDVI curves, thresholds, baselines
- **Export results** to `.xlsx` with all metrics and debug columns
- **Responsive design** — works on desktop and mobile
- **Companion Python script** for batch processing and integration into pipelines

---

## 📸 Screenshots

| Configuration | Results Table | Interactive Chart |
|:---:|:---:|:---:|
| Upload data & set parameters | Metrics for all plots | Per-plot NDVI curve with phenological markers |

---

## 🚀 Quick Start

### Web App (No installation needed)

1. **Clone or download** this repository
2. **Open** `index.html` in your browser (Chrome, Firefox, Edge)
3. **Upload** your NDVI time series file (`.xlsx` or `.csv`)
4. **Configure** seed dates and parameters
5. **Click** "▶ Calcular métricas"
6. **Explore** results in the table or interactive charts
7. **Export** to `.xlsx`

```bash
git clone https://github.com/YOUR_USERNAME/phenology-metrics-app.git
cd phenology-metrics-app
# Just open index.html in your browser — that's it!
open index.html   # macOS
start index.html  # Windows
xdg-open index.html  # Linux
```

### Python Script

```bash
cd python/
pip install pandas numpy openpyxl
python phenology_metrics_v3.py
```

Edit the `CONFIG` section at the top of the script to set your input/output paths and seed dates.

---

## 📊 Input Data Format

Your Excel/CSV file should have this structure:

| date | Plot_A | Plot_B | Plot_C | ... |
|------|--------|--------|--------|-----|
| 2022-11-01 | 0.12 | 0.15 | 0.11 | ... |
| 2022-11-06 | 0.14 | 0.18 | 0.13 | ... |
| ... | ... | ... | ... | ... |

- **First column**: dates (configurable name, default: `date`)
- **Remaining columns**: NDVI values per plot/parcel
- Dates can be in `dd/mm/yyyy`, `yyyy-mm-dd`, or Excel serial format

---

## 📐 Metrics Computed

| Metric | Description |
|--------|-------------|
| **Onset_Date** | Start of growing season (interpolated ascending crossing) |
| **Onset_Value** | NDVI value at onset |
| **Max_Date** | Date of peak NDVI |
| **Max_Value** | Maximum NDVI value |
| **Offset_Date** | End of growing season (interpolated descending crossing) |
| **Offset_Value** | NDVI value at offset |
| **LengthGS_days** | Growing season length (Offset − Onset) |
| **GreenUpSlope** | Rate of greenup (NDVI/day) |
| **BrownDownSlope** | Rate of senescence (NDVI/day) |
| **TINDVI** | Time-integrated NDVI above baseline |
| **TINDVIBeforeMax** | TINDVI from Onset to Max |
| **TINDVIAfterMax** | TINDVI from Max to Offset |
| **Asymmetry** | Difference between before/after integrals |

### Debug Columns

| Column | Description |
|--------|-------------|
| **LeftBase_Date/Value** | Minimum point used for onset threshold |
| **RightBase_Date/Value** | Minimum point used for offset threshold |
| **Threshold_Onset** | Computed onset threshold value |
| **Threshold_Offset** | Computed offset threshold value |

---

## ⚙️ Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| **Ratio threshold** | `0.15` | Fraction of amplitude used to define onset/offset thresholds. `threshold = base + ratio × (max − base)` |
| **Seed buffer (days)** | `0` | Days before sowing date to start searching for onset |
| **Confirm points** | `2` | Consecutive points required above/below threshold to validate a crossing |
| **Date column** | `date` | Name of the date column in your input file |

---

## 🧮 Algorithm Overview

```
1. Sort time series by date
2. Find global MAX (peak NDVI)
3. ONSET detection:
   a. Search from seed_date (− buffer) to MAX
   b. Find minimum in that range → compute threshold
   c. Find first ascending crossing with interpolation
   d. Validate with N consecutive points ≥ threshold
4. OFFSET detection:
   a. Search from MAX to end of series
   b. Find minimum in right side → compute threshold
   c. Find first descending crossing with interpolation
   d. Validate with N consecutive points ≤ threshold
5. Compute season metrics:
   a. Linear baseline from Onset to Offset
   b. Trapezoidal integration above baseline → TINDVI
   c. Split at MAX for asymmetry analysis
```

---

## 📁 Project Structure

```
phenology-metrics-app/
├── index.html                      # Web app (open in browser)
├── python/
│   └── phenology_metrics_v3.py     # Python script for batch processing
├── examples/
│   ├── PL_2022_soom.xlsx           # Real rice NDVI dataset (Planet, 2022)
│   ├── sample_data.xlsx            # Synthetic sample data
│   └── generate_sample.py          # Sample data generator
├── docs/
│   └── algorithm.md                # Detailed algorithm documentation
├── CHANGELOG.md
├── LICENSE
└── README.md
```

---

## 📦 Example Datasets

### `PL_2022_soom.xlsx` — Real Data

Real NDVI time series from **Planet** satellite imagery for the **2021–2022 rice campaign** in Valencia, Spain.

| Property | Value |
|----------|-------|
| **Rows** | 55 observations |
| **Plots** | 37 parcels across 5 farm groups |
| **Date range** | Nov 2021 – Jul 2022 |
| **Temporal resolution** | ~5 days (interpolated/smoothed) |
| **Farm groups** | FPF (6), FSV-EC (15), FSV-G (3), FSV-SJ (7), FSV-T (6) |

**Default seed dates for this dataset** (already loaded in the app):

| Farm | Sowing Date |
|------|------------|
| FPF | 12/12/2021 |
| FSV-EC | 24/12/2021 |
| FSV-G | 10/12/2021 |
| FSV-SJ | 07/12/2021 |
| FSV-T | 09/12/2021 |

To use: open the app → upload `PL_2022_soom.xlsx` → update seed dates as shown above → run.

### `sample_data.xlsx` — Synthetic Data

Synthetic NDVI curves (6 plots) generated with `generate_sample.py` for testing.

---

## 🛠️ Tech Stack

### Web App
- **Vanilla HTML/CSS/JS** — no build step, no frameworks
- **[SheetJS (xlsx)](https://sheetjs.com/)** — Excel/CSV file parsing and export
- **[Chart.js](https://www.chartjs.org/)** — Interactive charting
- **[chartjs-plugin-annotation](https://www.chartjs.org/chartjs-plugin-annotation/)** — Threshold and marker lines

### Python Script
- **pandas** — Data manipulation
- **numpy** — Numerical computation
- **openpyxl** — Excel I/O

---

## 🌐 Deployment

### GitHub Pages (recommended)

1. Push this repo to GitHub
2. Go to **Settings → Pages**
3. Set source to **main branch**, root (`/`)
4. Your app will be live at `https://YOUR_USERNAME.github.io/phenology-metrics-app/`

### Local

Just open `index.html` — all dependencies load from CDN.

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-improvement`)
3. Commit your changes (`git commit -am 'Add new metric'`)
4. Push to the branch (`git push origin feature/my-improvement`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

## 📚 References

- Jönsson, P., & Eklundh, L. (2004). TIMESAT — a program for analyzing time-series of satellite sensor data. *Computers & Geosciences*, 30(8), 833–845.
- de Beurs, K. M., & Henebry, G. M. (2010). Spatio-temporal statistical methods for modelling land surface phenology. In *Phenological Research* (pp. 177–208). Springer.
- Araya, S., et al. (2018). CropPhenology: An R package for extracting crop phenology from time series remotely sensed vegetation index imagery. *Ecological Informatics*, 46, 45–56.

---

## ✉️ Contact

For questions or suggestions, please open an [issue](https://github.com/YOUR_USERNAME/phenology-metrics-app/issues).
