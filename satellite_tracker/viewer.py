"""3D viewer: the Earth and the satellite's predicted position, drawn with
OpenGL through vispy (pip install vispy PyQt5 numpy, or any vispy backend).

Drag with the left mouse button to rotate, use the wheel to zoom. The scene
is Earth-fixed, so the green dot traces the satellite's ground track. The
Earth is drawn as a shaded globe with a 15 deg latitude/longitude grid;
pass ``texture`` with an equirectangular map image for a picture of the
Earth instead (for example NASA's public-domain Blue Marble).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

import numpy as np

from .look_angles import EARTH_RADIUS_KM
from .tracker import Tracker, format_observation


def sphere_mesh(radius: float = 1.0, lats: int = 40, lons: int = 80):
    """Vertices (position, texcoord) and triangle indices of a UV sphere.

    texcoord u runs 0..1 west to east from longitude -180, v runs 0..1
    from the south pole to the north pole, matching an equirectangular map.
    """
    lat = np.linspace(-np.pi / 2, np.pi / 2, lats + 1)
    lon = np.linspace(-np.pi, np.pi, lons + 1)
    lon_g, lat_g = np.meshgrid(lon, lat)
    vtype = [("position", np.float32, 3), ("texcoord", np.float32, 2)]
    v = np.zeros(lon_g.size, dtype=vtype)
    v["position"][:, 0] = (radius * np.cos(lat_g) * np.cos(lon_g)).ravel()
    v["position"][:, 1] = (radius * np.cos(lat_g) * np.sin(lon_g)).ravel()
    v["position"][:, 2] = (radius * np.sin(lat_g)).ravel()
    v["texcoord"][:, 0] = ((lon_g + np.pi) / (2 * np.pi)).ravel()
    v["texcoord"][:, 1] = ((lat_g + np.pi / 2) / np.pi).ravel()

    idx = []
    row = lons + 1
    for i in range(lats):
        for j in range(lons):
            a, b = i * row + j, i * row + j + 1
            c, d = a + row, b + row
            idx += [a, b, d, a, d, c]
    return v, np.array(idx, dtype=np.uint32)


def llh_to_scene(lat_deg: float, lon_deg: float, alt_km: float) -> np.ndarray:
    """Earth-fixed position on the drawing sphere, in km."""
    r = EARTH_RADIUS_KM + alt_km
    lat, lon = np.radians(lat_deg), np.radians(lon_deg)
    return np.array([r * np.cos(lat) * np.cos(lon), r * np.cos(lat) * np.sin(lon), r * np.sin(lat)],
                    dtype=np.float32)


_EARTH_VERT = """
uniform mat4 model; uniform mat4 view; uniform mat4 projection;
attribute vec3 position; attribute vec2 texcoord;
varying vec2 v_texcoord; varying vec3 v_normal;
void main() {
    gl_Position = projection * view * model * vec4(position, 1.0);
    v_texcoord = texcoord; v_normal = normalize(position);
}
"""

_EARTH_FRAG = """
uniform sampler2D texture; uniform float use_texture;
varying vec2 v_texcoord; varying vec3 v_normal;
void main() {
    vec3 base = vec3(0.10, 0.25, 0.55);
    vec2 deg = vec2(v_texcoord.x * 360.0, v_texcoord.y * 180.0);
    vec2 g = abs(fract(deg / 15.0 + 0.5) - 0.5) * 15.0;
    float line = 1.0 - smoothstep(0.0, 0.35, min(g.x, g.y));
    vec3 grid = mix(base, vec3(0.75, 0.85, 1.0), line * 0.6);
    vec3 color = mix(grid, texture2D(texture, v_texcoord).rgb, use_texture);
    float shade = 0.55 + 0.45 * max(dot(v_normal, normalize(vec3(0.4, 0.3, 1.0))), 0.0);
    gl_FragColor = vec4(color * shade, 1.0);
}
"""

_POINT_VERT = """
uniform mat4 model; uniform mat4 view; uniform mat4 projection; uniform float size;
attribute vec3 position;
void main() { gl_Position = projection * view * model * vec4(position, 1.0); gl_PointSize = size; }
"""

_POINT_FRAG = """
uniform vec4 color;
void main() {
    vec2 p = gl_PointCoord - 0.5;
    if (dot(p, p) > 0.25) discard;
    gl_FragColor = color;
}
"""


def run_viewer(tracker: Tracker, start: Optional[datetime] = None, speed: float = 1.0,
               trail_minutes: float = 100.0, texture: Optional[str] = None) -> None:
    """Open a window and animate the satellite from ``start`` (default: now)
    at ``speed`` times real time."""
    from vispy import app, gloo, io
    from vispy.util.transforms import perspective, rotate, translate

    start = start or datetime.now(timezone.utc)
    trail_len = 600
    trail_step = timedelta(minutes=trail_minutes) / trail_len

    class Canvas(app.Canvas):
        def __init__(self) -> None:
            super().__init__(size=(900, 900), title="Satellite tracker", keys="interactive")
            v, idx = sphere_mesh(EARTH_RADIUS_KM)
            self.earth_ibo = gloo.IndexBuffer(idx)
            self.earth = gloo.Program(_EARTH_VERT, _EARTH_FRAG)
            self.earth.bind(gloo.VertexBuffer(v))
            if texture:
                self.earth["texture"] = np.flipud(io.imread(texture))
                self.earth["use_texture"] = 1.0
            else:
                self.earth["texture"] = np.zeros((2, 2, 3), dtype=np.uint8)
                self.earth["use_texture"] = 0.0

            self.sat = gloo.Program(_POINT_VERT, _POINT_FRAG)
            self.sat["color"] = (0.2, 1.0, 0.4, 1.0)
            self.sat["size"] = 12.0
            self.trail = gloo.Program(_POINT_VERT, _POINT_FRAG)
            self.trail["color"] = (1.0, 0.85, 0.3, 0.8)
            self.trail["size"] = 3.0
            self.trail_points: list[np.ndarray] = []
            self._last_trail = start

            self.distance = 4.0 * EARTH_RADIUS_KM
            self.rot_x, self.rot_y = -60.0, 0.0
            self.drag = None
            self.wall_start = None
            self.last_print = None
            self._update_matrices()
            self.on_resize(None)
            gloo.set_state("translucent", depth_test=True, cull_face=False)
            self.timer = app.Timer("auto", self.on_timer, start=True)
            self.show()

        def _update_matrices(self) -> None:
            model = np.dot(rotate(self.rot_y, (0, 0, 1)), rotate(self.rot_x, (1, 0, 0)))
            view = translate((0, 0, -self.distance))
            for prog in (self.earth, self.sat, self.trail):
                prog["model"] = model
                prog["view"] = view

        def on_resize(self, event) -> None:
            gloo.set_viewport(0, 0, *self.physical_size)
            proj = perspective(45.0, self.size[0] / float(self.size[1]), 100.0, 20 * EARTH_RADIUS_KM)
            for prog in (self.earth, self.sat, self.trail):
                prog["projection"] = proj

        def on_timer(self, event) -> None:
            if self.wall_start is None:
                self.wall_start = event.elapsed
            sim_time = start + timedelta(seconds=(event.elapsed - self.wall_start) * speed)
            obs = tracker.observe(sim_time)
            pos = llh_to_scene(obs.latitude_deg, obs.longitude_deg, obs.altitude_km)
            self.sat["position"] = gloo.VertexBuffer(pos.reshape(1, 3))
            if not self.trail_points or sim_time - self._last_trail >= trail_step:
                self.trail_points.append(pos)
                self.trail_points = self.trail_points[-trail_len:]
                self._last_trail = sim_time
                self.trail["position"] = gloo.VertexBuffer(np.array(self.trail_points))
            if self.last_print is None or event.elapsed - self.last_print > 1.0:
                print(format_observation(obs))
                self.last_print = event.elapsed
            self.update()

        def on_draw(self, event) -> None:
            gloo.clear(color=(0.02, 0.02, 0.05, 1.0), depth=True)
            self.earth.draw("triangles", self.earth_ibo)
            if self.trail_points:
                self.trail.draw("points")
            self.sat.draw("points")

        def on_mouse_press(self, event) -> None:
            if event.button == 1:
                self.drag = event.pos

        def on_mouse_release(self, event) -> None:
            self.drag = None

        def on_mouse_move(self, event) -> None:
            if self.drag is not None:
                dx, dy = event.pos[0] - self.drag[0], event.pos[1] - self.drag[1]
                self.drag = event.pos
                self.rot_y += dx * 0.4
                self.rot_x += dy * 0.4
                self._update_matrices()

        def on_mouse_wheel(self, event) -> None:
            self.distance = float(np.clip(self.distance * (0.9 ** event.delta[1]),
                                          1.3 * EARTH_RADIUS_KM, 15 * EARTH_RADIUS_KM))
            self._update_matrices()

    Canvas()
    app.run()
