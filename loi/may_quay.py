"""Orbit camera. A pose is (target, azimuth_deg, elevation_deg, distance); +azimuth = from the right."""
import math

import bpy
from bpy_extras import anim_utils
from mathutils import Vector

from .canh_co_ban import key


class CameraRig:
    def __init__(self, scene, lens=45, shift_y=-0.05):
        self.scene = scene
        self.target = bpy.data.objects.new("cam_target", None)
        scene.collection.objects.link(self.target)
        data = bpy.data.cameras.new("cam")
        data.lens = lens
        data.shift_y = shift_y      # lifts the subject into the 9:16 safe band
        data.dof.use_dof = False
        self.cam = bpy.data.objects.new("cam", data)
        scene.collection.objects.link(self.cam)
        scene.camera = self.cam
        self.cam["role"] = "camera"
        track = self.cam.constraints.new("TRACK_TO")
        track.target = self.target
        track.track_axis, track.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
        scene["cut_frames"] = []
        self.pose = None
        self.last = scene.frame_start

    def _key(self, frame, pose):
        target, az, el, dist = pose
        a, e = math.radians(az), math.radians(el)
        offset = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
        key(self.target, "location", frame, Vector(target))
        key(self.cam, "location", frame, Vector(target) + offset)

    def set(self, frame, target, azimuth, elevation, distance):
        """Opening pose."""
        self.pose = (Vector(target), azimuth, elevation, distance)
        self._key(frame, self.pose)
        self.last = frame

    def move_smooth(self, start, end, target, azimuth, elevation, distance):
        """Hold the current pose until `start`, then ease along the orbit to the new pose at `end`."""
        if self.pose is None or start < self.last:
            raise ValueError("call set() first and keep moves in time order")
        t0, a0, e0, d0 = self.pose
        new = (Vector(target), azimuth, elevation, distance)
        for f in range(start, end + 1):
            u = (f - start) / (end - start)
            s = u * u * (3 - 2 * u)
            self._key(f, (t0.lerp(new[0], s), a0 + (azimuth - a0) * s, e0 + (elevation - e0) * s,
                          d0 + (distance - d0) * s))
        self.pose, self.last = new, end

    def move_to(self, frame, target, azimuth, elevation, distance):
        """One-take default: ease from the previous key so the pose is reached at `frame`."""
        self.move_smooth(self.last, frame, target, azimuth, elevation, distance)

    def cut_to(self, frame, target, azimuth, elevation, distance):
        """Hard cut: the previous pose holds through frame-1. Only for time / POV / section jumps."""
        if self.pose is None or frame <= self.last:
            raise ValueError("a cut must come after the previous key")
        self._key(frame - 1, self.pose)
        self.pose = (Vector(target), azimuth, elevation, distance)
        self._key(frame, self.pose)
        self.last = frame
        self.scene["cut_frames"] = [*self.scene["cut_frames"], frame]
        for obj in (self.target, self.cam):
            anim = obj.animation_data
            bag = anim_utils.action_get_channelbag_for_slot(anim.action, anim.action_slot)
            for curve in bag.fcurves:
                for k in curve.keyframe_points:
                    if round(k.co.x) == frame - 1:
                        k.interpolation = "CONSTANT"
                    elif round(k.co.x) == frame:
                        k.handle_left_type = k.handle_right_type = "VECTOR"
                curve.update()


# ---- pose presets. Each returns (target, azimuth, elevation, distance): rig.set(1, *goc_toan_canh(b)),
# rig.move_to(f, *goc_cheo(b)) or rig.cut_to(f, *goc_tu_tren(b)). Lens 45 mm, 9:16.

def _centre(bounds, height, dx=0.0, y=None):
    return Vector((bounds.center[0] + dx, bounds.center[1] if y is None else y, bounds.base_z + height))


def goc_toan_canh(bounds):
    """Dead front: the whole tank plus the wall above it."""
    width, _, height = bounds.outer_size
    return (_centre(bounds, height * 0.5), 0, 16, width * 10 / 3)


def goc_cheo(bounds, ben="phai", gan=False):
    """3/4 view hugging the right ("phai") or left ("trai") wall, for climbing and scratching."""
    if ben not in ("phai", "trai"):
        raise ValueError("ben must be 'phai' or 'trai'")
    side = 1 if ben == "phai" else -1
    width, _, height = bounds.outer_size
    target = _centre(bounds, height * 0.55, dx=side * width * (0.38 if gan else 0.28))
    return (target, side * 32, 14, width * (1.6 if gan else 2.1))


def goc_can_mat_cat(bounds, x=0.0, z_le=0.0):
    """Eye level just outside the front pane: eating, drinking, digging, water line.

    x: offset from the tank centre along the glass; z_le: extra height of the aim point.
    """
    target = Vector((bounds.center[0] + x, bounds.inner_y[0] + 0.10, bounds.floor_z + 0.07 + z_le))
    distance = bounds.outer_size[0] * 1.4
    return (target, 0, math.degrees(math.asin(0.1535 / distance)), distance)     # lens 15 cm above the aim


def goc_tu_tren(bounds, x=0.0):
    """High angle into the tank: back / shell, substrate, water level."""
    target = Vector((bounds.center[0] + x, bounds.center[1], bounds.floor_z))
    return (target, 0, 80, bounds.outer_size[0] * 2.6)


def goc_can_thu(vi_tri_thu, co_thu, azimuth=0, elevation=12, ty_le_ngang=0.40, lens=45):
    """Close on the animal: its length `co_thu` fills `ty_le_ngang` of the 9:16 width, whatever the tank size."""
    wide_per_metre = 36 * 9 / 16 / lens        # picture width / distance (36 mm sensor, portrait)
    distance = max(co_thu / (ty_le_ngang * wide_per_metre), 0.16)
    return (Vector(vi_tri_thu), azimuth, elevation, distance)


def goc_nhin_thu(vi_tri_mat, nhin_ve, tu_frame=None, den_frame=None):
    """POV: the lens sits at the animal's eye and looks at `nhin_ve`.

    Put the eye on the head itself: the 10 cm near clip then removes the whole head. Placed next to
    the body instead, the clip slices into it and shows the inside of the ink outline.

    With tu_frame and den_frame the range is recorded in scene["pov_frames"], where tools skip the
    head safe-zone check. Use it with cut_to(): easing into a POV would fly through the head.
    """
    eye, target = Vector(vi_tri_mat), Vector(nhin_ve)
    offset = eye - target
    if offset.length < 0.11:
        raise ValueError("nhin_ve must be at least 11 cm from the eye (the lens clips closer than 10 cm)")
    if (tu_frame is None) != (den_frame is None):
        raise ValueError("give both tu_frame and den_frame, or neither")
    if tu_frame is not None:
        if den_frame < tu_frame:
            raise ValueError("den_frame is before tu_frame")
        scene = bpy.context.scene
        scene["pov_frames"] = [*scene.get("pov_frames", []), tu_frame, den_frame]
    azimuth = math.degrees(math.atan2(offset.x, -offset.y))
    elevation = math.degrees(math.asin(offset.z / offset.length))
    return (target, azimuth, elevation, offset.length)
