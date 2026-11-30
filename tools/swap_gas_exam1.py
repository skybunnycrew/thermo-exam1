"""Swap the working gas in versions of the Exam 1 templates T7 (gas leaking from a tank) and T11 (polytropic
compression). There is no generator for the Exam 1 templates, so this rebuilds every gas-dependent number and
phrase of a version from its own problem statement and leaves the rest of the version (option orders, wording
that depends only on the pressures and temperatures) as it is.

Safety check, run every time: rebuilding each of the 48 existing versions with its OWN gas must reproduce it
exactly, which proves the formulas and number formats below are the ones the page was built with.

    python3 swap_gas_exam1.py ../index.html            # check only
    python3 swap_gas_exam1.py ../index.html --apply    # check, then swap methane out (see SWAPS) and rewrite the page
"""
import copy, json, math, re, sys

# Table A-1 (R) and Table A-2a (cp, cv, k at 300 K), kJ/kg.K
GAS = {"air": (0.2870, 1.005, 0.718, 1.400), "argon": (0.2081, 0.5203, 0.3122, 1.667), "carbon dioxide": (0.1889, 0.846, 0.657, 1.289),
       "helium": (2.0769, 5.1926, 3.1156, 1.667), "methane": (0.5182, 2.2537, 1.7354, 1.299), "nitrogen": (0.2968, 1.039, 0.743, 1.400),
       "oxygen": (0.2598, 0.918, 0.658, 1.395)}
RU = 8.314
def gas_of(stem): return next(g for g in sorted(GAS, key=len, reverse=True) if re.search(r"\b%s\b" % g, stem))
def r6(x): return float(f"{x:.6g}")
def sig(x, n=4):
    if x == 0: return "0"
    d = max(n - 1 - int(math.floor(math.log10(abs(x)))), 0)      # n significant figures, but never round off whole digits
    return f"{x:.{d}f}"
num = lambda s: float(s.replace(",", ""))
N = r"(\d[\d,]*(?:\.\d+)?)"
def grab(pat, s): return [num(x) for x in re.search(pat, s).groups()]
def g_(x): return f"{x:g}"

def rebuild_T7(v, gas):
    old = gas_of(v["stem"]); R = GAS[gas][0]; s = v["stem"]; v = copy.deepcopy(v)
    V, T1 = grab(rf"A {N} m³ tank contains [a-z ]+ at {N} °C", s); T2, = grab(rf"temperature is {N} °C", s)
    gage = "gage on the tank reads" in s
    if gage:
        Pg1, Patm = grab(rf"reads {N} kPa, and atmospheric pressure is {N} kPa", s); Pg2, = grab(rf"until the gage reads {N} kPa", s); P1, P2 = Pg1 + Patm, Pg2 + Patm
    else:
        P1, = grab(rf"The pressure is {N} kPa", s); P2, = grab(rf"dropped to {N} kPa", s)
    K1, K2 = T1 + 273.15, T2 + 273.15
    m1 = P1 * V / (R * K1); m2 = P2 * V / (R * K2); esc = m1 - m2
    v["stem"] = s.replace(old, gas)
    a, b, c = v["parts"]
    a["ans"] = r6(m1); b["ans"] = r6(esc)
    for d in a["diag"]:
        if "kelvins" in d["m"]: d["v"] = r6(P1 * V / (R * T1))
        elif "kmol" in d["m"]: d["v"] = r6(P1 * V / (RU * K1))
        elif "add atmospheric pressure" in d["m"]: d["v"] = r6(Pg1 * V / (R * K1))
        else: raise ValueError(d["m"])
    for d in b["diag"]:
        if "kelvins" in d["m"]: d["v"] = r6(P1 * V / (R * T1) - P2 * V / (R * T2))
        elif "kmol" in d["m"]: d["v"] = r6(P1 * V / (RU * K1) - P2 * V / (RU * K2))
        elif "T₂ isn't T₁" in d["m"]: d["v"] = r6(P1 * V / (R * K1) - P2 * V / (R * K1))
        elif "add atmospheric pressure" in d["m"] or "gage" in d["m"]: d["v"] = r6(Pg1 * V / (R * K1) - Pg2 * V / (R * K2))
        else: raise ValueError(d["m"])
    st = {x["n"]: x for x in v["steps"]}
    st[1]["m"] = st[1]["m"].replace(old, gas)
    row = st[6]["rows"][0]; assert row["h"] == f"R for {old}", row
    row["h"] = f"R for {gas}"; row["v"] = R; row["r"] = gas
    st[7]["m"] = [f"m<sub>1</sub> = P<sub>1</sub>V/(RT<sub>1</sub>) = ({g_(P1)})({g_(V)})/[({R})({K1:.2f})] = <b>{sig(m1)} kg</b>",
                  f"m<sub>2</sub> = P<sub>2</sub>V/(RT<sub>2</sub>) = ({g_(P2)})({g_(V)})/[({R})({K2:.2f})] = {sig(m2)} kg",
                  f"m<sub>escaped</sub> = m<sub>1</sub> − m<sub>2</sub> = {sig(m1)} − {sig(m2)} = <b>{sig(esc)} kg</b>",
                  f"Percent escaped = {sig(esc)}/{sig(m1)} × 100 = <b>{100 * esc / m1:.1f}%</b>"]
    return v

def rebuild_T11(v, gas):
    old = gas_of(v["stem"]); R, cp, cv, k = GAS[gas]; s = v["stem"]; v = copy.deepcopy(v)
    m, P1, T1 = grab(rf"contains {N} kg of [a-z ]+ at {N} kPa and {N} °C", s); n, = grab(rf"with n = {N}", s); P2, = grab(rf"until the pressure reaches {N} kPa", s)
    K1 = T1 + 273.15; e = (n - 1) / n; T2 = K1 * (P2 / P1) ** e; dT = T2 - K1
    Wb = m * R * dT / (n - 1); dU = m * cv * dT; Q = Wb - dU
    assert n < k and Q > 0, ("heat must leave", gas, n, k)
    v["stem"] = s.replace(old, gas)
    a, b, c = v["parts"]
    a["ans"] = r6(T2); b["ans"] = r6(Wb); c["ans"] = r6(Q)
    for d in a["diag"]:
        if "kelvins" in d["m"]: d["v"] = r6(T1 * (P2 / P1) ** e + 273.15)
        elif "exponent uses k" in d["m"]: d["v"] = r6(K1 * (P2 / P1) ** ((k - 1) / k))
        else: raise ValueError(d["m"])
    for d in b["diag"]:
        if "Use n, not k" in d["m"]: d["v"] = r6(m * R * dT / (k - 1))
        else: raise ValueError(d["m"])
    for d in c["diag"]:
        if d["m"].startswith("That's ΔU"): d["v"] = r6(dU)
        elif d["m"].startswith("Directions"): d["v"] = r6(Wb + dU)
        elif d["m"].startswith("Use c<sub>v</sub>"): d["v"] = r6(Wb - m * cp * dT)
        elif d["m"].startswith("That's the work"): d["v"] = r6(Wb)
        else: raise ValueError(d["m"])
    st = {x["n"]: x for x in v["steps"]}
    st[1]["m"] = st[1]["m"].replace(old, gas)
    st[3]["g"] = [x.replace(old, gas) for x in st[3]["g"]]
    r0, r1 = st[6]["rows"]; assert r0["h"] == f"R for {old}" and r1["h"] == f"c<sub>v</sub> for {old} at 300 K", (r0, r1)
    r0.update(h=f"R for {gas}", v=R, r=gas); r1.update(h=f"c<sub>v</sub> for {gas} at 300 K", v=cv, r=gas)
    st[7]["m"] = [f"T<sub>2</sub> = T<sub>1</sub>(P<sub>2</sub>/P<sub>1</sub>)<sup>(n−1)/n</sup> = ({K1:.2f})({g_(P2)}/{g_(P1)})<sup>{e:.4f}</sup> = <b>{sig(T2)} K</b>",
                  f"W<sub>b,in</sub> = mR(T<sub>2</sub> − T<sub>1</sub>)/(n − 1) = ({g_(m)})({R})({sig(dT)})/({n - 1:.2f}) = <b>{sig(Wb)} kJ</b>",
                  f"ΔU = m c<sub>v</sub>(T<sub>2</sub> − T<sub>1</sub>) = ({g_(m)})({cv})({sig(dT)}) = {sig(dU)} kJ",
                  f"Q<sub>out</sub> = W<sub>b,in</sub> − ΔU = {sig(Wb)} − {sig(dU)} = <b>{sig(Q)} kJ</b>"]
    st[8]["w"] = re.sub(r"Of the [\d.,]+ kJ of work done on the gas, [\d.,]+ kJ stays as internal energy and [\d.,]+ kJ leaves as heat\.",
                        f"Of the {sig(Wb, 3)} kJ of work done on the gas, {sig(dU, 3)} kJ stays as internal energy and {sig(Q, 3)} kJ leaves as heat.", st[8]["w"])
    return v

REBUILD = {"T7": rebuild_T7, "T11": rebuild_T11}

def first_diff(a, b, path=""):
    if type(a) != type(b): return path, a, b
    if isinstance(a, dict):
        for k_ in a:
            r = first_diff(a[k_], b.get(k_), path + "/" + str(k_))
            if r: return r
        return None
    if isinstance(a, list):
        if len(a) != len(b): return path + " (length)", len(a), len(b)
        for i, (x, y) in enumerate(zip(a, b)):
            r = first_diff(x, y, path + f"[{i}]")
            if r: return r
        return None
    return None if a == b else (path, a, b)

def selfcheck(bank):
    bad = 0
    for t in bank["templates"]:
        if t["id"] not in REBUILD: continue
        for i, v in enumerate(t["v"]):
            d = first_diff(v, REBUILD[t["id"]](v, gas_of(v["stem"])))
            if d: bad += 1; print(f"  {t['id']} version {i + 1} ({gas_of(v['stem'])}): not reproduced at {d[0]}: page {d[1]!r} vs rebuilt {d[2]!r}")
    return bad

# Nov 30, 2026: Matthew doesn't use methane in the course, so its ten versions get gases the course does use.
# (template, version as numbered on the page) -> new gas. Carbon dioxide is left out on purpose: near 31 °C it sits
# at its critical temperature, where "ideal gas" is a poor assumption for a tank problem.
SWAPS = {("T7", 3): "nitrogen", ("T7", 7): "helium", ("T7", 9): "nitrogen", ("T7", 14): "argon", ("T7", 17): "helium",
         ("T7", 19): "nitrogen", ("T7", 20): "argon", ("T7", 21): "helium", ("T11", 13): "helium", ("T11", 18): "nitrogen"}
# T11 version 13 has n = 1.2, where any diatomic gas (air, nitrogen, oxygen) gives Q_out = ΔU almost exactly, so the
# listed wrong answer "that's ΔU" would be marked right. It gets a monatomic gas. The check in --apply guards this.
# The Beyond-the-numbers card on the tank-leak versions is about natural-gas mains; it stays, reworded so it no
# longer leans on the tank holding methane.
LEAK_CARD_OLD = ("A study of gas-distribution leaks in 13 U.S. metro areas found more leaks in neighborhoods with more people of color and lower incomes, "
                 "even after accounting for the age of the housing. Leaked methane is lost product and a potent greenhouse gas.")
LEAK_CARD_NEW = ("Leaks matter beyond one tank. A study of natural-gas distribution leaks in 13 U.S. metro areas found more leaks in neighborhoods with more "
                 "people of color and lower incomes, even after accounting for the age of the housing. Leaked natural gas is lost product and a potent greenhouse gas.")

def dumps(o): return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

if __name__ == "__main__":
    page = sys.argv[1]; html = open(page, encoding="utf-8").read()
    m = re.search(r"<script>const BANK = ", html); bank, end = json.JSONDecoder().raw_decode(html, m.end())
    assert dumps(bank) == html[m.end():end], "BANK would not be rewritten byte-for-byte"
    bad = selfcheck(bank); print("self-check: versions not reproduced with their own gas:", bad)
    if bad: sys.exit("The rebuild does not reproduce the page, so nothing was changed.")
    if "--apply" in sys.argv:
        T = {t["id"]: t for t in bank["templates"]}; done = []
        for (tid, n), gas in SWAPS.items():
            v = T[tid]["v"][n - 1]; old = gas_of(v["stem"])
            if old != "methane": print(f"  {tid} version {n} is already {old}; skipped"); continue
            new = REBUILD[tid](v, gas)
            if new.get("ctx"):
                assert new["ctx"]["b"] == LEAK_CARD_OLD, new["ctx"]["b"]; new["ctx"]["b"] = LEAK_CARD_NEW
            assert "methane" not in json.dumps(new, ensure_ascii=False), (tid, n)
            for p in new["parts"]:      # no listed wrong answer may sit inside the right answer's tolerance
                for d in p["diag"]: assert abs(d["v"] - p["ans"]) > 2 * p["tol"] * abs(p["ans"]), (tid, n, p["id"], d)
            T[tid]["v"][n - 1] = new; done.append(f"{tid} v{n}: {old} -> {gas}")
        for tid in ("T7", "T11"):
            stems = [v["stem"] for v in T[tid]["v"]]; assert len(set(stems)) == len(stems), "duplicate problem in " + tid
        assert selfcheck(bank) == 0
        open(page, "w", encoding="utf-8").write(html[:m.end()] + dumps(bank) + html[end:])
        print("swapped:", "; ".join(done) or "nothing to do")
