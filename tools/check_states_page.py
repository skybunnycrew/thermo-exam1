"""Independent re-solve of every Properties-tab state embedded in the page (420 Exam 1 water states and
639 Exam 2 water and R-134a states), straight from the equations of state (CoolProp).
Usage: python3 check_states_page.py ../index.html
Flags any state whose stored answer is more than 70% of its tolerance from the re-solved value."""
import json, re, sys
import CoolProp.CoolProp as CP
CP.set_reference_state("R134a", "ASHRAE")
FL = {"w": "Water", "r": "R134a"}
KEY = {"T": "T", "P": "P", "v": "D", "u": "U", "h": "H", "s": "S", "x": "Q"}
def to_si(k, val):
    if k == "T": return val + 273.15
    if k == "P": return val * 1e3
    if k == "v": return 1 / val
    if k in "uhs": return val * 1e3
    return val
def from_si(k, val):
    if k == "T": return val - 273.15
    if k == "P": return val / 1e3
    if k == "v": return 1 / val
    if k in "uhs": return val / 1e3
    return val
def load(path, name):
    s = open(path, encoding="utf-8").read()
    m = re.search(r"<script>const %s = " % name, s)
    return json.JSONDecoder().raw_decode(s, m.end())[0]

def truth(st):
    fl = FL[st.get("fluid", "w")]; g = {k: v for k, v, _ in st["given"]}; ask = st["ask"]
    if "state" in g:   # "saturated liquid" or "saturated vapor" stated outright
        g["x"] = 0.0 if "liquid" in g.pop("state") else 1.0
    ks = list(g)
    if st["phase"] == "cl" and st["table"] in ("A-4", "A-11", "A-4E", "A-11E"):
        # course method: compressed liquid taken as saturated liquid at the same temperature
        if "T" in g:
            return from_si(ask, CP.PropsSI(KEY[ask], "T", to_si("T", g["T"]), "Q", 0, fl))
    a, b = ks[0], ks[1]
    if ask == "x":
        # quality from the given pair at saturation
        if "T" in g: sat = ("T", to_si("T", g["T"]))
        else: sat = ("P", to_si("P", g["P"]))
        other = [k for k in ks if k not in ("T", "P")]
        if not other:
            return CP.PropsSI("Q", "T", to_si("T", g["T"]), "P", to_si("P", g["P"]), fl)
        k = other[0]; f = from_si(k, CP.PropsSI(KEY[k], sat[0], sat[1], "Q", 0, fl)); gg = from_si(k, CP.PropsSI(KEY[k], sat[0], sat[1], "Q", 1, fl))
        return (g[k] - f) / (gg - f)
    if st["phase"] in ("mix", "sl", "sv") and set(ks) == {"T", "P"}:
        raise ValueError("T and P cannot fix a saturated state")
    if "x" in g:
        o = [k for k in ks if k != "x"][0]
        return from_si(ask, CP.PropsSI(KEY[ask], KEY[o], to_si(o, g[o]), "Q", g["x"], fl))
    if st["phase"] == "mix":
        # two-step: quality from the given property at the given T or P, then the asked property
        sat = ("T", to_si("T", g["T"])) if "T" in g else ("P", to_si("P", g["P"]))
        k = [k for k in ks if k not in ("T", "P")][0]
        f = from_si(k, CP.PropsSI(KEY[k], sat[0], sat[1], "Q", 0, fl)); gg = from_si(k, CP.PropsSI(KEY[k], sat[0], sat[1], "Q", 1, fl))
        x = (g[k] - f) / (gg - f)
        if ask in ("T", "P"): return from_si(ask, CP.PropsSI(KEY[ask], sat[0], sat[1], "Q", 0.5, fl))
        return from_si(ask, CP.PropsSI(KEY[ask], sat[0], sat[1], "Q", x, fl))
    return from_si(ask, CP.PropsSI(KEY[ask], KEY[a], to_si(a, g[a]), KEY[b], to_si(b, g[b]), fl))

if __name__ == "__main__":
    page = sys.argv[1]
    sets = [("Exam 1 states", [dict(s, fluid="w") for s in load(page, "BANK")["locator"]["states"]]), ("Exam 2 states", load(page, "BANK2")["states"])]
    for name, states in sets:
        flagged = 0; worst = 0; err = 0
        for st in states:
            try: tr = truth(st)
            except Exception as e:
                err += 1; print("  could not re-solve", st["id"], st["phase"], st["table"], st["given"], st["ask"], str(e)[:80]); continue
            tol = max(st["tol"] * abs(st["answer"]), st.get("atol", 0))
            ratio = abs(st["answer"] - tr) / tol; worst = max(worst, ratio)
            if ratio > 0.7:
                flagged += 1; print(f"  {st['id']} {st['phase']} {st['table']} given {st['given']} ask {st['ask']}: page {st['answer']:.6g} truth {tr:.6g} ratio {ratio:.2f}")
        print(f"{name}: {len(states)} states, flagged {flagged}, could not re-solve {err}, worst {worst:.2f} of tolerance")
