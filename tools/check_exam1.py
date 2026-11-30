"""Independent re-solve of every Exam 1 guided-problem version (T1-T13), straight from the problem
text. Water properties come from the equation of state (CoolProp, IAPWS-95), not from the page.
Usage: python3 check_exam1.py ../index.html      (or a BANK.json extracted from it)
Flags any answer more than 70% of its tolerance away from the re-solved value."""
import json, math, re, sys
import CoolProp.CoolProp as CP

def load(path):
    s = open(path, encoding="utf-8").read()
    if path.endswith(".json"): return json.loads(s)
    m = re.search(r"<script>const BANK = ", s)
    return json.JSONDecoder().raw_decode(s, m.end())[0]

def w(o, *a): return CP.PropsSI(o, *a, "Water")
num = lambda x: float(x.replace(",", ""))
def grab(pat, s):
    m = re.search(pat, s)
    if not m: raise ValueError("no match: " + pat + " in " + s[:120])
    return [num(x) for x in m.groups()]
g = 9.81
# Table A-1 (R) and A-2a (cv at 300 K), kJ/kg.K
GAS = {"air": (0.287, 0.718), "argon": (0.2081, 0.3122), "helium": (2.0769, 3.1156), "nitrogen": (0.2968, 0.743),
       "oxygen": (0.2598, 0.658), "carbon dioxide": (0.1889, 0.657), "methane": (0.5182, 1.7354),
       "hydrogen": (4.124, 10.183), "neon": (0.4119, 0.6179)}
def gas_in(s):
    for k in sorted(GAS, key=len, reverse=True):
        if re.search(r"\b" + k + r"\b", s): return k
    raise ValueError("gas? " + s[:100])

def solve(tid, s):
    if tid == "T1":
        rhoHg, = grab(r"Mercury \(ρ = (\d[\d,]*(?:\.\d+)?) kg/m³\)", s); sg, = grab(r"oil \(SG = (\d[\d,]*(?:\.\d+)?)\)", s)
        hHg, = grab(r"stands (\d[\d,]*(?:\.\d+)?) cm higher", s); hoil, = grab(r"oil column is (\d[\d,]*(?:\.\d+)?) cm", s)
        hbar, = grab(r"barometer nearby reads (\d[\d,]*(?:\.\d+)?) mmHg", s)
        Patm = rhoHg * g * hbar / 1e6
        P1 = Patm + sg * 1000 * g * hoil / 1e5 + rhoHg * g * hHg / 1e5
        return [Patm, P1, P1 - Patm]
    if tid == "T2":
        P, = grab(r"holds a gas at (\d[\d,]*(?:\.\d+)?) kPa", s); mp, D = grab(r"mass of (\d[\d,]*(?:\.\d+)?) kg and a diameter of (\d[\d,]*(?:\.\d+)?) cm", s)
        A = math.pi / 4 * (D / 100) ** 2; Patm = P - mp * g / A / 1000
        if "double" in s: f = 2
        elif "triple" in s: f = 3
        elif "times its present value" in s: f, = grab(r"to (\d[\d,]*(?:\.\d+)?) times its present value", s)
        else: f = 1 + grab(r"raise the gas pressure by (\d[\d,]*(?:\.\d+)?)%", s)[0] / 100
        return [Patm, (f - 1) * P * 1000 * A / g]
    if tid == "T3":
        Qin, = grab(r"(\d[\d,]*(?:\.\d+)?) kJ of heat is transferred from the stove", s); Qout, = grab(r"(\d[\d,]*(?:\.\d+)?) kJ of heat is lost", s)
        Wp, = grab(r"paddle wheel does (\d[\d,]*(?:\.\d+)?) N·m", s); U1, = grab(r"initial internal energy is (\d[\d,]*(?:\.\d+)?) kJ", s)
        return [U1 + Qin - Qout + Wp / 1000]
    if tid == "T4":
        h, = grab(r"is (\d[\d,]*(?:\.\d+)?) m above", s); V, = grab(r"flow rate is (\d[\d,]*(?:\.\d+)?) L/s", s); eta, = grab(r"efficiency is (\d[\d,]*(?:\.\d+)?)%", s)
        hrs, = grab(r"pump runs (\d[\d,]*(?:\.\d+)?) h", s); c, = grab(r"\$(\d[\d,]*(?:\.\d+)?)/kWh", s)
        Wm = 1000 * g * V / 1000 * h / 1000; We = Wm / (eta / 100)
        return [Wm, We, We * hrs, We * hrs * c]
    if tid == "T6":
        V, = grab(r"A (\d[\d,]*(?:\.\d+)?) m³ rigid tank", s); P, = grab(r"water at (\d[\d,]*(?:\.\d+)?) kPa", s); pct, = grab(r"occupies (\d[\d,]*(?:\.\d+)?)% of the tank", s)
        P *= 1e3; vf = 1 / w("D", "P", P, "Q", 0); vg = 1 / w("D", "P", P, "Q", 1)
        uf = w("U", "P", P, "Q", 0) / 1e3; ug = w("U", "P", P, "Q", 1) / 1e3
        mf = V * pct / 100 / vf; mg = V * (1 - pct / 100) / vg
        return [mf + mg, mg / (mf + mg), mf * uf + mg * ug]
    if tid == "T7":
        R = GAS[gas_in(s)][0]; V, T1 = grab(r"A (\d[\d,]*(?:\.\d+)?) m³ tank contains [a-z ]+ at (\d[\d,]*(?:\.\d+)?) °C", s); T2, = grab(r"temperature is (\d[\d,]*(?:\.\d+)?) °C", s)
        if "gage on the tank reads" in s:
            Pg1, Patm = grab(r"reads (\d[\d,]*(?:\.\d+)?) kPa, and atmospheric pressure is (\d[\d,]*(?:\.\d+)?) kPa", s); Pg2, = grab(r"until the gage reads (\d[\d,]*(?:\.\d+)?) kPa", s)
            P1, P2 = Pg1 + Patm, Pg2 + Patm
        else:
            P1, = grab(r"The pressure is (\d[\d,]*(?:\.\d+)?) kPa", s); P2, = grab(r"dropped to (\d[\d,]*(?:\.\d+)?) kPa", s)
        m1 = P1 * V / (R * (T1 + 273.15)); m2 = P2 * V / (R * (T2 + 273.15))
        return [m1, m1 - m2, 100 * (m1 - m2) / m1]
    if tid == "T8":
        P, T = grab(r"at (\d[\d,]*(?:\.\d+)?) MPa and (\d[\d,]*(?:\.\d+)?) °C", s)
        vi = 0.4615 * (T + 273.15) / (P * 1000); vt = 1 / w("D", "P", P * 1e6, "T", T + 273.15)
        return [vi, vt, 100 * (vi - vt) / vt, vt / vi]
    if tid == "T9":
        VL, P = grab(r"contains (\d[\d,]*(?:\.\d+)?) L of saturated liquid water at a constant pressure of (\d[\d,]*(?:\.\d+)?) kPa", s)
        I, tmin = grab(r"current of (\d[\d,]*(?:\.\d+)?) A flows for (\d[\d,]*(?:\.\d+)?) min", s); pct, = grab(r"(\d[\d,]*(?:\.\d+)?)% of the liquid", s)
        Wp, = grab(r"paddle wheel does (\d[\d,]*(?:\.\d+)?) kJ", s)
        P *= 1e3; vf = 1 / w("D", "P", P, "Q", 0); hfg = (w("H", "P", P, "Q", 1) - w("H", "P", P, "Q", 0)) / 1e3
        m = VL / 1000 / vf; We = m * pct / 100 * hfg - Wp
        return [m, We, We * 1000 / (I * tmin * 60)]
    if tid == "T10":
        V, P1, x1 = grab(r"A (\d[\d,]*(?:\.\d+)?) m³ rigid tank contains water at (\d[\d,]*(?:\.\d+)?) kPa with a quality of (\d[\d,]*(?:\.\d+)?)", s)
        P2, = grab(r"until the pressure reaches (\d[\d,]*(?:\.\d+)?) kPa", s)
        v1 = 1 / w("D", "P", P1 * 1e3, "Q", x1); u1 = w("U", "P", P1 * 1e3, "Q", x1) / 1e3
        u2 = w("U", "P", P2 * 1e3, "D", 1 / v1) / 1e3; x2 = w("Q", "P", P2 * 1e3, "D", 1 / v1)
        assert 0 < x2 < 1, ("T10 final state not a mixture", x2)
        m = V / v1; return [m, x2, m * (u2 - u1)]
    if tid == "T11":
        R, cv = GAS[gas_in(s)]; m, P1, T1 = grab(r"contains (\d[\d,]*(?:\.\d+)?) kg of [a-z ]+ at (\d[\d,]*(?:\.\d+)?) kPa and (\d[\d,]*(?:\.\d+)?) °C", s)
        n, = grab(r"with n = (\d[\d,]*(?:\.\d+)?)", s); P2, = grab(r"until the pressure reaches (\d[\d,]*(?:\.\d+)?) kPa", s)
        T1 += 273.15; T2 = T1 * (P2 / P1) ** ((n - 1) / n); Wb = m * R * (T2 - T1) / (n - 1)
        return [T2, Wb, Wb - m * cv * (T2 - T1)]
    if tid == "T12":
        R, cv = GAS[gas_in(s)]; A, V1, P1, T1 = grab(r"area (\d[\d,]*(?:\.\d+)?) m² contains (\d[\d,]*(?:\.\d+)?) m³ of [a-z ]+ at (\d[\d,]*(?:\.\d+)?) kPa and (\d[\d,]*(?:\.\d+)?) °C", s)
        k, = grab(r"spring constant of (\d[\d,]*(?:\.\d+)?) kN/m", s); V2, = grab(r"until its volume reaches (\d[\d,]*(?:\.\d+)?) m³", s)
        T1 += 273.15; P2 = P1 + k * (V2 - V1) / A ** 2; Wb = (P1 + P2) / 2 * (V2 - V1)
        T2 = T1 * P2 * V2 / (P1 * V1); m = P1 * V1 / (R * T1)
        return [P2, Wb, T2, m * cv * (T2 - T1) + Wb]
    if tid == "T13":
        V, = grab(r"holds (\d[\d,]*(?:\.\d+)?) L of water", s); kW, T1, T2 = grab(r"its (\d[\d,]*(?:\.\d+)?) kW element heats the water from (\d[\d,]*(?:\.\d+)?) °C to (\d[\d,]*(?:\.\d+)?) °C", s)
        Ql, = grab(r"while (\d[\d,]*(?:\.\d+)?) kJ of heat is lost", s); days, c = grab(r"once a day for (\d[\d,]*(?:\.\d+)?) days at \$(\d[\d,]*(?:\.\d+)?)/kWh", s)
        E = V * 4.18 * (T2 - T1) + Ql; return [E / 3600, E / 3600 * days * c, E / kW / 60]
    raise KeyError(tid)

if __name__ == "__main__":
    bank = load(sys.argv[1]); worst = {}; flagged = 0; n = 0
    for t in bank["templates"]:
        for vi, v in enumerate(t["v"]):
            truth = solve(t["id"], v["stem"]); nums = [p for p in v["parts"] if p.get("kind", "num") == "num"]
            assert len(truth) == len(nums), (t["id"], len(truth), len(nums))
            for q, tr in zip(nums, truth):
                ratio = abs(q["ans"] - tr) / (q["tol"] * abs(q["ans"])); n += 1
                worst[t["id"]] = max(worst.get(t["id"], 0), ratio)
                if ratio > 0.7:
                    flagged += 1; print(f"{t['id']} v{vi} ({q['id']}) ans {q['ans']:.6g} truth {tr:.6g} ratio {ratio:.2f}")
    print("flagged", flagged, "of", n); print({k: round(x, 2) for k, x in worst.items()})
