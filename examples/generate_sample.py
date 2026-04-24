"""
Generate a sample NDVI time series dataset for testing the Phenology Metrics app.

Run:  python generate_sample.py
Out:  sample_data.xlsx
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


def synthetic_ndvi(dates, seed_date, base=0.12, amplitude=0.75, peak_offset=90,
                   sigma_up=25, sigma_down=35, noise=0.02):
    """Generate a synthetic NDVI curve resembling a rice crop growing season."""
    days = np.array([(d - seed_date).days for d in dates], dtype=float)
    peak_day = peak_offset
    
    ndvi = np.where(
        days <= peak_day,
        base + amplitude * np.exp(-0.5 * ((days - peak_day) / sigma_up) ** 2),
        base + amplitude * np.exp(-0.5 * ((days - peak_day) / sigma_down) ** 2),
    )
    ndvi += np.random.normal(0, noise, len(ndvi))
    ndvi = np.clip(ndvi, 0.05, 0.95)
    return ndvi


def main():
    np.random.seed(42)
    
    start = datetime(2022, 11, 1)
    end = datetime(2023, 7, 15)
    dates = pd.date_range(start, end, freq='5D')
    
    seeds = {
        "FPF-01":  datetime(2022, 12, 15),
        "FPF-02":  datetime(2022, 12, 15),
        "FSV-EC01": datetime(2022, 12, 29),
        "FSV-G01":  datetime(2022, 12, 29),
        "FSV-SJ01": datetime(2022, 12, 21),
        "FSV-T01":  datetime(2022, 12, 13),
    }
    
    data = {"date": dates}
    for plot_id, sd in seeds.items():
        peak_off = np.random.randint(75, 100)
        amp = 0.65 + np.random.random() * 0.2
        data[plot_id] = synthetic_ndvi(
            dates.to_pydatetime(), sd,
            amplitude=amp, peak_offset=peak_off,
            noise=0.015 + np.random.random() * 0.01,
        )
    
    df = pd.DataFrame(data)
    df.to_excel("sample_data.xlsx", index=False)
    print(f"Created sample_data.xlsx  ({len(df)} rows × {len(df.columns)} columns)")


if __name__ == "__main__":
    main()
