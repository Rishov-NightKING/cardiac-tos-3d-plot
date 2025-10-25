# -*- coding: utf-8 -*-
"""
Cardiac 3D Activation Map Visualization

A standalone module for generating 3D activation maps from cardiac DENSE MRI data.

This package provides tools for visualizing cardiac activation patterns in 3D,
with support for interpolation and smoothing to create physiologically realistic
surfaces from sparse slice data.

Main Functions:
    - load_patient_data: Load patient data from dataset
    - plot_3d_activation_map: Generate 3D visualization
    - generate_3D_Activation_map: Core visualization function (advanced)

Example:
    >>> from cardiac_3d_plot import load_patient_data, plot_3d_activation_map
    >>> patient_data = load_patient_data('SET01-CT11', dataset_dir='/path/to/data')
    >>> fig = plot_3d_activation_map(patient_data, smoothing=200, interpolate=True)
    >>> import matplotlib.pyplot as plt
    >>> plt.show()

Command Line:
    python -m cardiac_3d_plot.plot_activation --patient SET01-CT11 --interpolate
"""

__version__ = '1.0.0'
__author__ = 'Cardiac Imaging Lab'
__license__ = 'MIT'

from .plot_activation import load_patient_data, plot_3d_activation_map
from .visualization import generate_3D_Activation_map
from .data_loader import load_data_from_table, loadmat
from .utils import spl2patchSA, cart2pol, pol2cart

__all__ = [
    # Main API functions
    'load_patient_data',
    'plot_3d_activation_map',
    'generate_3D_Activation_map',

    # Data loading
    'load_data_from_table',
    'loadmat',

    # Utilities
    'spl2patchSA',
    'cart2pol',
    'pol2cart',
]
