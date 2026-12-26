"""Draw the weapon sprites from the missile meshes. Run with numpy, opencv-python and pillow."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import asat_missile as mjolnir
import lofting_missile as bifrost


def draw(model, joints, filename):
    sample = 4
    scale = 476 * sample / model.LENGTH
    canvas = np.zeros((256 * sample, 512 * sample), np.uint8)

    def project(station, height):
        return np.rint([496 * sample - station * scale, 128 * sample - height * scale]).astype(np.int32)

    for station in joints:
        radius = model.body_radius(station)
        cv2.line(canvas, project(station, radius), project(station, -radius), 255, 2 * sample)

    for name, shape, _ in model.shapes():
        if name.startswith(("aft_end", "fin_hub", "fin_bolts", "fin_shaft", "lug_boss")):
            continue
        _, heights, stations = np.array(shape.vertices).T
        points = project(stations, heights).T
        mask = np.zeros_like(canvas)
        for face in shape.faces:
            cv2.fillConvexPoly(mask, points[list(face)], 255)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if name.startswith(("fin_", "raceway", "cover")):
            cv2.drawContours(canvas, contours, -1, 0, cv2.FILLED)
        for contour in contours:
            cv2.polylines(canvas, [cv2.approxPolyDP(contour, 2, True)], True, 255, 2 * sample)

    output = Path(__file__).resolve().parents[1] / "icons"
    output.mkdir(exist_ok=True)
    Image.fromarray(canvas).resize((512, 256), Image.Resampling.LANCZOS).convert("RGB").save(output / filename)


draw(bifrost, [bifrost.RADOME, bifrost.GUIDANCE, bifrost.CONTROL], "AAM-44.png")
draw(mjolnir, [mjolnir.SHROUD, mjolnir.GUIDANCE, *mjolnir.SWELL, mjolnir.CONTROL], "ASM-9A.png")
