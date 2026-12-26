"""Six review stills of the two-room house -> bo_nho_dem/duyet_hai_phong.jpg (G1..G6).

blender -b --factory-startup --python-exit-code 1 --python canh_test/duyet_hai_phong.py
The scene is saved as bo_nho_dem/duyet_hai_phong.blend. Measures the promised gaps before rendering.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from loi import boi_canh_hai_phong as nha  # noqa: E402
from loi.boi_canh_hai_phong import animate_lighting, build_hai_phong  # noqa: E402
from loi.canh_co_ban import init_scene, save_blend  # noqa: E402
from loi.may_quay import CameraRig  # noqa: E402
from loi.vien_muc import co_net, net_toi_thieu  # noqa: E402

OUT = ROOT / "bo_nho_dem" / "duyet_hai_phong"
W, H = 360, 640
# frame, (target, azimuth, elevation, distance)
GOC = {"G1": (1, ((0.0, 0.15, 1.00), 0, 16, 11.4)), "G2": (20, ((-1.12, 0.84, 0.25), 15, 76, 3.5)), "G3": (30, ((-0.10, -0.02, 0.17), -50, 9, 2.1)),
       "G4": (60, ((0.02, 0.00, 0.78), -40, 13, 4.6)), "G5": (30, ((1.27, 0.30, 0.36), -13, 9, 4.7)), "G6": (110, ((0.0, 0.15, 1.00), 8, 24, 11.9))}


def bien(ob, loc=lambda name: True):
    """World bounding box of a family of objects (without outlines and contact shadows)."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [np.array([part.evaluated_get(dg).matrix_world @ v.co for v in part.data.vertices])
           for part in (ob, *ob.children_recursive) if part.type == "MESH" and not part.name.startswith("bong_") and loc(part.name)]
    pts = np.concatenate(pts)
    return pts.min(0), pts.max(0)


def do_khoang_ho(phong):
    """The gaps the cats need, measured on the finished meshes."""
    bpy.context.view_layer.update()
    lo, hi = bien(phong.sofa)
    khe_sofa = nha.Y1 - hi[1]
    khe_trai = lo[0] - nha.X0
    khe_cua = bien(phong.cua.root)[0][2]
    gam = bien(phong.giuong, lambda n: n.startswith(("vat_giuong", "dem_", "chan_dap", "mep_")))[0][2]
    print(f"DO: behind sofa {khe_sofa:.3f} m, left of sofa {khe_trai:.3f} m, under door {khe_cua:.3f} m, under bed {gam:.3f} m")
    assert abs(khe_sofa - 0.28) < 0.006 and khe_trai > 0.28 and abs(khe_cua - 0.025) < 0.001 and abs(gam - 0.28) < 0.003
    # nothing on the floor stands in the way of the swinging leaf
    hinge = np.array(phong.cua.root.location)[:2]
    for ten, ob in (*phong.bat.items(), ("hop", phong.hop_carton), ("khay2", phong.khay_cat[1]), ("giuong", phong.giuong)):
        for part in ob.children_recursive:
            if part.type != "MESH" or part.name.startswith("bong_"):
                continue
            v = np.array([part.matrix_world @ q.co for q in part.data.vertices])
            rel = v[:, :2] - hinge
            ang = np.degrees(np.arctan2(rel[:, 0], -rel[:, 1]))           # 0 = shut, 90 = straight into the bedroom
            hit = (np.hypot(*rel.T) < phong.cua.rong + 0.004) & (ang > 0) & (ang < 87) & (v[:, 2] > nha.KHE_CUA)
            assert not hit.any(), f"the door hits {ten} ({part.name})"


def kiem_vat_lieu(scene):
    for o in scene.objects:
        if o.type == "MESH":
            assert len(o.data.materials) and all(o.data.materials), f"{o.name}: no material"
            assert co_net(o), f"{o.name}: outline state unclear"


def main():
    scene = init_scene(120)
    sun, bg, phong = build_hai_phong(scene, "gach" if "gach" in sys.argv else "go")
    do_khoang_ho(phong)
    kiem_vat_lieu(scene)
    phong.cua.mo(40, 0)
    phong.cua.mo(50, 85)
    phong.lap(phong.khung_chan, 52, "thay_the")
    phong.thao(phong.khung_chan, 70)
    phong.lap(phong.khay_cat[2], 95, "thay_the")
    animate_lighting(sun, bg, 92, 100, "dusk")
    phong.luu(scene)

    rig = CameraRig(scene)
    seen = {}
    for name, (frame, pose) in sorted(GOC.items(), key=lambda g: g[1][0]):
        seen[name] = frame if frame not in seen.values() else frame + 1     # two views of the same moment
        (rig.set if frame == 1 else rig.cut_to)(seen[name], *pose)
    print("NHA:", len(scene.objects), "objects,", sum(len(o.data.polygons) for o in scene.objects if o.type == "MESH"), "faces")
    save_blend(ROOT / "bo_nho_dem" / "duyet_hai_phong.blend")

    shutil.rmtree(OUT, ignore_errors=True)
    r = scene.render
    r.resolution_x, r.resolution_y, scene.eevee.taa_render_samples = W, H, 24
    net_toi_thieu(scene)
    r.image_settings.media_type, r.image_settings.file_format = "IMAGE", "PNG"
    for name in GOC:
        scene.frame_set(seen[name])
        r.filepath = str(OUT / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    # Blender's own Python has no Pillow: ffmpeg writes the labels and joins the row
    files = [str(OUT / f"{n}.png") for n in GOC]
    font = "C\\:/Windows/Fonts/arialbd.ttf"
    graph = ";".join(f"[{i}:v]pad={W + 8}:{H + 48}:4:44:color=0x22201C,drawtext=fontfile='{font}':text='{n}':x=12:y=8:fontsize=28:fontcolor=white[v{i}]" for i, n in enumerate(GOC))
    graph += ";" + "".join(f"[v{i}]" for i in range(len(files))) + f"hstack=inputs={len(files)}[v]"
    sheet = ROOT / "bo_nho_dem" / "duyet_hai_phong.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *(x for f in files for x in ("-i", f)), "-filter_complex", graph, "-map", "[v]", "-frames:v", "1", "-q:v", "2", str(sheet)], check=True)
    print("DUYET HAI PHONG:", sheet)


if __name__ == "__main__":
    main()
