# -*- coding: utf-8 -*-
"""
DENSE MRI Utility Functions

This module contains utility functions for processing cardiac DENSE (Displacement
Encoding with Stimulated Echoes) MRI data, particularly for converting spline data
to patch representations used in 3D visualization.
"""

import numpy as np


def _rect_inter_inner(x1, x2):
    """Helper function for rectangle intersection calculation."""
    n1 = x1.shape[0] - 1
    n2 = x2.shape[0] - 1
    X1 = np.c_[x1[:-1], x1[1:]]
    X2 = np.c_[x2[:-1], x2[1:]]
    S1 = np.tile(X1.min(axis=1), (n2, 1)).T
    S2 = np.tile(X2.max(axis=1), (n1, 1))
    S3 = np.tile(X1.max(axis=1), (n2, 1)).T
    S4 = np.tile(X2.min(axis=1), (n1, 1))
    return S1, S2, S3, S4


def _rectangle_intersection_(x1, y1, x2, y2):
    """Find rectangle intersections between two curves."""
    S1, S2, S3, S4 = _rect_inter_inner(x1, x2)
    S5, S6, S7, S8 = _rect_inter_inner(y1, y2)

    C1 = np.less_equal(S1, S2)
    C2 = np.greater_equal(S3, S4)
    C3 = np.less_equal(S5, S6)
    C4 = np.greater_equal(S7, S8)

    ii, jj = np.nonzero(C1 & C2 & C3 & C4)
    return ii, jj


def intersections(x1, y1, x2, y2):
    """
    Compute (x,y) locations where two curves intersect.

    Based on: https://github.com/sukhbinder/intersection

    The curves can be broken with NaNs or have vertical segments.

    Args:
        x1, y1: First curve coordinates (array-like)
        x2, y2: Second curve coordinates (array-like)

    Returns:
        tuple: (x_intersect, y_intersect, i_indices, j_indices)
            - x_intersect, y_intersect: Intersection point coordinates
            - i_indices, j_indices: Indices in original curves

    Example:
        >>> x, y, i, j = intersections(x1, y1, x2, y2)
        >>> plt.plot(x1, y1, 'r')
        >>> plt.plot(x2, y2, 'g')
        >>> plt.plot(x, y, '*k')  # Intersection points
    """
    x1 = np.asarray(x1)
    x2 = np.asarray(x2)
    y1 = np.asarray(y1)
    y2 = np.asarray(y2)

    ii, jj = _rectangle_intersection_(x1, y1, x2, y2)
    n = len(ii)

    dxy1 = np.diff(np.c_[x1, y1], axis=0)
    dxy2 = np.diff(np.c_[x2, y2], axis=0)

    T = np.zeros((4, n))
    AA = np.zeros((4, 4, n))
    AA[0:2, 2, :] = -1
    AA[2:4, 3, :] = -1
    AA[0::2, 0, :] = dxy1[ii, :].T
    AA[1::2, 1, :] = dxy2[jj, :].T

    BB = np.zeros((4, n))
    BB[0, :] = -x1[ii].ravel()
    BB[1, :] = -x2[jj].ravel()
    BB[2, :] = -y1[ii].ravel()
    BB[3, :] = -y2[jj].ravel()

    for i in range(n):
        try:
            T[:, i] = np.linalg.solve(AA[:, :, i], BB[:, i])
        except:
            T[:, i] = np.Inf

    in_range = (T[0, :] >= 0) & (T[1, :] >= 0) & (T[0, :] <= 1) & (T[1, :] <= 1)

    xy0 = T[2:, in_range]
    xy0 = xy0.T

    iout = ii[in_range] + T[0, in_range].T
    jout = jj[in_range] + T[1, in_range].T

    return xy0[:, 0], xy0[:, 1], iout, jout


def cart2pol(x, y):
    """
    Convert Cartesian coordinates to polar coordinates.

    Args:
        x: X-coordinate(s)
        y: Y-coordinate(s)

    Returns:
        tuple: (theta, r) - angle and radius in polar coordinates
    """
    hypot = lambda x, y: np.sqrt(np.abs(x)**2 + np.abs(y)**2)
    th = np.arctan2(y, x)
    r = hypot(x, y)
    return th, r


def pol2cart(th, r):
    """
    Convert polar coordinates to Cartesian coordinates.

    Args:
        th: Angle(s) in radians
        r: Radius/radii

    Returns:
        tuple: (x, y) - Cartesian coordinates
    """
    x = r * np.cos(th)
    y = r * np.sin(th)
    return x, y


def spl2patchSA(datamat):
    """
    Convert spline data to patch representation for short-axis cardiac slices.

    This function processes DENSE MRI analysis data and creates a patch-based
    representation of the cardiac geometry suitable for 3D visualization. It
    divides the myocardium into 126 sectors (18 segments × 7 subsegments) across
    6 transmural layers.

    Args:
        datamat: Dictionary containing DENSE analysis data with keys:
            - 'ROIInfo': Region of interest information with 'RestingContour'
            - 'AnalysisInfo': Analysis parameters including 'PositionA', 'PositionB', 'Clockwise'

    Returns:
        dict: Face-vertex structure with keys:
            - 'vertices': (N, 2) array of vertex coordinates
            - 'faces': (M, 4) array of face vertex indices (1-indexed, MATLAB format)
            - 'sectorid': Sector ID for each face (1-18)
            - 'layerid': Layer ID for each face (1-6, from endocardium to epicardium)
            - 'orientation': Orientation angle for each face (points toward center)

    Notes:
        - Vertices and faces use 1-based indexing (MATLAB convention)
        - 126 sectors = 18 angular segments × 7 radial subsegments
        - 6 transmural layers from endocardium (layer 1) to epicardium (layer 6)
    """
    maxseg = 132  # Maximum number of segments
    Nseg = 18     # Number of angular segments

    # Extract contour and analysis info from DENSE data
    Ccell = datamat['ROIInfo'].RestingContour
    origin = datamat['AnalysisInfo'].PositionA
    posB = datamat['AnalysisInfo'].PositionB
    flag_clockwise = datamat['AnalysisInfo'].Clockwise

    # Total number of theta samples per segment
    Nperseg = int(np.floor(maxseg / Nseg))
    N = int(Nperseg * Nseg)

    # Build full enclosing contour with NaN separators
    C = Ccell.copy()
    for cidx in range(len(C)):
        C[cidx] = np.concatenate([C[cidx], np.nan * np.ones((1, 2))])
    C = np.concatenate([c for c in C])

    # Calculate initial angle from position markers
    theta0 = np.arctan2(posB[1] - origin[1], posB[0] - origin[0])

    # Generate angular range
    if flag_clockwise:
        theta = np.linspace(0, 2*np.pi, N+1).reshape([1, -1])
    else:
        theta = np.linspace(2*np.pi, 0, N+1).reshape([1, -1])

    theta = theta[:, :-1] + theta0

    # Calculate radial range from contour
    tmp, r = cart2pol(C[:, 0] - origin[0], C[:, 1] - origin[1])
    mxrad = np.ceil(max(r))
    rad = np.array([0, 2*mxrad])

    # Create radial spokes from center
    THETA, RAD = np.meshgrid(theta, rad)
    THETA, RAD = THETA.T, RAD.T
    X, Y = pol2cart(THETA, RAD)

    xspoke = X.T + origin[0]
    xspoke = np.concatenate([xspoke, np.nan * np.ones((1, xspoke.shape[1]))])

    yspoke = Y.T + origin[1]
    yspoke = np.concatenate([yspoke, np.nan * np.ones((1, xspoke.shape[1]))])

    # Find intersections with epicardial and endocardial contours
    x_eppt, y_eppt, _, _ = intersections(
        xspoke.flatten(order='F'),
        yspoke.flatten(order='F'),
        Ccell[0][:, 0], Ccell[0][:, 1]
    )
    eppts = np.concatenate((x_eppt[:, None], y_eppt[:, None]), axis=1)

    x_enpt, y_enpt, _, _ = intersections(
        xspoke.flatten(order='F'),
        yspoke.flatten(order='F'),
        Ccell[1][:, 0], Ccell[1][:, 1]
    )
    enpts = np.concatenate((x_enpt[:, None], y_enpt[:, None]), axis=1)

    # Handle potential duplicate points
    if enpts.shape[0] < eppts.shape[0]:
        eppts = eppts[1:, :]

    # Create transmural layers (6 layers from endo to epi)
    Nline = 6
    X = np.nan * np.ones((N, Nline))
    Y = np.nan * np.ones((N, Nline))

    w = np.linspace(0, 1, Nline)
    for k in range(Nline):
        X[:, k] = w[k] * enpts[:, 0] + (1 - w[k]) * eppts[:, 0]
        Y[:, k] = w[k] * enpts[:, 1] + (1 - w[k]) * eppts[:, 1]

    # Flatten to get all vertices
    v = np.concatenate((
        X.flatten(order='F')[:, None],
        Y.flatten(order='F')[:, None]
    ), axis=1)

    # Create 4-point faces (quadrilaterals)
    f = np.zeros(((Nline - 1) * N, 4)).astype(int)
    tmp1 = np.arange(N)[:, None]
    tmp2 = np.append(np.arange(1, N), 0)[:, None]
    tmp = np.hstack((tmp1, tmp2))

    for k in range(Nline - 1):
        rows = k * N + np.arange(N)
        f[rows, :] = np.hstack((tmp, np.fliplr(tmp) + N)) + k * N

    Nface = f.shape[0]

    # Assign sector IDs (1-18, repeated across layers)
    ids = np.repeat(np.arange(Nseg), Nperseg, 0) + 1  # +1 for MATLAB indexing
    ids = np.repeat(ids[:, None], Nline - 1, 1)
    sectorid = ids.flatten(order='F')

    # Assign layer IDs (1-6, from endocardium to epicardium)
    layerid = np.repeat(np.arange(Nline - 1), N) + 1

    # Calculate face centers
    pface = np.nan * np.ones((Nface, 2))
    for k in [0, 1]:
        vk = v[:, k]
        pface[:, k] = np.mean(vk[f], 1)

    # Calculate orientation (pointed towards center)
    ori, rad = cart2pol(origin[0] - pface[:, 0], origin[1] - pface[:, 1])

    # Return face-vertex structure
    fv = {
        'vertices': v,
        'faces': f + 1,  # +1 for MATLAB-style 1-based indexing
        'sectorid': sectorid,
        'layerid': layerid,
        'orientation': ori
    }

    return fv
