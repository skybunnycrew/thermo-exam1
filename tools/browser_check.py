"""Headless-browser check of the built page: every problem version in Worked, Guided and Solo, every tab,
the practice exams, and phone width. Needs Playwright with Chromium (pip install playwright; playwright install chromium).

    python3 browser_check.py ../index.html [../flowchart.html]

Worked: every version renders with no 'undefined' or 'NaN' in it.
Guided: every version is walked with the right choice at every step and must finish 8 of 8 on the first try.
Solo:   every version's answers, typed to four significant figures, must be accepted on the first check,
        and every listed wrong answer must be rejected by the page's own grader."""
import json, os, sys
from playwright.sync_api import sync_playwright

WALK = r"""
(ids) => {
  const out = {worked:0, guided:0, solo:0, wrongRejected:0, fails:[]};
  const q = (sel, root) => (root || document).querySelector(sel), qa = (sel, root) => [...(root || document).querySelectorAll(sel)];
  const bad = /undefined|NaN|\[object|Infinity/;
  for (const tid of ids){
    const t = TPL[tid];
    for (let vi = 0; vi < t.v.length; vi++){
      const v = t.v[vi];
      try {
        openProblem(tid, "worked", vi);
        let txt = q("#app").textContent;
        if (bad.test(txt)) out.fails.push([tid, vi, "worked text", (txt.match(/.{0,40}(undefined|NaN|\[object|Infinity).{0,40}/) || [""])[0]]); else out.worked++;

        openProblem(tid, "guided", vi);
        let clean = true;
        for (let i = 0; i < v.steps.length; i++){
          const s = v.steps[i], card = qa("#steps .step")[i];
          if (!card){ out.fails.push([tid, vi, "guided: no card for step " + (i + 1)]); clean = false; break; }
          if (s.k === "self"){ q(".acts button", card).click(); q('[data-r="1"]', card).click(); }
          else if (s.k === "mc" || s.k === "dia"){ qa("input[type=radio]", card)[s.a].checked = true; q(".acts .primary", card).click(); }
          else if (s.k === "assume" || s.k === "multi"){ qa(".opts input[type=checkbox]", card).forEach((x, j) => x.checked = !!s.o[j].ok); q(".acts .primary", card).click(); }
          else if (s.k === "strike"){
            qa(".term", card).forEach(te => { const tt = s.terms[+te.dataset.j]; if (tt.strike){ q(".chip", te).click(); q("select", te).value = tt.ok[0]; if (q("select", te).value !== tt.ok[0]) out.fails.push([tid, vi, "strike: reason not offered", tt.h + " / " + tt.ok[0]]); } });
            q(".acts .primary", card).click();
            if (s.fu){ const box = q(".body > .list", card); qa("input[type=radio]", box)[s.fu.a].checked = true; q(".row .primary", box).click(); }
          }
          else if (s.k === "props"){
            qa("tr[data-j]", card).forEach(tr => { const r = s.rows[+tr.dataset.j]; q("input", tr).value = sig(r.v, 5); q("select", tr).value = r.t; if (q("select", tr).value !== r.t) out.fails.push([tid, vi, "props: table not offered", r.t]); });
            q(".acts .primary", card).click();
          }
          else if (s.k === "calc"){ v.parts.forEach(p => { q(`[data-p="${p.id}"] input`, card).value = sig(p.ans, 4); }); q(".acts .primary", card).click(); }
          else { out.fails.push([tid, vi, "unknown step kind " + s.k]); }
          const r = G.res[i];
          if (!r || !r.first){ out.fails.push([tid, vi, "guided step " + (i + 1) + " (" + s.k + ") not right on the first try", q(".fb", card).textContent.slice(0, 160)]); clean = false; break; }
          if (bad.test(card.textContent)) out.fails.push([tid, vi, "guided text, step " + (i + 1), (card.textContent.match(/.{0,40}(undefined|NaN|\[object|Infinity).{0,40}/) || [""])[0]]);
          if (i < v.steps.length - 1) q(".acts button", card).click();
        }
        if (clean && G.clean) out.guided++; else if (clean) out.fails.push([tid, vi, "guided finished but not clean"]);

        openProblem(tid, "solo", vi);
        v.parts.forEach(p => { q(`[data-p="${p.id}"] input`).value = sig(p.ans, 4); });
        qa("#app .card .row .primary")[0].click();
        if (/All correct on the first check/.test(q("#app").textContent)) out.solo++;
        else out.fails.push([tid, vi, "solo: right answers not accepted", qa("#app .partrow .fb.bad").map(x => x.parentElement.dataset.p + ": " + x.textContent).join(" | ").slice(0, 200)]);
        v.parts.forEach(p => (p.diag || []).forEach(d => { const j = judge(String(d.v), p.ans, p.tol, p.diag, p.u); if (j.ok) out.fails.push([tid, vi, "listed wrong answer accepted", p.id + " " + d.v]); else out.wrongRejected++; }));
      } catch (e){ out.fails.push([tid, vi, "exception", String(e && e.stack || e).slice(0, 300)]); }
    }
  }
  return out;
}
"""

TABS = r"""
() => {
  const out = {tabs:{}, fails:[]}, q = s => document.querySelector(s);
  for (const tab of Object.keys(VIEWS)){
    try { location.hash = tab; route(); out.tabs[tab] = q("#app").children.length;
          if (!q("#app").children.length || /undefined|NaN|\[object/.test(q("#app").textContent)) out.fails.push(["tab " + tab, "empty or bad text"]); }
    catch (e){ out.fails.push(["tab " + tab, String(e).slice(0, 200)]); }
  }
  return out;
}
"""

EXAMS = r"""
(rounds) => {
  const out = {started:0, graded:0, paper:0, fails:[]}, q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
  for (const X of Object.keys(EXDEF)) for (let n = 0; n < rounds; n++){
    try {
      S.exam = null; S.exsel = X; save(); location.hash = "exam"; route();
      q("#paper").click();
      if (/undefined|NaN|\[object/.test(q("#app").textContent)) out.fails.push([X, "paper version text"]); else out.paper++;
      S.exam = null; save(); location.hash = "exam"; route();
      q("#start").click();
      const E = S.exam; if (!E || !E.probs || !E.probs.length){ out.fails.push([X, "exam did not start"]); continue; }
      const pts = E.probs.reduce((a, p) => a + p.pts, 0); if (pts !== 100) out.fails.push([X, "points add to " + pts]);
      qa("#pnav button").forEach(b => { b.click(); if (/undefined|NaN|\[object/.test(q("#parea").textContent)) out.fails.push([X, "problem text", b.textContent]); });
      out.started++;
      // answer every tabled problem correctly, leave the table fill-in blank, then score
      E.probs.forEach((p, i) => { if (p.k === "tpl") TPL[p.tid].v[p.vi].parts.forEach(pp => { const inp = q(`#parea [data-k="${i}-${pp.id}"]`); E.ans[i + "-" + pp.id] = sig(pp.ans, 4); }); });
      save(); q("#grade").click(); if (!S.exam.graded) q("#grade").click();
      route();
      if (S.exam && S.exam.graded && !/undefined|NaN|\[object/.test(q("#app").textContent)) out.graded++; else out.fails.push([X, "results page"]);
      stopClock(); S.exam = null; save();
    } catch (e){ out.fails.push([X, "exception", String(e && e.stack || e).slice(0, 300)]); }
  }
  location.hash = "home"; route();
  return out;
}
"""

def main(page_path, flow_path=None):
    errors = []
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)[:300]))
        pg.on("console", lambda m: errors.append("console: " + m.text[:300]) if m.type == "error" else None)
        pg.goto("file://" + os.path.abspath(page_path)); pg.wait_for_selector("#app > *")
        tabs = pg.evaluate(TABS); print("tabs:", tabs["tabs"], "| problems:", tabs["fails"] or "none")
        ids = pg.evaluate("() => Object.keys(TPL)"); tot = dict(worked=0, guided=0, solo=0, wrongRejected=0); fails = []
        for k in range(0, len(ids), 8):
            r = pg.evaluate(WALK, ids[k:k + 8]); fails += r["fails"]
            for key in tot: tot[key] += r[key]
        nver = pg.evaluate("() => Object.values(TPL).reduce((a, t) => a + t.v.length, 0)")
        print(f"{len(ids)} templates, {nver} versions | worked ok {tot['worked']} | guided clean {tot['guided']} | solo accepted {tot['solo']} | listed wrong answers rejected {tot['wrongRejected']}")
        for f in fails[:40]: print("  FAIL", f)
        ex = pg.evaluate(EXAMS, 6); print("practice exams:", {k: ex[k] for k in ("started", "graded", "paper")}, "| problems:", ex["fails"][:10] or "none")
        # phone width: no sideways scroll on the main views or inside a problem
        ph = br.new_context(viewport={"width": 390, "height": 800}); p2 = ph.new_page()
        p2.on("pageerror", lambda e: errors.append("pageerror (phone): " + str(e)[:300]))
        p2.goto("file://" + os.path.abspath(page_path)); p2.wait_for_selector("#app > *")
        wide = p2.evaluate("""() => { const o = []; const chk = n => { if (document.documentElement.scrollWidth > innerWidth + 1) o.push(n + ": " + document.documentElement.scrollWidth); };
            for (const tab of Object.keys(VIEWS)){ location.hash = tab; route(); chk(tab); }
            for (const tid of ["E20", "C11", "X1", "F6", "T1"]) for (const m of ["worked", "guided", "solo"]){ openProblem(tid, m, 0); chk(tid + " " + m); }
            return o; }""")
        print("phone width (390 px) sideways scroll:", wide or "none")
        if flow_path:
            p3 = ctx.new_page(); p3.on("pageerror", lambda e: errors.append("flowchart pageerror: " + str(e)[:300]))
            p3.on("console", lambda m: errors.append("flowchart console: " + m.text[:300]) if m.type == "error" else None)
            p3.goto("file://" + os.path.abspath(flow_path)); p3.wait_for_timeout(800)
            print("flowchart page loaded:", p3.title())
        print("console and page errors:", errors[:10] or "none")
        br.close()
    return not (fails or errors or tabs["fails"] or ex["fails"] or wide)

if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:3]) else 1)
