"""Small ceramic water bowl. The returned root carries the water; its origin is the middle of the bowl."""
from loi.hinh_khoi import disc
from loi.vat_lieu_toon import toon

RADIUS, HEIGHT = 0.07, 0.042


def build_water_bowl(x, y, floor_z, name="water_bowl"):
    bowl = disc(name, RADIUS * 0.82, HEIGHT, (x, y, floor_z + HEIGHT / 2 + 0.004), toon("#5B8FB0"), axis="Z",
                radius_top=RADIUS, thickness=0.004)
    disc(name + "_rim", RADIUS + 0.002, 0.008, (0, 0, HEIGHT / 2), toon("#7FB0CC"), axis="Z", thickness=0.004,
         parent=bowl)
    disc(name + "_water", RADIUS * 0.86, 0.003, (0, 0, HEIGHT / 2 + 0.0045), toon("#BFE6EE"), axis="Z",
         outline=False, parent=bowl)
    return bowl
