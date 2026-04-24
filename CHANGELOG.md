# Changelog

## [3.0.0] — 2026-04-24

### Added
- **Robust crossing detection** with linear interpolation for Onset and Offset dates
- **Confirmation points** parameter to validate crossings (avoid false triggers)
- **Seed buffer days** parameter to extend search window before sowing date
- **Debug columns** in results: LeftBase, RightBase, thresholds
- **Threshold visualization** in charts (horizontal dashed lines)
- **Algorithm documentation** (`docs/algorithm.md`)
- **Sample data generator** (`examples/generate_sample.py`)
- **GitHub-ready project structure** with README, LICENSE, .gitignore

### Changed
- Onset now uses minimum between seed date and peak (not global minimum)
- Offset uses first descending crossing after peak (not last point above threshold)
- Independent left/right thresholds with separate base values
- Onset/Offset values are interpolated (not nearest observed point)

### Fixed
- Offset no longer displaced by secondary growth curves after senescence
- Onset no longer triggered by pre-season noise

## [2.0.0] — 2026-03-15

### Added
- Gradient-based validation for Onset (positive slope) and Offset (negative slope)
- Web app version (HTML standalone)
- Light/white theme

## [1.0.0] — 2026-03-05

### Added
- Initial Python script for phenological metric extraction
- Single-season analysis: Onset, Max, Offset, TINDVI, Asymmetry
- Excel I/O with openpyxl
