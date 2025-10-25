# -*- coding: utf-8 -*-
"""
Cardiac DENSE Data Loading Utilities

This module provides functions for loading cardiac DENSE MRI data from .mat files
and Excel records for 3D activation map visualization.
"""

import numpy as np
import scipy.io as sio
import pandas as pd
from pathlib import Path


def loadmat(filename):
    """
    Load MATLAB .mat file.

    Args:
        filename: Path to .mat file

    Returns:
        dict: Loaded MATLAB data structure
    """
    return sio.loadmat(filename, struct_as_record=False, squeeze_me=True)


def extract_data_types_from_DENSEanalysis_file(mat, data_types, load_TOS=True):
    """
    Extract specific data types from DENSE analysis .mat file.

    Args:
        mat: Loaded MATLAB structure from DENSE analysis
        data_types: List of data types to extract
                   (e.g., ['strainMatFullResolutionSVD', 'TOS126'])
        load_TOS: Whether to load TOS (Time-to-Onset-of-Shortening) data

    Returns:
        dict: Dictionary containing extracted data with keys matching data_types

    Supported data types:
        - 'strainMatFullResolutionSVD': Full resolution strain matrix with SVD denoising
        - 'TOS126': Time-to-Onset-of-Shortening for 126 sectors
        - 'slice_spatial_location': Slice location in mm
    """
    data = {}

    # Always include spatial location
    data_types_to_load = data_types + ['slice_spatial_location']

    for data_type in data_types_to_load:
        if data_type == 'strainMatFullResolutionSVD':
            try:
                # Try to load pre-computed SVD denoised data
                data[data_type] = mat['StrainInfo'].CCmidSVD[None, None, :, :]
            except:
                # If not available, fall back to non-SVD version
                try:
                    data[data_type] = mat['StrainInfo'].CCmid[None, None, :, :]
                except:
                    print(f"Warning: Could not load {data_type}")
                    data[data_type] = None

        elif data_type == 'TOS126':
            if load_TOS:
                try:
                    # Look for TOS126 in TOSAnalysis
                    if hasattr(mat.get('TOSAnalysis', None), 'TOS126'):
                        data[data_type] = mat['TOSAnalysis'].TOS126[None, :]
                    elif hasattr(mat.get('TOSAnalysis', None), 'xsfullRes_new'):
                        data[data_type] = mat['TOSAnalysis'].xsfullRes_new[None, :]
                    elif hasattr(mat.get('TOSAnalysis', None), 'xsfullRes'):
                        data[data_type] = mat['TOSAnalysis'].xsfullRes[None, :]
                    else:
                        # TOS not in DENSE file, will be loaded from external file if available
                        data[data_type] = None
                except Exception as e:
                    # TOS not in DENSE file, will be loaded from external file if available
                    data[data_type] = None

        elif data_type == 'slice_spatial_location':
            try:
                data[data_type] = mat['SequenceInfo'][0, 0].SliceLocation
            except:
                print("Warning: Could not load slice spatial location")
                data[data_type] = None

        else:
            print(f"Warning: Unsupported data type '{data_type}', skipping")

    return data


def get_full_filename_from_slice_record(slice_record, dataset_dir, data_type):
    """
    Construct full file path from slice record and data type.

    Args:
        slice_record: Pandas Series containing slice metadata
        dataset_dir: Base directory path for dataset
        data_type: Column name in slice_record containing relative path

    Returns:
        str: Full absolute path to the data file
    """
    return str(Path(
        dataset_dir,
        slice_record['Set Name'],
        str(slice_record['Patient Name']),
        slice_record[data_type]
    ))


def load_data_from_table(data_records_filename, dataset_dir, data_info,
                         load_num=None, include_patient_names=None,
                         exclude_patient_names=None):
    """
    Load cardiac data from Excel record table.

    This function reads an Excel file containing metadata about DENSE MRI slices
    and loads the corresponding data files for specified patients.

    Args:
        data_records_filename: Path to Excel file with data records
        dataset_dir: Base directory containing patient data
        data_info: List of dictionaries specifying data types to load.
                   Each dict should have 'type' key, e.g.:
                   [{'type': 'strainMatFullResolutionSVD', 'tag': 'strainmat', 'config': {}},
                    {'type': 'TOS126', 'tag': 'reg', 'config': {}}]
        load_num: Optional limit on number of slices to load (int or None)
        include_patient_names: List of patient names to include (None = all)
        exclude_patient_names: List of patient names to exclude (None = none)

    Returns:
        list: List of dictionaries, one per slice, containing:
            - 'patient_name': Patient identifier (e.g., 'SET01-CT11')
            - 'slice_name': Slice identifier (e.g., 'SL1')
            - 'patient_slice_name': Combined identifier (e.g., 'SET01-CT11-SL1')
            - 'slice_spatial_location': Slice position in mm
            - Data fields specified in data_info (e.g., 'TOS126', 'strainMatFullResolutionSVD')
            - 'DENSE_filename': Path to source .mat file

    Example:
        >>> data_info = [
        ...     {'type': 'strainMatFullResolutionSVD', 'tag': 'strainmat', 'config': {}},
        ...     {'type': 'TOS126', 'tag': 'reg', 'config': {}}
        ... ]
        >>> patient_data = load_data_from_table(
        ...     data_records_filename='record.xlsx',
        ...     dataset_dir='/path/to/data',
        ...     data_info=data_info,
        ...     include_patient_names=['SET01-CT11']
        ... )
    """

    # Load Excel record file
    if data_records_filename.endswith('.xlsx'):
        data_records = pd.read_excel(data_records_filename, engine='openpyxl')
    else:
        data_records = pd.read_csv(data_records_filename)

    # Filter to only used records
    data_records_to_use = data_records[data_records['Use'] == 1]

    # Apply load_num limit if specified
    if load_num is not None:
        if isinstance(load_num, int):
            if load_num > 0:
                data_records_to_use = data_records_to_use.iloc[:load_num]
            elif load_num < 0:
                data_records_to_use = data_records_to_use.iloc[load_num:]

    # Extract data types from data_info
    if data_info is not None:
        if isinstance(data_info[0], str):
            data_types = data_info
        else:
            data_types = [item['type'] for item in data_info]
    else:
        data_types = ['strainMatFullResolutionSVD', 'TOS126']

    data = []

    # Load each slice
    for slice_idx, slice_record in data_records_to_use.iterrows():
        # Build patient/slice identifiers
        patient_name = slice_record['Set Name'] + '-' + str(slice_record['Patient Name'])
        slice_name = slice_record['Slice Name']
        patient_slice_name = patient_name + '-' + slice_name

        # Filter by patient name
        if include_patient_names is not None and patient_name not in include_patient_names:
            continue

        if exclude_patient_names is not None and patient_name in exclude_patient_names:
            continue

        # Load DENSE .mat file
        dense_filename = get_full_filename_from_slice_record(
            slice_record, dataset_dir,
            'Strain Data Path under Patient Directory'
        )

        try:
            mat = loadmat(dense_filename)
        except Exception as e:
            print(f"Warning: Failed to load {dense_filename}: {e}")
            continue

        # Extract requested data types
        slice_data = extract_data_types_from_DENSEanalysis_file(mat, data_types, load_TOS=True)

        # Add metadata
        slice_data['DENSE_filename'] = dense_filename
        slice_data['patient_name'] = patient_name
        slice_data['slice_name'] = slice_name
        slice_data['patient_slice_name'] = patient_slice_name

        # Load external TOS file if specified
        if not pd.isna(slice_record.get('TOS Data Path under Patient Directory', None)):
            if slice_record.get('Use External TOS File', 0) == 1:
                try:
                    tos_filename = get_full_filename_from_slice_record(
                        slice_record, dataset_dir,
                        'TOS Data Path under Patient Directory'
                    )
                    tos_mat = loadmat(tos_filename)

                    # Try different TOS keys
                    for tos_key in ['TOS126', 'xsfullRes_new', 'xsfullRes']:
                        if tos_key in tos_mat:
                            slice_data['TOS126'] = tos_mat[tos_key]
                            break
                except Exception as e:
                    print(f"Warning: Failed to load external TOS file: {e}")

        data.append(slice_data)

    return data
