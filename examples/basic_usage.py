# -*- coding: utf-8 -*-
"""
Basic Usage Example - Cardiac 3D Activation Map Visualization

This script demonstrates how to use the cardiac_3d_plot module to generate
3D activation maps from cardiac DENSE MRI data.
"""

import sys
from pathlib import Path

# Add parent directory to path to import the module
sys.path.insert(0, str(Path(__file__).parent.parent))

from cardiac_3d_plot import load_patient_data, plot_3d_activation_map
import matplotlib.pyplot as plt


def main():
    """
    Basic example showing how to load data and generate a 3D activation map.
    """

    # Configuration
    patient_name = 'SET01-CT11'
    dataset_dir = r'C:\Users\remus\OneDrive\Documents\Study\Researches\Projects\cardiac\Dataset\CRT_TOS_Data_Jerry'

    print(f"=== Cardiac 3D Activation Map - Basic Example ===\n")

    # Step 1: Load patient data
    print(f"Step 1: Loading data for patient {patient_name}...")
    patient_data = load_patient_data(
        patient_name=patient_name,
        dataset_dir=dataset_dir
    )

    if len(patient_data) == 0:
        print(f"Error: No data found for patient {patient_name}")
        return

    print(f"  ✓ Loaded {len(patient_data)} slices")

    # Step 2: Generate 3D activation map with default settings
    print(f"\nStep 2: Generating 3D activation map...")
    print(f"  - Interpolation: Enabled")
    print(f"  - Smoothing: 200 (physiologically realistic)")
    print(f"  - Value range: [17, 60] ms")

    fig = plot_3d_activation_map(
        patient_data=patient_data,
        tos_key='TOS126',
        title=f'3D Activation Map - {patient_name}',
        vmin=17,
        vmax=60,
        interpolate=True,
        smoothing=200,
        save_filename='results/basic_example_activation_map.png'
    )

    print(f"  ✓ Visualization complete!")

    # Step 3: Display the plot
    print(f"\nStep 3: Displaying plot...")
    print(f"  (Close the window to continue)")
    plt.show()

    print(f"\n=== Example Complete ===")
    print(f"Output saved to: results/basic_example_activation_map.png")


if __name__ == '__main__':
    main()
