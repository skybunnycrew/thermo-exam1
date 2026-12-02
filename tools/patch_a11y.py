"""Accessibility pass (Dec 1, 2026): WCAG 2.2 AA fixes from the Thermo Tools audit.

Usage (from tools/):  python3 patch_a11y.py ../index.html ../flowchart.html

index.html
- Keyboard focus no longer drops to the top of the page when a step, a problem, or a view is redrawn.
  A small focus keeper watches #app: when the focused control is removed (e.g. "Compare with a model
  summary", "Next: step 2", "Guided" on a problem card, "← All problems") and nothing else took focus,
  it moves focus to the new content: the heading of a new step or view, else its first control.
- Keyboard focus is kept clear of the sticky tab bar and practice-exam bar (scroll-padding-top).
- Text boxes, menus, and text areas get a 3:1 border (var(--muted) in place of var(--line)); so do the
  sketch-choice cards, whose radio buttons are hidden.

flowchart.html
- Boxes off the traced path, folded cards, the section joins, and skipped chips were dimmed with opacity
  down to 0.38 (text at 1.8:1). They now stay at 4.5:1 or better and are marked by grayscale and a dashed border.
  The flowchart's master lives in the private Thermo repo (14 Solving Flowchart); make the same CSS change
  there, or rerun this script after a rebuild.

Each file refuses a second run (it looks for the marker comment).
"""
import sys

MARK = "/* a11y pass Dec 1 2026 */"

FOCUS_KEEPER = r"""
/* a11y pass Dec 1 2026 */
/* ---------- focus keeper: keep keyboard focus near the work when the page redraws ---------- */
(() => {
  let last = null;
  document.addEventListener("focusin", e => { last = e.target; });
  const FOCUSABLE = "button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),textarea:not([disabled]),a[href],[tabindex]:not([tabindex='-1'])";
  const visible = n => n && n.getClientRects().length > 0;
  const focusOn = n => {
    if (n.matches("h1,h2,h3") && !n.hasAttribute("tabindex")) n.setAttribute("tabindex", "-1");
    n.focus({preventScroll:true});
    const r = n.getBoundingClientRect();
    if (r.bottom < 0 || r.top > innerHeight) n.scrollIntoView({block:"nearest"});
  };
  new MutationObserver(muts => {
    const a = document.activeElement;
    if (a && a !== document.body) return;            // something has focus already
    if (!last || document.contains(last)) return;     // the focused control is still on the page
    const added = [];
    for (const m of muts) for (const n of m.addedNodes) if (n.nodeType === 1 && document.contains(n)) added.push(n);
    // 1. a new step card or view section: its heading
    for (const n of added) {
      const h = n.matches("h1,h2,h3") ? n : n.querySelector("h1,h2,h3");
      if (h && visible(h) && (n.matches(".step,section,.ptitle") || n.querySelector(".step,.ptitle"))) { focusOn(h); last = h; return; }
    }
    // 2. else the first control in what was just added
    for (const n of added) {
      const c = n.matches(FOCUSABLE) ? n : n.querySelector(FOCUSABLE);
      if (c && visible(c)) { focusOn(c); return; }
    }
    // 3. else the first heading or control in #app
    const app = document.getElementById("app");
    const h = app && app.querySelector("h2,h3");
    if (h && visible(h)) focusOn(h);
  }).observe(document.getElementById("app"), {childList:true, subtree:true});
})();
"""

CSS_INDEX = [
    (".term select{font-size:.78rem;max-width:11rem;border:1px solid var(--line);", ".term select{font-size:.78rem;max-width:11rem;border:1px solid var(--muted);"),
    ("input.n{border:1px solid var(--line);", "input.n{border:1px solid var(--muted);"),
    ("select.t{border:1px solid var(--line);", "select.t{border:1px solid var(--muted);"),
    ("textarea{width:100%;min-height:4.5rem;border:1px solid var(--line);", "textarea{width:100%;min-height:4.5rem;border:1px solid var(--muted);"),
    (".diagrid .opt{flex-direction:column;align-items:stretch;padding:8px;position:relative}", ".diagrid .opt{flex-direction:column;align-items:stretch;padding:8px;position:relative;border-color:var(--muted)}"),
]

CSS_FLOW = [
    ("#v-flowchart.tracing .fq.ahead{opacity:.6}", "#v-flowchart.tracing .fq.ahead{opacity:.92}"),
    ("#v-flowchart.tracing .fq.skip{opacity:.38}", "#v-flowchart.tracing .fq.skip{opacity:.92;filter:grayscale(1);border-style:dashed}"),
    ("#v-flowchart.tracing .tgt.fold.peek .fcard{opacity:.85}", "#v-flowchart.tracing .tgt.fold.peek .fcard{opacity:1;filter:grayscale(1)}"),
    ("#v-flowchart.tracing .secjoin:not(.on){opacity:.4}", "#v-flowchart.tracing .secjoin:not(.on){opacity:.92;filter:grayscale(1)}"),
    (".chip.skip{opacity:.4}", ".chip.skip{opacity:.92;filter:grayscale(1);border-style:dashed}"),
    ("#v-flowchart.tracing .tgt.fold:not(.peek) .fcard{max-height:4.6em;overflow:hidden;opacity:.5;", "#v-flowchart.tracing .tgt.fold:not(.peek) .fcard{max-height:4.6em;overflow:hidden;opacity:.92;filter:grayscale(1);"),
]


def patch_index(path):
    s = open(path, encoding="utf-8").read()
    if MARK in s:
        sys.exit(f"{path}: already patched")
    for a, b in CSS_INDEX:
        assert s.count(a) == 1, (path, a[:60])
        s = s.replace(a, b)
    i = s.find("</style>")   # keep a focused control clear of the sticky tab bar (and the practice-exam bar): WCAG 2.4.11
    s = s[:i] + "html{scroll-padding-top:calc(env(safe-area-inset-top,0px) + 64px)}html:has(.exambar){scroll-padding-top:calc(env(safe-area-inset-top,0px) + 130px)}" + s[i:]
    i = s.rfind("</script>")
    s = s[:i] + FOCUS_KEEPER + s[i:]
    open(path, "w", encoding="utf-8").write(s)
    print(f"{path}: patched")


def patch_flow(path):
    s = open(path, encoding="utf-8").read()
    if MARK in s:
        sys.exit(f"{path}: already patched")
    for a, b in CSS_FLOW:
        assert s.count(a) == 1, (path, a[:60])
        s = s.replace(a, b)
    i = s.find("</style>")
    s = s[:i] + ".wires text.dim{opacity:.9}" + MARK + s[i:]   # branch labels (Yes/No) on dimmed wires stay readable
    open(path, "w", encoding="utf-8").write(s)
    print(f"{path}: patched")


if __name__ == "__main__":
    patch_index(sys.argv[1])
    patch_flow(sys.argv[2])
