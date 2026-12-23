"""Zero-dependency web UI for the Reasoning Engine.

Run:  python -m reasoning_engine.web [port]
Then open http://localhost:8000
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

from . import demos
from .engine import ReasoningEngine
from .formulas import formula_to_str
from .prop.cnf import CNF
from .prop.solver import solve
from .fol.fol import FOLParser, formula_to_str as fol_str
from .modal.parser import ModalParser
from .defaults import engine as DE
from .semnet.network import NetworkQA, SemanticNetwork


# ----------------------------------------------------------------------
#  API handlers — each returns a JSON-serialisable object
# ----------------------------------------------------------------------

def api_demo(_q):
    out = ReasoningEngine.run_all_demos()
    if "defaults" in out and "extensions" in out["defaults"]:
        out["defaults"]["extensions"].pop("extensions", None)
    return out


def api_sat(q):
    cnf_text = q.get("cnf", [""])[0]
    cnf = CNF.parse_dimacs(cnf_text) if cnf_text.strip() \
        else CNF.from_file("cephalopodes.cnf")
    res = solve(cnf)
    if not res.sat:
        return {"sat": False, "clauses": len(cnf), "vars": cnf.nvars}
    return {"sat": True, "clauses": len(cnf), "vars": cnf.nvars,
            "model": {f"v{k}": v for k, v in sorted(res.model.items())}}


def api_fol(q):
    formula = q.get("q", ["aGrippe(alice)"])[0]
    kb = demos.medical_fol_kb()
    kb.reason()
    parsed = FOLParser().parse(formula)
    ans = kb.query(parsed, closed_world=q.get("cw", [""])[0] == "1")
    return {
        "formula": fol_str(parsed),
        "derived": sorted(f"{p}{a}" for p, a in kb.positive),
        "answer": "TRUE" if ans is True else "FALSE" if ans is False else "UNKNOWN",
    }


def api_modal(q):
    m = demos.iot_modal_model()
    f = ModalParser().parse(q.get("f", ["<>f && <>m"])[0])
    return {
        "formula": formula_to_str(f),
        "model": m.describe(),
        "frame": m.frame_properties(),
        "evaluation": {w: m.evaluate(f, w) for w in sorted(m.worlds)},
        "satisfying_worlds": sorted(m.satisfying_worlds(f)),
        "valid": m.is_valid(f),
    }


def api_defaults(_q):
    th = demos.robot_fleet_theory()
    return DE.extensions_to_dict(th, DE.find_all_extensions(th))


def api_semnet(q):
    net = demos.medical_semnet()
    qa = NetworkQA(net)
    cmd = q.get("cmd", ["report"])[0]
    node = q.get("node", [""])[0]
    if cmd == "report":
        return qa.report(node)
    if cmd == "types":
        return {"types": qa.types_of(node)}
    if cmd == "properties":
        return {"properties": qa.all_properties(node)}
    if cmd == "treats":
        return {"treatments_for": qa.treatments_for(node)}
    if cmd == "treated-by":
        return {"diseases_treated_by": qa.diseases_treated_by(node)}
    if cmd == "propagate":
        return {"reachable": net.marker_propagation(
            [node], q.get("relation", [SemanticNetwork.LINK_TREATS])[0],
            q.get("direction", ["forward"])[0])}
    return {"describe": net.describe(), "nodes": sorted(net.nodes.keys())}


def api_dl(q):
    kb = demos.restaurant_dl()
    kb.reason()
    cmd = q.get("cmd", ["summary"])[0]
    a, b = q.get("a", [""])[0], q.get("b", [""])[0]
    if cmd == "instances":
        return {"concept": a, "instances": kb.concept_instances(a)}
    if cmd == "types":
        return {"individual": a, "types": kb.individual_types(a)}
    if cmd == "instance-of":
        return {"individual": a, "concept": b, "result": kb.instance_of(a, b)}
    if cmd == "subsumes":
        return {"sub": a, "sup": b, "result": kb.subsumes(a, b)}
    if cmd == "fillers":
        return {"individual": a, "role": b, "fillers": kb.fillers(a, b)}
    s = kb.summary()
    return {"name": s["name"], "individuals": s["individuals"],
            "inconsistencies": s["inconsistencies"],
            "concepts": s["concepts"]}


API = {
    "demo": api_demo, "sat": api_sat, "fol": api_fol, "modal": api_modal,
    "defaults": api_defaults, "semnet": api_semnet, "dl": api_dl,
}


# ----------------------------------------------------------------------
#  HTTP handler
# ----------------------------------------------------------------------

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reasoning Engine</title>
<style>
:root{
  --bg:#0b1120;--panel:#111a2e;--panel2:#0e1626;--line:#1e2b45;
  --txt:#dbe4f5;--mut:#7d8db0;--acc:#4f8cff;--acc2:#22d3ee;
  --ok:#34d399;--warn:#fbbf24;--bad:#f87171;--code:#0a0f1e;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Inter','Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--txt);min-height:100vh}
.layout{display:flex;min-height:100vh}
aside{width:240px;background:var(--panel);border-right:1px solid var(--line);
padding:22px 14px;position:sticky;top:0;height:100vh;flex-shrink:0}
.brand{padding:0 10px 20px;border-bottom:1px solid var(--line);margin-bottom:16px}
.brand h1{font-size:17px;font-weight:700;letter-spacing:.3px;
background:linear-gradient(90deg,var(--acc),var(--acc2));
-webkit-background-clip:text;background-clip:text;color:transparent}
.brand p{font-size:11px;color:var(--mut);margin-top:4px}
nav{display:flex;flex-direction:column;gap:4px}
nav button{display:flex;align-items:center;gap:10px;width:100%;text-align:left;
background:transparent;border:none;color:var(--mut);padding:10px 12px;border-radius:10px;
cursor:pointer;font-size:13.5px;transition:.15s;font-family:inherit}
nav button:hover{background:var(--panel2);color:var(--txt)}
nav button.on{background:linear-gradient(90deg,rgba(79,140,255,.18),rgba(34,211,238,.08));
color:#fff;border-left:3px solid var(--acc)}
nav .ic{width:18px;text-align:center;font-size:14px}
main{flex:1;padding:30px 34px;max-width:1060px}
.crumb{font-size:12px;color:var(--mut);margin-bottom:6px;letter-spacing:.5px;text-transform:uppercase}
h2{font-size:21px;font-weight:700;margin-bottom:4px}
.sub{color:var(--mut);font-size:13px;margin-bottom:22px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;
padding:20px;margin-bottom:18px}
label{display:block;font-size:12px;font-weight:600;color:var(--mut);
margin:14px 0 6px;text-transform:uppercase;letter-spacing:.6px}
input,select,textarea{width:100%;background:var(--code);border:1px solid var(--line);
color:var(--txt);border-radius:9px;padding:10px 12px;font-size:13px;
font-family:'Consolas','JetBrains Mono',monospace;outline:none;transition:.15s}
input:focus,select:focus,textarea:focus{border-color:var(--acc);box-shadow:0 0 0 3px rgba(79,140,255,.15)}
textarea{min-height:120px;resize:vertical}
.row{display:flex;gap:10px;margin-top:16px;align-items:center;flex-wrap:wrap}
button.run{background:linear-gradient(90deg,var(--acc),#3b6ef6);color:#fff;border:none;
padding:10px 26px;border-radius:9px;font-weight:600;font-size:13.5px;cursor:pointer;
font-family:inherit;transition:.15s}
button.run:hover{filter:brightness(1.12);transform:translateY(-1px)}
button.run:active{transform:translateY(0)}
label.chk{display:flex;align-items:center;gap:8px;text-transform:none;font-size:13px;
color:var(--txt);font-weight:400;cursor:pointer}
label.chk input{width:auto}
pre{background:var(--code);border:1px solid var(--line);border-radius:10px;
padding:16px;font-size:12.5px;line-height:1.55;overflow:auto;max-height:520px;
white-space:pre-wrap;word-break:break-word;margin-top:16px;font-family:'Consolas',monospace}
pre .k{color:var(--acc2)}pre .s{color:var(--ok)}pre .n{color:var(--warn)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:0 18px}
.hint{background:rgba(34,211,238,.06);border:1px solid rgba(34,211,238,.2);
border-radius:10px;padding:12px 14px;font-size:12.5px;color:var(--mut);margin-top:14px}
.hint code{color:var(--acc2);font-family:monospace}
@media(max-width:860px){.layout{flex-direction:column}aside{width:100%;height:auto;position:static}
.grid2{grid-template-columns:1fr}main{padding:20px}}
</style></head><body>
<div class="layout">
<aside>
  <div class="brand"><h1>Reasoning Engine</h1><p>multi-paradigm logic reasoning</p></div>
  <nav id="nav"></nav>
</aside>
<main id="app"></main>
</div>
<script>
const MODS=[
 ["demo","All Demos","▶"],["sat","SAT Solver","⊕"],["fol","First-Order Logic","∀"],
 ["modal","Modal Logic K","◇"],["defaults","Default Logic","⇝"],
 ["semnet","Semantic Network","⌘"],["dl","Description Logic","⊑"]];
const META={
 demo:["Overview","Run every built-in knowledge base and query in one shot."],
 sat:["Propositional SAT","DIMACS CNF solved with a DPLL solver (unit propagation + pure literals). Reasoning by refutation: KB ⊨ φ iff KB ∧ ¬φ is UNSAT."],
 fol:["First-Order Logic","Function-free FOL over a finite domain. Parser → NNF → prenex → Skolemization → CNF → forward chaining. Queries return TRUE / FALSE / UNKNOWN."],
 modal:["Modal Logic K","Kripke model ⟨W,R,V⟩ of the IoT warehouse. Evaluates []φ (necessity) and <>φ (possibility) per world, plus frame properties."],
 defaults:["Default Logic","Theories ⟨W,D⟩ with default rules prereq : just / concl. Computes all grounded extensions — non-monotonic reasoning."],
 semnet:["Semantic Networks","Typed nodes + labelled edges. Marker propagation, property inheritance with exception inhibition, saturation."],
 dl:["Description Logic","ALC + number restrictions (≥n, ≤n) over a finite ABox. Fixpoint computation of concept extensions, subsumption, fillers."]};
let cur="demo";
const nav=document.getElementById('nav');
MODS.forEach(([m,l,ic])=>{const b=document.createElement('button');
b.innerHTML=`<span class="ic">${ic}</span>${l}`;b.id="b-"+m;
b.onclick=()=>{cur=m;render()};nav.appendChild(b)});
const $=id=>document.getElementById(id);
function inp(id,val,ph){return `<label>${id=="q"?"Formula":id=="cnf"?"DIMACS CNF":id}</label><input id="${id}" value="${(val||'').replace(/"/g,'&quot;')}" placeholder="${ph||''}">`}
function sel(id,opts,val,label){return `<label>${label||id}</label><select id="${id}">`+opts.map(o=>`<option ${o==val?'selected':''}>${o}</option>`).join('')+`</select>`}
function go(url){fetch(url).then(r=>r.json()).then(d=>{
$("out").innerHTML=highlight(JSON.stringify(d,null,2));
}).catch(e=>{$("out").innerHTML='<pre class="err">'+esc(String(e))+'</pre>'})}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;')}
function highlight(s){return esc(s)
 .replace(/"([^"]+)":/g,'<span class="k">"$1"</span>:')
 .replace(/: "([^"]*)"/g,': <span class="s">"$1"</span>')
 .replace(/: (true|false)/g,': <span class="n">$1</span>')}
function card(body){return `<div class="card">${body}</div>`}
function render(){
document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.id==='b-'+cur));
const [title,sub]=META[cur];
let h=`<div class="crumb">reasoning_engine / ${cur}</div><h2>${title}</h2><div class="sub">${sub}</div>`;
if(cur==='demo')h+=card(`<p style="color:var(--mut);font-size:13px;margin-bottom:6px">Executes SAT entailment, FOL queries, modal evaluation, 8 default-logic extensions, semantic-network queries and DL reasoning — one JSON report.</p>
<div class="row"><button class="run" onclick="go('/api/demo')">Run all demos</button></div><div id="out"></div>`);
if(cur==='sat')h+=card(`<label>DIMACS CNF</label><textarea id="cnf" placeholder="p cnf 5 5&#10;-2 1 0&#10;-2 3 0&#10;2 0"></textarea>
<div class="hint">Leave empty to solve the bundled <code>cephalopodes.cnf</code>. Variables: 1=mollusque 2=cephalopode 3=tentacules 4=encre 5=vertébré.</div>
<div class="row"><button class="run" onclick="go('/api/sat?cnf='+encodeURIComponent($('cnf').value))">Solve</button></div><div id="out"></div>`);
if(cur==='fol')h+=card(`<div class="grid2">
<div>${inp('q','aGrippe(alice)','aGrippe(alice)')}
<label>&nbsp;</label><label class="chk"><input type="checkbox" id="cw"> closed world (negation-as-failure)</label></div>
<div class="hint">Domain: <code>alice bob sara</code> · predicates <code>aFievre aToux aGrippe estMalade</code><br>
Rules: <code>forall X: (aFievre(X) && aToux(X) => aGrippe(X))</code>, <code>forall X: (aGrippe(X) => estMalade(X))</code></div></div>
<div class="row"><button class="run" onclick="go('/api/fol?q='+encodeURIComponent($('q').value)+'&cw='+($('cw').checked?'1':'0'))">Query</button></div><div id="out"></div>`);
if(cur==='modal')h+=card(`<div class="grid2">
<div>${inp('f','<>f && <>m','<>f && <>m')}</div>
<div class="hint">Atoms: <code>f</code>=fire <code>m</code>=smoke <code>a</code>=alarm <code>e</code>=evacuation<br>
Operators: <code>[]</code> necessity · <code><></code> possibility · <code>&& || -> ~</code><br>6 worlds w1–w6, relation R dense.</div></div>
<div class="row"><button class="run" onclick="go('/api/modal?f='+encodeURIComponent($('f').value))">Evaluate</button></div><div id="out"></div>`);
if(cur==='defaults')h+=card(`<p style="color:var(--mut);font-size:13px">Theory <b>Parc_robots_industriels</b>: 6 robots (r1–r6), 19 W-formulas, 12 default rules with prerequisites, justifications and exceptions.</p>
<div class="hint">Atoms: <code>package camera slow charging alert blocked priority_route zoneA delivery patrol inspect battery_low maintenance</code></div>
<div class="row"><button class="run" onclick="go('/api/defaults')">Compute extensions</button></div><div id="out"></div>`);
if(cur==='semnet')h+=card(`<div class="grid2">
<div>${sel('cmd',['report','types','properties','treats','treated-by','propagate'],'report','Command')}${inp('node','COVID-19','node')}
${inp('relation','treats','relation (propagate only)')}${sel('direction',['forward','backward'],'forward','direction')}</div>
<div class="hint">Try: <code>meningite_bacterienne</code> + treats · <code>antibiotique</code> + treated-by · <code>botulisme</code> + properties (exception demo)</div></div>
<div class="row"><button class="run" onclick="go('/api/semnet?'+new URLSearchParams({cmd:$('cmd').value,node:$('node').value,relation:$('relation').value,direction:$('direction').value}))">Query</button></div><div id="out"></div>`);
if(cur==='dl')h+=card(`<div class="grid2">
<div>${sel('cmd',['summary','instances','types','instance-of','subsumes','fillers'],'summary','Command')}${inp('a','RESTAURANT_ETOILE','arg1 — concept / individual')}${inp('b','','arg2 — concept / role')}</div>
<div class="hint">Examples:<br>· instances <code>CHEF_ETOILE</code><br>· types <code>le-jules-verne</code><br>· subsumes <code>RESTAURANT_ETOILE</code> → <code>RESTAURANT_GASTRONOMIQUE</code><br>· fillers <code>le-jules-verne</code> role <code>propose</code></div></div>
<div class="row"><button class="run" onclick="go('/api/dl?'+new URLSearchParams({cmd:$('cmd').value,a:$('a').value,b:$('b').value}))">Query</button></div><div id="out"></div>`);
$("app").innerHTML=h;}
render();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body: bytes, ctype="application/json", code=200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self._send(PAGE.encode(), "text/html; charset=utf-8")
            return
        if url.path.startswith("/api/"):
            fn = API.get(url.path[5:])
            if not fn:
                self._send(b'{"error":"unknown endpoint"}', code=404)
                return
            try:
                result = fn(parse_qs(url.query))
                self._send(json.dumps(result, ensure_ascii=False,
                                      indent=2, default=str).encode())
            except Exception as exc:  # noqa: BLE001
                self._send(json.dumps({"error": str(exc)}).encode(), code=500)
            return
        self._send(b'{"error":"not found"}', code=404)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Reasoning Engine UI -> http://localhost:{port}")
    try:
        HTTPServer(("127.0.0.1", port), Handler).serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
