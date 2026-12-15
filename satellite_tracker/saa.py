"""Optional adapter for the U.S. Space Force Standardized Astrodynamic
Algorithms (SAA) SGP4 library, the propagator the original project used.

The library is not included in this repository. It is a set of compiled
Windows DLLs plus Python ctypes wrappers, distributed under its own license
from https://www.astrodynamicstandards.com/. To use this adapter on Windows:

1. Download the SGP4 public release and unpack it.
2. Pass the folder with the DLLs (``Lib``) as ``lib_dir`` and the folder
   with the stock Python wrappers (``Driver_Examples/Python``) as
   ``wrappers_dir``.

The adapter loads the modules in the order the library requires, keeps one
satellite loaded, and returns geodetic positions through the same
``Propagator`` interface as ``OpenSgp4Propagator``.
"""

from __future__ import annotations

import importlib
import os
import sys
from datetime import datetime, timezone

from .geodesy import wrap_longitude
from .propagator import PropagationError, SatelliteState

_WRAPPER_MODULES = (
    "AstroUtils",
    "DllMainWrapper",
    "EnvConstWrapper",
    "AstroFuncWrapper",
    "TimeFuncWrapper",
    "TleWrapper",
    "Sgp4PropWrapper",
)


class SaaPropagator:
    def __init__(self, lib_dir: str, wrappers_dir: str) -> None:
        if sys.platform != "win32":
            raise OSError("the SAA library ships as Windows DLLs only")
        # The DLLs are built with Intel's OpenMP runtime, which aborts when a
        # second copy is loaded unless this is set.
        os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
        if wrappers_dir not in sys.path:
            sys.path.insert(0, wrappers_dir)
        self._mods = [importlib.import_module(name) for name in _WRAPPER_MODULES]
        self._ctypes = importlib.import_module("ctypes")

        lib_path = os.path.join(lib_dir, "")
        self.dll_main = self._fn("LoadDllMainDll")(lib_path)
        self.env_const = self._fn("LoadEnvConstDll")(lib_path)
        self.astro_func = self._fn("LoadAstroFuncDll")(lib_path)
        self.time_func = self._fn("LoadTimeFuncDll")(lib_path)
        self.tle = self._fn("LoadTleDll")(lib_path)
        self.sgp4 = self._fn("LoadSgp4PropDll")(lib_path)

        ap_ptr = self.dll_main.DllMainInit()
        for init in (self.env_const.EnvInit, self.astro_func.AstroFuncInit,
                     self.time_func.TimeFuncInit, self.tle.TleInit, self.sgp4.Sgp4Init):
            if init(ap_ptr):
                raise PropagationError(f"SAA initialisation failed in {init.__name__}")
        self._sat_key = None

    def _fn(self, name: str):
        for mod in self._mods:
            if hasattr(mod, name):
                return getattr(mod, name)
        raise ImportError(f"{name} not found in the SAA wrappers")

    def set_tle(self, line1: str, line2: str, name: str = "") -> None:
        if self._sat_key is not None:
            self.remove()
        key = self.tle.TleAddSatFrLines(line1.encode(), line2.encode())
        if key < 0:
            raise PropagationError("the SAA library rejected the TLE")
        if self.sgp4.Sgp4InitSat(key):
            raise PropagationError("the SAA library could not initialise the satellite")
        self._sat_key = key
        self.name = name

    def remove(self) -> None:
        if self._sat_key is not None:
            self.tle.TleRemoveSat(self._sat_key)
            self.sgp4.Sgp4RemoveSat(self._sat_key)
            self._sat_key = None

    def propagate(self, time: datetime) -> SatelliteState:
        if self._sat_key is None:
            raise PropagationError("call set_tle() before propagate()")
        if time.tzinfo is not None:
            time = time.astimezone(timezone.utc)
        c = self._ctypes
        seconds = time.second + time.microsecond / 1e6
        ds50_utc = self.time_func.TimeComps2ToUTC(
            time.year, time.month, time.day, time.hour, time.minute, c.c_double(seconds))
        llh = self._fn("CreateCArray")(c.c_double, [3])
        if self.sgp4.Sgp4PropDs50UtcLLH(c.c_longlong(self._sat_key), c.c_double(ds50_utc), llh):
            raise PropagationError("SAA propagation failed")
        return SatelliteState(time.replace(tzinfo=timezone.utc), llh[0], wrap_longitude(llh[1]), llh[2])
