"""Re-embed regenerated data into the built page without rerunning the whole patch chain.

Use this after changing a generator (gen_exam2.py, gen_challenge.py, gen_final.py, gen_final2.py, gen_setup.py,
model_cards.py) and regenerating its JSON. It replaces, in place:
  - every problem version in BANK3, BANK4 and BANK5 (matched by template id; everything else about a template stays),
  - the setup cards (SETUP), and
  - the Which-table rules and cards (BANK2.model),
and writes each block back exactly the way the patch scripts do, so untouched data stays byte-identical.

    python3 refresh_page.py ../index.html            # the *_templates.json, setup_bank.json and model.json sit next to this script

It prints what changed and refuses to write if a template on the page has no regenerated counterpart."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
def dumps(o): return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

def block(html, name):
    m = re.search(r"<script>const %s = " % name, html)
    obj, end = json.JSONDecoder().raw_decode(html, m.end())
    assert dumps(obj) == html[m.end():end], name + " would not be rewritten byte-for-byte"
    return obj, m.end(), end

def main(page):
    html = open(page, encoding="utf-8").read()
    gen = {}
    for f in ("exam2_templates.json", "challenge_templates.json", "final_templates.json", "final2_templates.json"):
        d = json.load(open(os.path.join(HERE, f)))
        for t in (d["new"] + d["held_challenge"]) if isinstance(d, dict) else d: gen[t["id"]] = t
    for name in ("BANK3", "BANK4", "BANK5"):
        bank, a, b = block(html, name); changed = {}
        for t in bank["templates"]:
            assert t["id"] in gen, t["id"] + " is on the page but was not regenerated"
            new = [{k: v[k] for k in v if not k.startswith("_")} for v in gen[t["id"]]["v"]]
            n = sum(1 for x, y in zip(t["v"], new) if x != y) + abs(len(new) - len(t["v"]))
            if n: changed[t["id"]] = n
            t["v"] = new
        html = html[:a] + dumps(bank) + html[b:]
        print(name, "versions changed:", changed or "none")
    setup, a, b = block(html, "SETUP"); new = json.load(open(os.path.join(HERE, "setup_bank.json")))
    print("SETUP cards changed:", [c["id"] for c, d in zip(setup, new) if c != d] + (["count"] if len(setup) != len(new) else []) or "none")
    html = html[:a] + dumps(new) + html[b:]
    mp = os.path.join(HERE, "model.json")
    if os.path.exists(mp):
        bank2, a, b = block(html, "BANK2"); model = json.load(open(mp))
        print("Which-table rules changed:", [i + 1 for i, (x, y) in enumerate(zip(bank2["model"]["rules"], model["rules"])) if x != y] or "none",
              "| cards changed:", [c["id"] for c, d in zip(bank2["model"]["cards"], model["cards"]) if c != d] or "none")
        assert len(model["cards"]) == len(bank2["model"]["cards"]) and len(model["rules"]) == len(bank2["model"]["rules"])
        bank2["model"] = model; html = html[:a] + dumps(bank2) + html[b:]
    open(page, "w", encoding="utf-8").write(html)

if __name__ == "__main__":
    main(sys.argv[1])
