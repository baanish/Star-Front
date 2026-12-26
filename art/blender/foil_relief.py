"""Relief of insulation foil, found by letting a slack sheet settle on its backing.

The sheet starts slightly larger than the panel it covers and is held at its fasteners, so it buckles into the
long darts, flats and sharp creases of a real blanket. The result is a height field in metres, periodic in
neither direction. Plain numpy, so it runs with or without Blender.
"""
import numpy as np


def _settle(points, rest, bend, spans, hold, ceiling, steps):
    """Move grid points until neighbours are back at their rest distances, between the backing and the ceiling."""
    links = [((0, 1), 1.0, 1.0), ((1, 0), 1.0, 1.0), ((1, 1), 2 ** .5, .5), ((1, -1), 2 ** .5, .5),
             *[(way, float(span), bend) for span in spans for way in ((0, span), (span, 0))]]
    height, width = points.shape[:2]
    for _ in range(steps):
        for (dr, dc), span, stiffness in links:
            for phase in (0, 1):
                along_rows = dr != 0
                stride = dr if along_rows else dc
                index = np.arange((height - dr) if along_rows else (width - abs(dc)))
                index = index[(index // stride) % 2 == phase]
                if along_rows:
                    low, high = max(0, -dc), width - max(0, dc)
                    a = points[index, low:high]
                    b = points[index + dr, low + dc:high + dc]
                else:
                    a, b = points[:, index], points[:, index + dc]
                delta = b - a
                length = np.sqrt((delta * delta).sum(-1, keepdims=True)) + 1e-9
                error = length - span * rest
                if span >= 2:  # these only push apart, which is what makes the sheet stiff
                    error = np.minimum(error, 0)
                move = delta / length * error * .5 * stiffness
                if along_rows:
                    points[index, low:high] = a + move
                    points[index + dr, low + dc:high + dc] = b - move
                else:
                    points[:, index] = a + move
                    points[:, index + dc] = b - move
        np.clip(points[..., 2], 0, ceiling, out=points[..., 2])
        for rows, cols, place in hold:
            points[rows, cols] = place
    return points


def _grow(points, shape):
    """Resample a grid of points to a finer one."""
    for axis, count in enumerate(shape):
        old = points.shape[axis]
        at = np.linspace(0, old - 1, count)
        low = np.minimum(at.astype(int), old - 2)
        part = (at - low).reshape([-1 if i == axis else 1 for i in range(3)])
        points = np.take(points, low, axis) * (1 - part) + np.take(points, low + 1, axis) * part
    return points.astype(np.float32)


def settle_foil(size, resolution, slack, ceiling, fasteners=(), seed=1, bend=.4, spans=(2,), edges="held",
                steps=(500, 400, 260, 120), skew=.6, rough=.15):
    """Height field, rows by columns, of a foil sheet of `size` metres (width, height) with `resolution` columns.

    slack: how much larger the sheet is than its panel. ceiling: how far it can stand off, in metres.
    spans: how many grid steps, at the finest level, the sheet stays stiff over; long spans give broad folds.
    edges: "held" fixes the border, "down" only keeps it on the backing. rough: noise added at each finer level.
    fasteners: points in 0..1 across and up. skew: how far each fastener drags the sheet off its place, as a share
    of the slack, which is what pulls darts across the sheet."""
    rng = np.random.default_rng(seed)
    width, height = size
    levels = len(steps)
    points = None
    pins = []
    for u, v in fasteners:
        drag = rng.normal(0, skew * slack * min(size), 2)
        pins.append((u, v, drag))
    for level in range(levels):
        columns = max(12, resolution >> (levels - 1 - level))
        rows = max(8, int(round(columns * height / width)))
        spacing = width / (columns - 1)
        if points is None:
            u, v = np.meshgrid(np.linspace(0, width, columns), np.linspace(0, height, rows))
            points = np.stack([u, v, rng.random(u.shape) * ceiling], -1).astype(np.float32)
        else:
            points = _grow(points, (rows, columns))
            points[..., 2] += (rng.random(points.shape[:2]) * spacing * rough).astype(np.float32)
        hold = []
        if edges == "held":
            u = np.linspace(0, width, columns, dtype=np.float32)
            v = np.linspace(0, height, rows, dtype=np.float32)
            flat = lambda x, y: np.stack(np.broadcast_arrays(x, y, np.float32(0)), -1)
            hold += [(0, slice(None), flat(u, np.float32(0))), (rows - 1, slice(None), flat(u, np.float32(height))),
                     (slice(None), 0, flat(np.float32(0), v)), (slice(None), columns - 1, flat(np.float32(width), v))]
        for u, v, drag in pins:
            row, column = int(round(v * (rows - 1))), int(round(u * (columns - 1)))
            hold.append((row, column, np.array([u * width + drag[0], v * height + drag[1], 0], np.float32)))
        reach = [max(2, span >> (levels - 1 - level)) for span in spans]
        _settle(points, spacing * (1 + slack), bend, sorted(set(reach)), hold, ceiling, steps[level])
        if edges == "down":
            across, up = np.arange(columns), np.arange(rows)[:, None]
            border = np.minimum(np.minimum(across, across[::-1]), np.minimum(up, up[::-1])) * spacing
            points[..., 2] *= np.clip(border / (.03 * min(size)), 0, 1) ** .5
    return points[..., 2]


def slopes(height, size):
    """Surface normals of a height field, x right and y up."""
    dx = size[0] / (height.shape[1] - 1)
    dy = size[1] / (height.shape[0] - 1)
    gy, gx = np.gradient(height, dy, dx)
    normal = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    return normal / np.linalg.norm(normal, axis=-1, keepdims=True)
