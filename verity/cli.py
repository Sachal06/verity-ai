"""Command line interface:  python -m verity <command>"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import model as modelmod
from .api import default_home
from .engine import Engine
from .store import Store


def _home(args) -> Path:
    return Path(args.home).resolve() if args.home else default_home()


def cmd_train(args) -> int:
    home = _home(args)
    extra = Store(home / "verity.db").feedback_rows() if args.with_feedback else None
    pipe, meta = modelmod.train(extra=extra)
    modelmod.save(pipe, meta, home / "model")
    m = meta["metrics"]
    print(f"Model {meta['version']} saved to {home / 'model'}")
    print(f"  train samples : {meta['train_samples']} (feedback: {meta['feedback_samples']})")
    print(f"  held-out test : accuracy={m['accuracy']}  macro-F1={m['macro_f1']}")
    print(f"  ML only       : scam precision={m['scam_precision']}  recall={m['scam_recall']}  F1={m['scam_f1']}")
    s = m["system"]
    print(f"  full system   : scam precision={s['scam_precision']}  recall={s['scam_recall']}  F1={s['scam_f1']}")
    return 0


def cmd_analyze(args) -> int:
    pipe, meta = modelmod.ensure_model(_home(args) / "model")
    result = Engine(pipe, meta).analyze(args.text, explain=args.explain)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_serve(args) -> int:
    import os
    import uvicorn
    if args.home:
        os.environ["VERITY_HOME"] = str(Path(args.home).resolve())
    uvicorn.run("verity.api:app", host=args.host, port=args.port)
    return 0


def cmd_stats(args) -> int:
    print(json.dumps(Store(_home(args) / "verity.db").stats(), indent=2))
    return 0


def cmd_workflow(args) -> int:
    from . import workflow
    csv = Path(args.csv) if args.csv else None
    print(workflow.report(workflow.run(csv_path=csv)))
    if csv:
        print(f"\nDataset table saved at {csv}")
    return 0


def cmd_realistic(args) -> int:
    from . import realistic
    pipe, meta = modelmod.ensure_model(_home(args) / "model")
    engine = Engine(pipe, meta)
    for title, rows in (("DEV (used while improving)", realistic.DEV), ("FINAL (seen after first look)", realistic.FINAL),
                        ("FINAL2 (seen after first look)", realistic.FINAL2),
                        ("FINAL3 (seen after first look)", realistic.FINAL3)):
        print(realistic.report(realistic.evaluate(engine, rows), title), "\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="verity", description=__doc__)
    p.add_argument("--home", help="data directory (default: ./verity_data or $VERITY_HOME)")
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("train", help="train (or retrain) the model")
    t.add_argument("--with-feedback", action="store_true", help="include user feedback")
    t.set_defaults(fn=cmd_train)
    sub.add_parser("retrain", help="alias: train with feedback").set_defaults(
        fn=cmd_train, with_feedback=True)

    a = sub.add_parser("analyze", help="analyse one message")
    a.add_argument("text")
    a.add_argument("--explain", action="store_true", help="include per-word impact")
    a.set_defaults(fn=cmd_analyze)

    s = sub.add_parser("serve", help="run API + dashboard")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(fn=cmd_serve)

    sub.add_parser("stats", help="print usage / drift statistics").set_defaults(fn=cmd_stats)

    sub.add_parser("realistic", help="score the model on hand-written realistic messages").set_defaults(fn=cmd_realistic)

    w = sub.add_parser("workflow", help="run the explicit six-step ML workflow and compare models")
    w.add_argument("--csv", help="load the dataset from this CSV, or create it there if missing")
    w.set_defaults(fn=cmd_workflow)

    args = p.parse_args(argv)
    return args.fn(args)
