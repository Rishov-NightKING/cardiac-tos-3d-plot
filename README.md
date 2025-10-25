# Cardiac 3D Activation Map Visualization

A standalone Python module for generating 3D activation maps from cardiac DENSE (Displacement Encoding with Stimulated Echoes) MRI data.

![Python 3.8](https://img.shields.io/badge/python-3.8-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Overview

This module provides tools for visualizing cardiac activation patterns in 3D, with support for:
- **Dense interpolation** from sparse slice data (e.g., 9 slices → 50 interpolated slices)
- **Physiologically realistic smoothing** to avoid overfitting measurement noise
- **Automatic duplicate detection** for robust data loading
- **Bull's-eye sector labels** for cardiac anatomy reference
- **Flexible input** accepting both patient names and folder paths

## Features

✨ **Dense 3D Point Clouds**: Interpolate from ~1,000 sparse points to 6,300+ dense points

🎯 **Smooth Surfaces**: Configurable smoothing (default: 200) prevents unrealistic fluctuations

🔍 **Duplicate Handling**: Automatically detects and averages duplicate spatial locations

📊 **Bull's-Eye Views**: 6-sector anatomical labels (inferoseptal, inferior, inferolateral, etc.)

🖥️ **Dual Interface**: Both command-line and Python API support

📁 **Flexible Paths**: Accept patient names (`SET01-CT11`) or full folder paths

## Installation

### Create Conda Environment

```bash
# Clone or download this module
cd cardiac-3d-plot

# Create environment from YAML file
conda env create -f environment.yml

# Activate environment
conda activate cardiac-3d-plot
```

### Alternative: Manual Installation

```bash
conda create -n cardiac-3d-plot python=3.8
conda activate cardiac-3d-plot
pip install -r requirements.txt
```

## Quick Start

### Command Line Usage

```bash
# Basic usage with default settings (smoothing=200, interpolate=True)
python -m cardiac_3d_plot.plot_activation --patient SET01-CT11

# Using patient folder path instead of name
python -m cardiac_3d_plot.plot_activation --patient "C:\path\to\SET01\CT11"

# Custom smoothing
python -m cardiac_3d_plot.plot_activation --patient SET01-CT11 --smoothing 500

# Disable interpolation (sparse point cloud)
python -m cardiac_3d_plot.plot_activation --patient SET01-CT11 --no-interpolate

# Specify output file
python -m cardiac_3d_plot.plot_activation --patient SET01-CT11 --output my_map.png
```

### Python API Usage

```python
from cardiac_3d_plot import load_patient_data, plot_3d_activation_map
import matplotlib.pyplot as plt

# Load patient data
patient_data = load_patient_data(
    patient_name='SET01-CT11',
    dataset_dir='C:\\path\\to\\CRT_TOS_Data_Jerry'
)

# Generate 3D activation map
fig = plot_3d_activation_map(
    patient_data=patient_data,
    interpolate=True,
    smoothing=200,
    vmin=17,
    vmax=60,
    title='3D Activation Map - SET01-CT11',
    save_filename='results/activation_map.png'
)

# Display
plt.show()
```

## Parameters Reference

### Command Line Arguments

| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--patient` | str | SET01-CT11 | Patient name or folder path |
| `--tos-key` | str | TOS126 | TOS data key in .mat files |
| `--interpolate` | flag | True | Enable interpolation |
| `--no-interpolate` | flag | - | Disable interpolation |
| `--smoothing` | float | 200 | Smoothing parameter (0=exact fit, >0=smooth) |
| `--vmin` | float | 17.0 | Minimum colormap value |
| `--vmax` | float | 60.0 | Maximum colormap value |
| `--output` | str | auto | Output filename (auto: `results/3D_activation_map_{patient}_{tos_key}.png`) |
| `--dataset-dir` | str | (hardcoded) | Dataset base directory |

### Python API Parameters

#### `load_patient_data()`

```python
load_patient_data(patient_name, dataset_dir=..., data_records_filename=None)
```

- **patient_name** (str): Patient identifier (e.g., 'SET01-CT11')
- **dataset_dir** (str): Path to dataset root directory
- **data_records_filename** (str, optional): Excel file with metadata (default: auto-detected)

Returns: List of dictionaries containing slice data

#### `plot_3d_activation_map()`

```python
plot_3d_activation_map(patient_data, tos_key='TOS126', title='3D Activation Map',
                       vmin=17, vmax=60, interpolate=True, align_centers=True,
                       smoothing=200, save_filename=None)
```

- **patient_data** (list): Output from `load_patient_data()`
- **tos_key** (str): Key for TOS values in data (default: 'TOS126')
- **title** (str): Plot title
- **vmin, vmax** (float): Colormap value range
- **interpolate** (bool): Enable interpolation (default: True)
- **align_centers** (bool): Align slice centers (default: True)
- **smoothing** (float): Smoothing parameter (0=exact fit, >0=smooth, default: 200)
- **save_filename** (str, optional): Save plot to file

Returns: matplotlib Figure object

## Data Format Requirements

### Dataset Structure

```
CRT_TOS_Data_Jerry/
├── record_sheets/
│   └── cardiac-strainmat-dataset-2021-07-04-late-activation-region-classification.xlsx
├── SET01/
│   ├── CT11/
│   │   ├── mat/
│   │   │   └── SET01-CT11-SL1_sa2.mat
│   │   ├── TOS/
│   │   └── ...
│   ├── CT12/
│   └── ...
├── SET02/
│   ├── CT28/
│   └── ...
└── ...
```

### Excel Record File Format

Required columns:
- **Set Name**: Dataset identifier (e.g., 'SET01')
- **Patient Name**: Patient identifier (e.g., 'CT11')
- **Slice Name**: Slice identifier (e.g., 'SL1')
- **Strain Data Path under Patient Directory**: Relative path to .mat file
- **Use**: 1 to include, 0 to exclude

### MATLAB .mat File Format

Required fields in .mat structure:
- `StrainInfo.CCmidSVD` or `StrainInfo.CCmid`: Strain matrix
- `TOSAnalysis.TOS126`: Time-to-Onset-of-Shortening (126 sectors)
- `SequenceInfo.SliceLocation`: Spatial location in mm
- `ROIInfo.RestingContour`: Cardiac contours
- `AnalysisInfo.PositionA`, `PositionB`, `Clockwise`: Geometry info

## Examples

### Example 1: Comparing Different Smoothing Values

```python
import matplotlib.pyplot as plt
from cardiac_3d_plot import load_patient_data, plot_3d_activation_map

# Load data once
patient_data = load_patient_data('SET01-CT11')

# Generate with different smoothing values
fig1 = plot_3d_activation_map(patient_data, smoothing=0, title='No Smoothing (s=0)')
fig2 = plot_3d_activation_map(patient_data, smoothing=50, title='Light Smoothing (s=50)')
fig3 = plot_3d_activation_map(patient_data, smoothing=200, title='Default Smoothing (s=200)')
fig4 = plot_3d_activation_map(patient_data, smoothing=500, title='Heavy Smoothing (s=500)')

plt.show()
```

### Example 2: Batch Processing Multiple Patients

```python
from cardiac_3d_plot import load_patient_data, plot_3d_activation_map
from pathlib import Path

patients = ['SET01-CT11', 'SET01-CT12', 'SET02-CT28']
output_dir = Path('batch_results')
output_dir.mkdir(exist_ok=True)

for patient in patients:
    print(f"Processing {patient}...")
    patient_data = load_patient_data(patient)

    plot_3d_activation_map(
        patient_data,
        title=f'3D Activation Map - {patient}',
        save_filename=str(output_dir / f'{patient}_activation.png')
    )

print("Batch processing complete!")
```

### Example 3: Using Patient Folder Paths

```bash
# Instead of remembering patient names, drag-and-drop folder paths
python -m cardiac_3d_plot.plot_activation \
    --patient "C:\Users\...\CRT_TOS_Data_Jerry\SET01\CT11"

# The module automatically extracts:
#   Patient name: SET01-CT11
#   Dataset dir: C:\Users\...\CRT_TOS_Data_Jerry
```

## Troubleshooting

### Common Issues

**Issue**: `ModuleNotFoundError: No module named 'cardiac_3d_plot'`

**Solution**: Make sure you're running from the parent directory of `cardiac_3d_plot/`:
```bash
cd cardiac-3d-plot  # The directory containing cardiac_3d_plot/ subfolder
python -m cardiac_3d_plot.plot_activation --patient SET01-CT11
```

---

**Issue**: `FigureBase.gca() got an unexpected keyword argument 'projection'`

**Solution**: You're using matplotlib >= 3.4. Install matplotlib 3.3.4:
```bash
conda install matplotlib=3.3.4
```

---

**Issue**: `interp2d has been removed in SciPy 1.14.0`

**Solution**: You're using scipy >= 1.14. Install scipy 1.5.3:
```bash
conda install scipy=1.5.3
```

---

**Issue**: Duplicate spatial locations warning

**Solution**: This is normal for some patients. The module automatically keeps the first occurrence and removes duplicates. No action needed.

---

**Issue**: Surface has too many fluctuations (looks unrealistic)

**Solution**: Increase the smoothing parameter:
```bash
python -m cardiac_3d_plot.plot_activation --patient SET01-CT11 --smoothing 500
```

---

**Issue**: All points collapse to same location

**Solution**: Make sure you're using the latest version of the module. This bug was fixed by rewriting the interpolation logic.

## Dependencies

This module requires legacy versions of scientific Python packages due to API changes:

| Package | Version | Why This Version? |
|---------|---------|-------------------|
| Python | 3.8 | Compatibility with legacy packages |
| numpy | 1.19.5 | Stable base for scipy 1.5.3 |
| scipy | 1.5.3 | Has `interp2d` (removed in 1.14+) and stable `RectBivariateSpline` |
| matplotlib | 3.3.4 | Supports `projection='3d'` syntax (changed in 3.4+) |
| pandas | 1.2.4 | Excel file reading |
| openpyxl | 3.1.5 | Excel file backend |
| tqdm | 4.67.1 | Progress bars (optional) |

## License

MIT License

## Citation

If you use this module in your research, please cite:

```bibtex
@software{cardiac_3d_plot,
  title={Cardiac 3D Activation Map Visualization},
  author={Cardiac Imaging Lab},
  year={2025},
  url={https://github.com/yourorg/cardiac-3d-plot}
}
```

## Contact

For questions or issues, please:
- Open an issue on GitHub
- Contact: your.email@example.com

## Acknowledgments

This module was developed for visualizing cardiac activation patterns from DENSE MRI data.
Special thanks to the contributors of the original MTL-LMA project.
