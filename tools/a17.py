"""Emulate Cengel Table A-17 (ideal-gas properties of air) and the A-2a constants.

h(T) and s°(T) integrate CoolProp's ideal-gas cp of air, anchored to the table's 300 K row
(h = 300.19 kJ/kg, s° = 1.70203 kJ/kg·K, Pr = 1.3860). Checked row by row against the printed table
(Nov 30, 2026): h and u within 0.1%, Pr and vr within 0.15%, except the four misprinted cells listed at MISPRINT.
"""
import math
from functools import lru_cache
import CoolProp.CoolProp as CP
from scipy.integrate import quad

R_AIR = 0.287
GRID = list(range(200, 281, 10)) + [285, 290, 295, 298, 300, 305, 310, 315, 320, 325, 330] + \
       list(range(340, 761, 10)) + list(range(780, 1701, 20)) + list(range(1750, 2201, 50))

def _cp(T): return CP.PropsSI("Cp0mass", "T", T, "P", 101325, "Air") / 1e3

@lru_cache(None)
def h_true(T): return 300.19 + quad(_cp, 300, T)[0]
@lru_cache(None)
def s0_true(T): return 1.70203 + quad(lambda t: _cp(t) / t, 300, T)[0]
def Pr_true(T): return 1.3860 * math.exp((s0_true(T) - 1.70203) / R_AIR)
def u_true(T): return h_true(T) - R_AIR * T
def vr_true(T):
    # vr ∝ T/Pr, anchored so vr(300) = 621.2
    return 621.2 * (T / 300) / (Pr_true(T) / 1.3860)

def _sig(x, n):
    d = n - 1 - int(math.floor(math.log10(abs(x))))
    return round(x, d)

@lru_cache(None)
def _raw(T):
    """One row of A-17, computed (the smooth table)."""
    return dict(T=T, h=round(h_true(T), 2 if T <= 1700 else 1), u=round(u_true(T), 2 if T <= 1700 else 1),
                s=round(s0_true(T), 5), Pr=_sig(Pr_true(T), 4 if Pr_true(T) >= 2 else 5), vr=_sig(vr_true(T), 4))

# Four cells of the printed Table A-17 (checked in the 5th and 8th editions; Nov 30, 2026) break the
# table's own pattern, so a student reading the book correctly gets a different number than this smooth table:
#   550 K   h  = 555.74  (smooth 554.80)        630 K   Pr = 19.84  (smooth 19.49)
#   1040 K  vr = 23.29   (smooth 22.36)         1800 K  vr = 3.994  (smooth 3.941)
# No problem on the site may rest on one of these cells. Every row handed out below notes in TOUCHED when a
# value that depends on such a cell is read, and the build loops swap those versions out (clear_of_misprints).
MISPRINT = {550: ("h",), 630: ("Pr",), 1040: ("vr",), 1800: ("vr",)}
TOUCHED = set()

class Row(dict):
    """A table row, or one interpolated between two rows, that notes when a misprint-dependent value is read."""
    def __init__(self, d, bad=()):
        super().__init__(d); self.bad = frozenset(bad)
    def __getitem__(self, k):
        if k in self.bad: TOUCHED.add(k)
        return dict.__getitem__(self, k)
    def get(self, k, default=None):
        if k in self.bad: TOUCHED.add(k)
        return dict.get(self, k, default)

def _bad(*Ts): return {k for T in Ts for k in MISPRINT.get(T, ())}

def row(T):
    """One printed row of A-17."""
    return Row(_raw(T), _bad(T))

def _bracket(key, val):
    for a, b in zip(GRID, GRID[1:]):
        ra, rb = _raw(a), _raw(b)
        if (val - ra[key]) * (val - rb[key]) <= 0 and ra[key] != rb[key]:
            return ra, rb
    raise ValueError((key, val))

def bracket(key, val):
    ra, rb = _bracket(key, val)
    if key in _bad(ra["T"], rb["T"]): TOUCHED.add(key)      # the lookup itself runs through a misprinted cell
    return row(ra["T"]), row(rb["T"])

def _between(ra, rb, f, key=None):
    bad = _bad(ra["T"], rb["T"])
    if key in bad:                                           # every value found this way depends on the cell
        TOUCHED.add(key); bad = {"T", "h", "u", "s", "Pr", "vr"}
    return Row({k: ra[k] + f * (rb[k] - ra[k]) for k in ("T", "h", "u", "s", "Pr", "vr")}, bad)

def at_T(T):
    """Property row at T, interpolated if T is between rows."""
    if T in GRID: return row(T), None
    ra, rb = _bracket("T", T)
    f = (T - ra["T"]) / (rb["T"] - ra["T"])
    return _between(ra, rb, f), (row(ra["T"]), row(rb["T"]))

def by(key, val):
    """Interpolate the row where `key` equals val (e.g. Pr, h, vr). Returns (dict, (ra, rb), fraction)."""
    ra, rb = _bracket(key, val)
    f = (val - ra[key]) / (rb[key] - ra[key])
    return _between(ra, rb, f, key), (row(ra["T"]), row(rb["T"])), f

def clear_of_misprints(vs, nvar):
    """vs: the accepted versions in draw order, each tagged v["_mis"] (True if it read a misprint-dependent value).
    Returns the first nvar, with each tagged one replaced by the next untagged later draw, so every other
    version stays exactly as it was."""
    spare = [v for v in vs[nvar:] if not v["_mis"]]
    out = [v if not v["_mis"] else spare.pop(0) for v in vs[:nvar]]
    for v in out: del v["_mis"]
    return out

# Table A-2a (300 K) and A-1 values as printed in Cengel
GAS = {
    "air":    dict(name="air", R=0.2870, cp=1.005, cv=0.718, k=1.4, M=28.97),
    "helium": dict(name="helium", R=2.0769, cp=5.1926, cv=3.1156, k=1.667, M=4.003),
    "argon":  dict(name="argon", R=0.2081, cp=0.5203, cv=0.3122, k=1.667, M=39.948),
    "neon":   dict(name="neon", R=0.4119, cp=1.0299, cv=0.6179, k=1.667, M=20.183),
}
