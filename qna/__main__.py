# SPDX-License-Identifier: MIT
"""``qna`` on the command line.

qna check SCOPE [DRAFTS]       # DRAFTS: a file, or - / nothing for stdin; --json, -k N, --out F
qna add SCOPE [CANDIDATES]     # JSON list of candidates in, JSON list of actions out; --dry-run
qna list SCOPE                 # the question records the scope holds, one per line
qna sources SCOPE              # the sources a scope reads, with passage counts
qna extract-spec               # the extraction instructions and the candidate schema (for agents)
"""

from __future__ import annotations

import argparse
import json
import sys
from importlib.resources import files
from pathlib import Path

from qna.add import add
from qna.check import check, parse_drafts, render_markdown, to_json
from qna.scope import load_scope
from qna.sources import read_sources


def _read(arg: str | None) -> str:
    return sys.stdin.read() if arg in (None, "-") else Path(arg).expanduser().read_text()


def _embedder(name: str):
    if not name:
        return None
    if name == "model2vec":
        try:
            from model2vec import StaticModel
        except ImportError:
            sys.exit("qna: --dense model2vec needs `pip install model2vec` (or `pip install qna[dense]`)")
        model = StaticModel.from_pretrained("minishlab/potion-base-8M")
        return lambda texts: model.encode(list(texts)).tolist()
    sys.exit(f"qna: unknown embedder {name!r} (known: model2vec)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="qna", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="what the scope already holds about each draft question")
    c.add_argument("scope", help="a scope name (~/.config/qna/scopes), a path, or an ingest profile name")
    c.add_argument("drafts", nargs="?", help="file of draft questions (one per line, or JSON); - for stdin")
    c.add_argument("-k", type=int, default=8, help="hits per draft (default 8)")
    c.add_argument("--json", action="store_true", help="JSON instead of the Markdown report")
    c.add_argument("--dense", default="", help="add a semantic leg: model2vec")
    c.add_argument("--out", help="write the report here instead of stdout")
    c.add_argument("--title", default="Repeat check")
    a = sub.add_parser("add", help="apply JSON candidates (new records, answers) to the scope's ledger")
    a.add_argument("scope")
    a.add_argument("candidates", nargs="?", help="JSON file; - for stdin")
    a.add_argument("--dry-run", action="store_true")
    ls = sub.add_parser("list", help="the question records in the scope")
    ls.add_argument("scope")
    so = sub.add_parser("sources", help="the sources a scope reads, with passage counts")
    so.add_argument("scope")
    sub.add_parser("extract-spec", help="print the extraction instructions and candidate schema")
    args = ap.parse_args(argv)

    if args.cmd == "check":
        drafts = parse_drafts(_read(args.drafts))
        results = check(drafts, scope=args.scope, k=args.k, embedder=_embedder(args.dense))
        text = to_json(results) if args.json else render_markdown(results, title=args.title)
        if args.out:
            Path(args.out).expanduser().write_text(text + "\n")
            print(args.out)
        else:
            print(text)
    elif args.cmd == "add":
        scope = load_scope(args.scope)
        cands = json.loads(_read(args.candidates))
        print(
            json.dumps(
                add(
                    cands if isinstance(cands, list) else [cands],
                    ledger=scope.ledger_path(),
                    dry_run=args.dry_run,
                ),
                indent=2,
            )
        )
    elif args.cmd == "list":
        for p in read_sources(load_scope(args.scope).sources):
            if p.kind == "questions" and p.record:
                r = p.record
                print(f"{r['id']}\t{r['status']}\t{len(r['answers'])}\t{r['question']}")
    elif args.cmd == "sources":
        for s in load_scope(args.scope).sources:
            skipped: list[str] = []
            n = sum(1 for _ in read_sources([s], skipped=skipped))
            ref = f" @{s.ref}" if s.ref else ""
            count = (f"{n}+" if n else "-") if skipped else n
            print(f"{count:>6}  {s.kind:<10} {s.audience:<8} {s.repo or s.path}{ref}")
    elif args.cmd == "extract-spec":
        print((files("qna") / "data/skills/qna/references/extract.md").read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
