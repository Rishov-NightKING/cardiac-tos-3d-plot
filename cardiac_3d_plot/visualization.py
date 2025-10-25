# -*- coding: utf-8 -*-
"""
3D Cardiac Activation Map Visualization

This module contains the core visualization logic for generating 3D activation maps
from cardiac DENSE MRI data with interpolation and smoothing capabilities.
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import mpl_toolkits.mplot3d.art3d as art3d
from matplotlib.patches import PathPatch
from matplotlib.text import TextPath
from matplotlib.transforms import Affine2D
from scipy.interpolate import RectBivariateSpline, NearestNDInterpolator


def text3d(ax, xyz, s, zdir="z", size=None, angle=0, usetex=False, **kwargs):
    """
    Plot 3D text on matplotlib axes.

    Based on: http://members.cbio.mines-paristech.fr/~nvaroquaux/tmp/matplotlib/examples/mplot3d/pathpatch3d_demo.html

    Args:
        ax: Matplotlib 3D axis object
        xyz: (x, y, z) position tuple
        s: String to plot
        zdir: Direction to treat as the third dimension ('x', 'y', or 'z')
        size: Text size
        angle: Rotation angle in radians
        usetex: Whether to interpret string as LaTeX
        **kwargs: Additional arguments passed to PathPatch
    """
    x, y, z = xyz

    if zdir == "y":
        xy1, z1 = (x, z), y
    elif zdir == "x":
        xy1, z1 = (y, z), x
    else:
        xy1, z1 = (x, y), z

    text_path = TextPath((0, 0), s, size=size, usetex=usetex)
    trans = Affine2D().rotate(angle).translate(xy1[0], xy1[1])

    p1 = PathPatch(trans.transform_path(text_path), **kwargs)
    ax.add_patch(p1)
    art3d.pathpatch_2d_to_3d(p1, z=z1, zdir=zdir)


def generate_3D_Activation_map(data,
                               tos_key='TOS126',
                               spatial_location_key='slice_spatial_location',
                               interpolate=True,
                               spatial_interp_method='cubic',
                               value_interp_method='linear',
                               smoothing=200,
                               title=None,
                               slice_spatial_order='increasing',
                               align_centers=True,
                               keep_ori_slice_locations=True,
                               vmax=None, vmin=17,
                               axe=None,
                               view_elev=30, view_azim=-10,
                               colorbar=False, axis_off=False):
    """
    Generate 3D activation map from cardiac DENSE MRI data.

    This function creates a 3D scatter plot visualization of cardiac activation
    patterns across multiple slice locations. It supports interpolation for
    creating dense point clouds and smoothing for physiologically realistic surfaces.

    Args:
        data: List of dictionaries containing patient slice data. Each dict should have:
              - tos_key: TOS activation values (126 sectors)
              - spatial_location_key: Slice spatial location (mm)
              - 'AnalysisFv': Dictionary with 'vertices', 'faces', 'layerid' keys
        tos_key: Key for TOS data in each slice dictionary (default: 'TOS126')
        spatial_location_key: Key for spatial location (default: 'slice_spatial_location')
        interpolate: Whether to interpolate between slices (default: True)
        spatial_interp_method: Interpolation method for spatial coordinates
                              ('linear', 'cubic', 'quintic') (default: 'cubic')
        value_interp_method: Interpolation method for TOS values
                            ('linear', 'cubic', 'nearest') (default: 'linear')
        smoothing: Smoothing parameter for RectBivariateSpline
                   0 = exact fit through points, >0 = smooth fit (default: 200)
        title: Plot title (default: None)
        slice_spatial_order: Order slices by spatial location
                            ('increasing' or 'decreasing') (default: 'increasing')
        align_centers: Whether to align slice centers (default: True)
        keep_ori_slice_locations: Keep original slice locations (deprecated, unused)
        vmax: Maximum value for colormap (default: None = auto)
        vmin: Minimum value for colormap (default: 17)
        axe: Existing matplotlib 3D axis (default: None = create new)
        view_elev: Viewing elevation angle in degrees (default: 30)
        view_azim: Viewing azimuth angle in degrees (default: -10)
        colorbar: Whether to show colorbar (default: False)
        axis_off: Whether to turn off axis display (default: False)

    Returns:
        matplotlib.figure.Figure: The generated figure object

    Example:
        >>> fig = generate_3D_Activation_map(
        ...     data=patient_data,
        ...     tos_key='TOS126',
        ...     interpolate=True,
        ...     smoothing=200,
        ...     title='3D Activation Map',
        ...     vmin=17, vmax=60
        ... )
        >>> plt.show()
    """

    # 1) Sort slices by spatial location
    if slice_spatial_order == 'increasing':
        slice_order = np.argsort([datum[spatial_location_key] for datum in data])
    elif slice_spatial_order == 'decreasing':
        slice_order = np.argsort([datum[spatial_location_key] for datum in data])[::-1]
    else:
        slice_order = np.arange(len(data))

    data = [data[idx] for idx in slice_order]

    # 2) Align slice centers
    if align_centers:
        vertices_of_each_slice = [slice_data['AnalysisFv']['vertices'] for slice_data in data]
        vertices_x_mean = np.mean(np.concatenate([v[:,0] for v in vertices_of_each_slice]))
        vertices_y_mean = np.mean(np.concatenate([v[:,1] for v in vertices_of_each_slice]))

        for slice_data in data:
            slice_data['AnalysisFv']['vertices'][:,0] -= vertices_x_mean
            slice_data['AnalysisFv']['vertices'][:,1] -= vertices_y_mean

    # 3) Build coordinate grids from slice data
    n_sectors = 126
    n_slices = len(data)
    xs_raw_grid = np.zeros((n_slices, n_sectors))
    ys_raw_grid = np.zeros((n_slices, n_sectors))
    zs_raw_grid = np.zeros((n_slices, n_sectors))
    TOS_raw_grid = np.zeros((n_slices, n_sectors))
    zs_denom = 8  # Scaling factor for z-coordinates

    for slice_idx, slice_data in enumerate(data):
        # Extract mid-layer vertices (layer 3)
        mid_layer_faces = [
            slice_data['AnalysisFv']['faces'][face_idx]
            for face_idx in range(len(slice_data['AnalysisFv']['layerid']))
            if slice_data['AnalysisFv']['layerid'][face_idx] == 3
        ]

        mid_layer_vertices = np.concatenate([
            np.expand_dims(slice_data['AnalysisFv']['vertices'][face-1], axis=0)
            for face in mid_layer_faces
        ])

        # Average vertex coordinates to get sector centers
        xs_raw_grid[slice_idx, :] = np.mean(mid_layer_vertices[:,:,0], axis=1)
        ys_raw_grid[slice_idx, :] = np.mean(mid_layer_vertices[:,:,1], axis=1)
        zs_raw_grid[slice_idx, :] = slice_data[spatial_location_key] / zs_denom
        TOS_raw_grid[slice_idx, :] = np.squeeze(slice_data[tos_key])[:n_sectors]

    # 4) Interpolate to create dense 3D point cloud
    if interpolate:
        sector_indices = np.arange(n_sectors)
        slice_z_locations = np.array([slice_data[spatial_location_key] for slice_data in data])

        # Handle duplicate z-locations (average data at duplicates)
        unique_z, inverse_indices = np.unique(slice_z_locations, return_inverse=True)

        if len(unique_z) < len(slice_z_locations):
            print(f"  Found {len(slice_z_locations) - len(unique_z)} duplicate slice locations, averaging data")
            xs_unique = np.zeros((len(unique_z), n_sectors))
            ys_unique = np.zeros((len(unique_z), n_sectors))
            TOS_unique = np.zeros((len(unique_z), n_sectors))

            for i, z_val in enumerate(unique_z):
                mask = slice_z_locations == z_val
                xs_unique[i, :] = np.mean(xs_raw_grid[mask, :], axis=0)
                ys_unique[i, :] = np.mean(ys_raw_grid[mask, :], axis=0)
                TOS_unique[i, :] = np.mean(TOS_raw_grid[mask, :], axis=0)

            slice_z_locations = unique_z
            xs_raw_grid_for_interp = xs_unique
            ys_raw_grid_for_interp = ys_unique
            TOS_raw_grid_for_interp = TOS_unique
            n_slices = len(unique_z)
        else:
            xs_raw_grid_for_interp = xs_raw_grid
            ys_raw_grid_for_interp = ys_raw_grid
            TOS_raw_grid_for_interp = TOS_raw_grid

        # Create interpolation functions with smoothing
        # smoothing parameter s: 0=exact fit (passes through all points), >0=smooth fit
        interp_x = RectBivariateSpline(
            slice_z_locations, sector_indices, xs_raw_grid_for_interp,
            kx=min(3, len(slice_z_locations)-1), ky=3, s=smoothing
        )
        interp_y = RectBivariateSpline(
            slice_z_locations, sector_indices, ys_raw_grid_for_interp,
            kx=min(3, len(slice_z_locations)-1), ky=3, s=smoothing
        )

        # Interpolate TOS values based on specified method
        if value_interp_method == 'linear':
            interp_TOS = RectBivariateSpline(
                slice_z_locations, sector_indices, TOS_raw_grid_for_interp,
                kx=1, ky=1, s=smoothing
            )
        elif value_interp_method in ['cubic', 'quintic']:
            interp_TOS = RectBivariateSpline(
                slice_z_locations, sector_indices, TOS_raw_grid_for_interp,
                kx=min(3, len(slice_z_locations)-1), ky=3, s=smoothing
            )
        elif value_interp_method == 'nearest':
            interp_TOS = None  # Handle separately below
        else:
            interp_TOS = RectBivariateSpline(
                slice_z_locations, sector_indices, TOS_raw_grid_for_interp,
                kx=min(3, len(slice_z_locations)-1), ky=3, s=smoothing
            )

        # Generate dense grid (50 interpolated slices)
        n_slices_interp = 50
        n_sectors_interp = n_sectors

        if slice_spatial_order == 'increasing':
            z_dense = np.linspace(slice_z_locations.min(), slice_z_locations.max(), n_slices_interp)
        elif slice_spatial_order == 'decreasing':
            z_dense = np.linspace(slice_z_locations.max(), slice_z_locations.min(), n_slices_interp)
        else:
            z_dense = np.linspace(slice_z_locations.min(), slice_z_locations.max(), n_slices_interp)

        sector_indices_dense = sector_indices

        # Evaluate interpolations
        xs_grid = interp_x(z_dense, sector_indices_dense)
        ys_grid = interp_y(z_dense, sector_indices_dense)
        zs_grid = np.tile(z_dense[:, None] / zs_denom, (1, n_sectors_interp))

        if interp_TOS is not None:
            TOS_grid = interp_TOS(z_dense, sector_indices_dense)
        else:
            # Nearest neighbor interpolation for TOS
            raw_points = []
            raw_values = []
            for i, z_loc in enumerate(slice_z_locations):
                for j, sector_idx in enumerate(sector_indices):
                    raw_points.append([z_loc, sector_idx])
                    raw_values.append(TOS_raw_grid[i, j])

            nearest_interp = NearestNDInterpolator(raw_points, raw_values)

            query_points = []
            for z in z_dense:
                for sector_idx in sector_indices_dense:
                    query_points.append([z, sector_idx])

            TOS_values = nearest_interp(query_points)
            TOS_grid = TOS_values.reshape(n_slices_interp, n_sectors_interp)

        print(f"  Interpolated from {n_slices} to {n_slices_interp} slices ({n_slices_interp * n_sectors_interp} total points)")

    else:
        # No interpolation - use raw grids
        xs_grid = xs_raw_grid
        ys_grid = ys_raw_grid
        zs_grid = zs_raw_grid
        TOS_grid = TOS_raw_grid

    # 5) Create 3D scatter plot
    xs_flat, ys_flat, zs_flat, TOS_flat = [
        grid_data.flatten()
        for grid_data in [xs_grid, ys_grid, zs_grid, TOS_grid]
    ]

    fig = plt.figure()
    axe = fig.gca(projection='3d')

    scatter_plot = axe.scatter(
        xs_flat, ys_flat, zs_flat,
        s=50, c=TOS_flat, cmap='jet',
        zorder=2, vmax=vmax, vmin=vmin
    )

    axe.view_init(elev=view_elev, azim=view_azim)
    axe.set_xlabel('X')
    axe.set_ylabel('Y')
    axe.set_zlabel('Spatial Location')

    if axis_off:
        axe.set_axis_off()

    if title is not None:
        axe.set_title(title)

    if colorbar:
        plt.colorbar(scatter_plot, ax=axe)

    # 6) Draw sector labels (6 major sectors)
    draw_sectors = True
    if draw_sectors:
        sector_lines_center_x = np.mean(xs_flat)
        sector_lines_center_y = np.mean(ys_flat)
        sector_lines_center_z = np.min(zs_flat) - 10

        sector_names = [
            'inferoseptal', 'inferior', 'inferolateral',
            'anterolateral', 'anterior', 'anteroseptal'
        ]

        for sector_idx in range(6):
            # Get start of sector
            start_sub_sector_idx = (n_sectors // 6) * sector_idx
            start_sub_sector_vertices = data[0]['AnalysisFv']['vertices'][
                data[0]['AnalysisFv']['faces'][start_sub_sector_idx] - 1
            ]
            start_sub_sector_1st_x, start_sub_sector_1st_y = start_sub_sector_vertices[0,:]

            # Get middle of sector for label placement
            mid_sub_sector_idx = (n_sectors // 6) * sector_idx + n_sectors // 12
            mid_sub_sector_vertices = data[0]['AnalysisFv']['vertices'][
                data[0]['AnalysisFv']['faces'][mid_sub_sector_idx] - 1
            ]
            mid_sub_sector_center_x, mid_sub_sector_center_y = np.mean(
                mid_sub_sector_vertices, axis=0
            )

            # Draw sector label
            text3d(
                axe,
                (mid_sub_sector_center_x, mid_sub_sector_center_y, sector_lines_center_z),
                sector_names[sector_idx],
                angle=view_azim + 45,
                zdir='z',
                size=2
            )

    return fig
