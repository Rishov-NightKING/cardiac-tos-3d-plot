# -*- coding: utf-8 -*-
"""
3D Cardiac Activation Map Visualization - Main Script

This script provides both a command-line interface and Python API for generating
3D activation maps from cardiac DENSE MRI data.

Usage (CLI):
    python -m cardiac_3d_plot.plot_activation --patient SET01-CT11 --interpolate

Usage (Python API):
    from cardiac_3d_plot import load_patient_data, plot_3d_activation_map
    patient_data = load_patient_data('SET01-CT11', dataset_dir='/path/to/data')
    fig = plot_3d_activation_map(patient_data, smoothing=200, interpolate=True)

Environment:
    Requires Python 3.8 with legacy packages (numpy 1.19.5, scipy 1.5.3, matplotlib 3.3.4)
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import argparse
import os

# Import from local package
from data_loader import load_data_from_table, loadmat
from utils import spl2patchSA
from visualization import generate_3D_Activation_map


# Default dataset configuration
DEFAULT_DATASET_DIR = "/scratch/vst2hb/cardiac-3d-plot/CRT_TOS_Data_Jerry"
DEFAULT_RECORDS_FILENAME = '/scratch/vst2hb/cardiac-3d-plot/CRT_TOS_Data_Jerry/record_sheets/cardiac-strainmat-dataset-2021-07-04-late-activation-region-classification.xlsx'


def load_patient_data(patient_name, dataset_dir=DEFAULT_DATASET_DIR,
                     data_records_filename=None):
    """
    Load all slices for a specific patient.

    This function loads cardiac DENSE MRI data for all slices of a specified patient
    from the dataset. It automatically detects and removes duplicate spatial locations.

    Args:
        patient_name: Patient identifier (e.g., 'SET01-CT11')
        dataset_dir: Path to dataset directory
        data_records_filename: Excel file with data records (None = use default)

    Returns:
        list: List of dictionaries containing patient slice data, each with:
            - 'patient_slice_name': Combined identifier (e.g., 'SET01-CT11-SL1')
            - 'slice_spatial_location': Slice position in mm
            - 'TOS126': Time-to-Onset-of-Shortening values (126 sectors)
            - 'AnalysisFv': Face-vertex structure for 3D rendering
            - Other metadata fields

    Example:
        >>> patient_data = load_patient_data('SET01-CT11')
        >>> print(f"Loaded {len(patient_data)} slices")
    """
    if data_records_filename is None:
        data_records_filename = str(Path(dataset_dir, 'record_sheets', DEFAULT_RECORDS_FILENAME))

    print(f"Loading data for patient: {patient_name}")
    print(f"Dataset directory: {dataset_dir}")
    print(f"Records file: {data_records_filename}")

    # Define data types to load
    data_info = [
        {'type': 'strainMatFullResolutionSVD', 'tag': 'strainmat', 'config': {}},
        {'type': 'TOS126', 'config': {}, 'tag': 'reg'}
    ]

    # Load data for specific patient
    patient_data = load_data_from_table(
        data_records_filename=data_records_filename,
        dataset_dir=dataset_dir,
        data_info=data_info,
        load_num=None,
        include_patient_names=[patient_name]
    )

    print(f"Loaded {len(patient_data)} slices for patient {patient_name}")

    # Load AnalysisFv data for each slice
    for datum in patient_data:
        try:
            mat = loadmat(datum['DENSE_filename'])
            datum['AnalysisFv'] = spl2patchSA(mat)
            print(f"  - {datum['patient_slice_name']}: spatial location = {datum.get('slice_spatial_location', 'N/A')}")
        except Exception as e:
            print(f"  - Warning: Could not load AnalysisFv for {datum['patient_slice_name']}: {e}")

    # Check for and remove duplicate spatial locations
    seen_locations = {}
    unique_data = []
    duplicates_found = []

    for datum in patient_data:
        loc = datum.get('slice_spatial_location', None)
        slice_name = datum.get('patient_slice_name', 'Unknown')

        if loc is not None:
            if loc in seen_locations:
                duplicates_found.append({
                    'location': loc,
                    'kept': seen_locations[loc],
                    'removed': slice_name
                })
            else:
                seen_locations[loc] = slice_name
                unique_data.append(datum)
        else:
            unique_data.append(datum)

    if duplicates_found:
        print(f"\n⚠ WARNING: Found {len(duplicates_found)} duplicate spatial location(s):")
        for dup in duplicates_found:
            print(f"  - Location {dup['location']}: kept '{dup['kept']}', removed '{dup['removed']}'")
        print(f"  → Reduced from {len(patient_data)} to {len(unique_data)} unique slices")
        patient_data = unique_data

    return patient_data


def plot_3d_activation_map(patient_data, tos_key='TOS126', title='3D Activation Map',
                          vmin=17, vmax=60, interpolate=True, align_centers=True,
                          smoothing=200, save_filename=None):
    """
    Generate and display 3D activation map.

    This function creates a 3D visualization of cardiac activation patterns with
    optional interpolation and smoothing for physiologically realistic surfaces.

    Args:
        patient_data: List of patient slice data (from load_patient_data)
        tos_key: Key for TOS data (e.g., 'TOS126', 'TOS126_pred')
        title: Plot title
        vmin: Minimum value for colormap (default: 17)
        vmax: Maximum value for colormap (default: 60)
        interpolate: Whether to interpolate between slices (default: True)
        align_centers: Whether to align slice centers (default: True)
        smoothing: Smoothing parameter for interpolation
                   0 = exact fit through points, >0 = smooth fit (default: 200)
        save_filename: Optional filename to save the plot (None = don't save)

    Returns:
        matplotlib.figure.Figure: The generated figure object

    Example:
        >>> fig = plot_3d_activation_map(
        ...     patient_data,
        ...     interpolate=True,
        ...     smoothing=200,
        ...     save_filename='activation_map.png'
        ... )
        >>> plt.show()
    """
    print(f"\nGenerating 3D activation map with {tos_key}")
    print(f"  - Interpolate: {interpolate}")
    print(f"  - Smoothing: {smoothing}")
    print(f"  - Value range: [{vmin}, {vmax}]")
    print(f"  - Align centers: {align_centers}")

    fig = generate_3D_Activation_map(
        data=patient_data,
        tos_key=tos_key,
        spatial_location_key='slice_spatial_location',
        slice_spatial_order='increasing',
        title=title,
        vmax=vmax,
        vmin=vmin,
        interpolate=interpolate,
        align_centers=align_centers,
        smoothing=smoothing
    )

    if save_filename:
        plt.savefig(save_filename, dpi=300, bbox_inches='tight')
        print(f"Saved figure to: {save_filename}")

    return fig


def main():
    """Main function for command-line interface."""
    parser = argparse.ArgumentParser(
        description='Generate 3D activation maps from cardiac DENSE data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
            Examples:
            # Basic usage with patient name
            python -m cardiac_3d_plot.plot_activation --patient SET01-CT11

            # Using patient folder path
            python -m cardiac_3d_plot.plot_activation --patient "C:\\...\\SET01\\CT11"

            # Custom smoothing
            python -m cardiac_3d_plot.plot_activation --patient SET01-CT11 --smoothing 500

            # No interpolation
            python -m cardiac_3d_plot.plot_activation --patient SET01-CT11 --no-interpolate
                    """
    )

    parser.add_argument(
        '--patient', type=str, default='/scratch/vst2hb/cardiac-3d-plot/CRT_TOS_Data_Jerry/Pre_CRT_LBBB_with_scar/34_CM_MR',
        help='Patient name (e.g., SET01-CT11) or path to patient folder (e.g., C:\\...\\SET01\\CT11)'
    )
    parser.add_argument(
        '--tos-key', type=str, default='TOS126',
        help='TOS data key (default: TOS126)'
    )
    parser.add_argument(
        '--interpolate', action='store_true', default=True,
        help='Interpolate between slices (default)'
    )
    parser.add_argument(
        '--no-interpolate', action='store_false', dest='interpolate',
        help='Disable interpolation'
    )
    parser.add_argument(
        '--vmin', type=float, default=17.0,
        help='Minimum value for colormap (default: 17)'
    )
    parser.add_argument(
        '--vmax', type=float, default=60.0,
        help='Maximum value for colormap (default: 60)'
    )
    parser.add_argument(
        '--smoothing', type=float, default=200,
        help='Smoothing parameter for interpolation (0=exact fit, >0=smooth fit, default: 200)'
    )
    parser.add_argument(
        '--output', type=str, default=None,
        help='Output filename to save the plot'
    )
    parser.add_argument(
        '--dataset-dir', type=str, default=DEFAULT_DATASET_DIR,
        help='Path to dataset directory'
    )

    args = parser.parse_args()

    try:
        # Detect if patient is a path or name
        patient_input = args.patient
        if os.path.isdir(patient_input):
            # It's a path - extract patient name and dataset dir
            patient_path = Path(patient_input).resolve()
            # Extract SET01/CT11 → SET01-CT11
            patient_name = f"{patient_path.parent.name}-{patient_path.name}"
            # Dataset dir is parent of SET01
            dataset_dir = str(patient_path.parent.parent)
            print(f"Detected patient folder path:")
            print(f"  - Patient name: {patient_name}")
            print(f"  - Dataset directory: {dataset_dir}")
        else:
            # It's a patient name
            patient_name = patient_input
            dataset_dir = args.dataset_dir

        # Load patient data
        patient_data = load_patient_data(
            patient_name=patient_name,
            dataset_dir=dataset_dir
        )

        if len(patient_data) == 0:
            print(f"Error: No data found for patient {patient_name}")
            return

        # Sort by spatial location for proper 3D rendering
        patient_data = sorted(patient_data, key=lambda x: x.get('slice_spatial_location', 0))

        # Generate output filename if not specified
        if args.output is None:
            output_dir = Path('./results')
            output_dir.mkdir(exist_ok=True)
            args.output = str(output_dir / f'3D_activation_map_{patient_name}_{args.tos_key}.png')

        # Generate 3D activation map
        fig = plot_3d_activation_map(
            patient_data=patient_data,
            tos_key=args.tos_key,
            title=f'3D Activation Map - {patient_name}',
            vmin=args.vmin,
            vmax=args.vmax,
            interpolate=args.interpolate,
            align_centers=True,
            smoothing=args.smoothing,
            save_filename=args.output
        )

        # Show the plot
        plt.show()

        print("\n✓ Visualization complete!")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
