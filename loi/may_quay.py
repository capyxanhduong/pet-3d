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
