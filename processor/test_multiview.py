"""Depth regression for a moving foreground silhouette."""
import numpy as np
from multiview import Fusion


def test_motion_history_does_not_leave_depth_at_old_position():
    fusion = Fusion.__new__(Fusion)
    fusion.history = {}
    fusion.previous_gray = {}
    first = np.ones((80, 100), np.float32)
    first[20:60, 25:40] = 1.2
    second = np.ones_like(first)
    second[20:60, 40:55] = 1.2
    gray = np.full(first.shape, 40, np.uint8)
    gray[first > 1.1] = 180
    next_gray = np.full(first.shape, 40, np.uint8)
    next_gray[second > 1.1] = 180
    fusion.stabilize(0, first, gray)
    result = fusion.stabilize(0, second, next_gray)
    assert np.max(result[25:55, 27:30]) < 1.06
    assert np.median(result[25:55, 43:52]) > 1.10
