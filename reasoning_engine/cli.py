"""Command-line interface for the Reasoning Engine.

Usage:
    python -m reasoning_engine demo                 # run all demos
    python -m reasoning_engine sat file.cnf          # solve DIMACS CNF
    python -m reasoning_engine fol "formula"         # parse+eval FOL query
    python -m reasoning_engine modal "[]f -> <>m"    # parse modal formula
    python -m reasoning_engine defaults              # robot fleet extensions
    python -m reasoning_engine semnet REPORT node    # semantic network query
    python -m reasoning_engine dl QUERY args...      # DL query
"""

from __future__ import annotations

import argparse
import json
import sys

from . import demos
from .engine import ReasoningEngine
from .formulas import formula_to_str
from .prop.cnf import CNF
from .prop.solver import KnowledgeBase, is_sat
from .fol.fol import FOLKnowledgeBase, PRED
from .defaults import engine as DE
from .semnet.network import NetworkQA, SemanticNetwork
from .dl import expr as DX


def _print_json(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


def cmd_demo(_args):
    out = ReasoningEngine.run_all_demos()
    _print_json(out)


def cmd_sat(args):
    cnf = CNF.from_file(args.file)
    from .prop.solver import solve
    res = solve(cnf)
    if res.sat:
        print(f"SATISFIABLE ({len(cnf)} clauses, {cnf.nvars} vars)")
        model = {f"v{k}": v for k, v in res.model.items()}
        _print_json(model)
    else:
        print(f"UNSATISFIABLE ({len(cnf)} clauses, {cnf.nvars} vars)")


def cmd_fol(args):
    kb = demos.medical_fol_kb()
    kb.reason()
    q = ReasoningEngine.fol_parse(args.formula)
    print(f"formula : {__import__('reasoning_engine.fol.fol', fromlist=['x']).formula_to_str(q)}")
    print(f"KB stats: {len(kb.positive)} positive, {len(kb.negative)} negative facts")
    print(f"derived : {sorted(f'{p}{a}' for p, a in kb.positive)}")
    ans = kb.query(q, closed_world=args.closed_world)
    print(f"query   : {'TRUE' if ans is True else 'FALSE' if ans is False else 'UNKNOWN'}")


def cmd_modal(args):
    m = demos.iot_modal_model()
    f = ReasoningEngine.modal_parse(args.formula)
    print(m.describe())
    print(f"formula : {formula_to_str(f)}")
    print(m.evaluation_table([f]))
    print(f"satisfying worlds: {sorted(m.satisfying_worlds(f))}")
    print(f"valid in model   : {m.is_valid(f)}")


def cmd_defaults(_args):
    th = demos.robot_fleet_theory()
    print(f"Theory: {th.name} — {len(th.W)} W-formulas, {len(th.D)} defaults")
    exts = DE.find_all_extensions(th)
    print(f"Extensions found: {len(exts)}\n")
    for i, (kb, applied) in enumerate(exts, 1):
        names = [th.D[j].name for j in applied]
        print(f"E{i}: defaults={names}")
        print(f"    + {sorted(kb.positive)}")
        print(f"    - {sorted('~'+x for x in kb.negative)}")


def cmd_semnet(args):
    net = demos.medical_semnet()
    qa = NetworkQA(net)
    cmd = args.command
    if cmd == "report":
        _print_json(qa.report(args.node))
    elif cmd == "types":
        _print_json(qa.types_of(args.node))
    elif cmd == "properties":
        _print_json(qa.all_properties(args.node))
    elif cmd == "treats":
        _print_json(qa.related_by(args.node, SemanticNetwork.LINK_TREATS, "forward"))
    elif cmd == "treated-by":
        _print_json(qa.related_by(args.node, SemanticNetwork.LINK_TREATS, "backward"))
    elif cmd == "propagate":
        _print_json(net.marker_propagation([args.node], args.relation,
                                           args.direction))
    else:
        print(net.describe())
        print("subcommands: report|types|properties|treats|treated-by|propagate")


def cmd_dl(args):
    kb = demos.restaurant_dl()
    kb.reason()
    cmd = args.command
    if cmd == "instances":
        _print_json(kb.concept_instances(args.concept))
    elif cmd == "types":
        _print_json(kb.individual_types(args.individual))
    elif cmd == "instance-of":
        print(kb.instance_of(args.individual, args.concept))
    elif cmd == "subsumes":
        print(kb.subsumes(args.c1, args.c2))
    elif cmd == "fillers":
        _print_json(kb.fillers(args.individual, args.role))
    elif cmd == "summary":
        s = kb.summary()
        s.pop("concepts", None)
        _print_json(s)
    else:
        print("subcommands: instances|types|instance-of|subsumes|fillers|summary")


def main(argv=None):
    p = argparse.ArgumentParser(prog="reasoning_engine",
                                description="Unified reasoning engine CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo", help="run all built-in demos").set_defaults(fn=cmd_demo)

    s = sub.add_parser("sat", help="solve a DIMACS CNF file")
    s.add_argument("file")
    s.set_defaults(fn=cmd_sat)

    s = sub.add_parser("fol", help="query the medical FOL KB")
    s.add_argument("formula", help="e.g. 'aGrippe(alice)'")
    s.add_argument("--closed-world", action="store_true")
    s.set_defaults(fn=cmd_fol)

    s = sub.add_parser("modal", help="evaluate a modal formula on IoT model")
    s.add_argument("formula", help="e.g. '[]f -> <>m'")
    s.set_defaults(fn=cmd_modal)

    sub.add_parser("defaults", help="compute robot fleet extensions") \
        .set_defaults(fn=cmd_defaults)

    s = sub.add_parser("semnet", help="query the medical semantic network")
    s.add_argument("command")
    s.add_argument("node", nargs="?", default=None)
    s.add_argument("relation", nargs="?", default=None)
    s.add_argument("direction", nargs="?", default="forward",
                   choices=["forward", "backward"])
    s.add_argument("extra", nargs="*")
    s.set_defaults(fn=cmd_semnet)

    s = sub.add_parser("dl", help="query the restaurant DL KB")
    s.add_argument("command")
    s.add_argument("args", nargs="*")
    s.set_defaults(fn=cmd_dl)

    args = p.parse_args(argv)

    # adapt positional args for semnet/dl
    if args.cmd == "semnet":
        # node/relation/direction already parsed; 'extra' unused
        pass
    if args.cmd == "dl":
        # map positional args onto expected names
        mapping = {
            "instances": ("concept",),
            "types": ("individual",),
            "instance-of": ("individual", "concept"),
            "subsumes": ("c1", "c2"),
            "fillers": ("individual", "role"),
            "summary": (),
        }
        names = mapping.get(args.command, ())
        for n, v in zip(names, args.args):
            setattr(args, n, v)

    try:
        args.fn(args)
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
