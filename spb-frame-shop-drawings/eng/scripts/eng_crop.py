"""Timbers cut down to the neighbourhood of a joint, as closed solids (manifold booleans), so a detail can draw
them with hidden lines and clean cut ends."""
import numpy as np
import trimesh

def box_mesh(lo, hi, R=None):
    """an axis-aligned box in a frame R (rows = axes), or in world axes"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    b = trimesh.creation.box(extents=hi - lo)
    b.apply_translation((lo + hi) / 2)
    if R is not None:
        T = np.eye(4); T[:3, :3] = np.asarray(R).T
        b.apply_transform(T)
    return b

def crop(v, f, lo, hi, R=None):
    """the part of a solid inside a box; (v, f) or None"""
    m = trimesh.Trimesh(v, f, process=True)
    b = box_mesh(lo, hi, R)
    try:
        r = trimesh.boolean.intersection([m, b], engine='manifold')
    except Exception:
        return None
    if r is None or len(r.faces) == 0: return None
    return np.asarray(r.vertices), np.asarray(r.faces)

def cylinder(c, axis, length, dia, sections=24):
    a = np.asarray(axis, float); a /= np.linalg.norm(a)
    cyl = trimesh.creation.cylinder(radius=dia / 2, height=length, sections=sections)
    z = np.array([0, 0, 1.0])
    T = trimesh.geometry.align_vectors(z, a)
    cyl.apply_transform(T); cyl.apply_translation(c)
    return np.asarray(cyl.vertices), np.asarray(cyl.faces)
