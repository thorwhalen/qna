# SPDX-License-Identifier: MIT
"""``add``: write question candidates into a scope's ledger, as new records or as answers.

A candidate is a JSON object. With no ``target`` (or verb ``new``) it becomes a new record;
with ``target`` (a record id) and a verb, it updates that record:

- ``confirms``: append the answer; status becomes ``checked`` if it was ``answered``;
- ``answers``: append the answer; status becomes ``answered``, working answer the gist;
- ``contradicts``: append the answer; status becomes ``contradicted``;
- ``supersedes``: append the answer; working answer replaced, status ``answered``.

Every candidate needs a ``source`` (a link or an anchor): an answer nobody can re-open is not
recorded. These are the verbs ingest's proposals use for ``target_kind: questions``.

>>> import tempfile, pathlib
>>> d = pathlib.Path(tempfile.mkdtemp())
>>> [r] = add([{"question": "Is the stock count weekly?", "source": "notes.md#L3",
...             "raised": "2025-04-01, by an agent"}], ledger=d)
>>> r["id"], r["action"], sorted(p.name for p in d.iterdir())
('q-001', 'new', ['q-001-is-the-stock-count-weekly.md'])
>>> [r] = add([{"target": "q-001", "verb": "answers", "when": "2025-04-02", "who": "ada",
...             "gist": "yes, on Mondays", "source": "https://example.org/m/1"}], ledger=d)
>>> r["action"], 'Mondays' in (d / 'q-001-is-the-stock-count-weekly.md').read_text()
('answers', True)
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Iterable, Mapping
from pathlib import Path

from qna.record import STATUSES, Answer, parse_question, render_question, slugify

__all__ = ["VERBS", "add"]

VERBS = ("new", "answers", "confirms", "contradicts", "supersedes")
_QFILE = re.compile(r"^q-(\d{3,})-.*\.md$")
_META_KEYS = (
    "status",
    "working_answer",
    "confidence",
    "weight",
    "ask",
    "asked_of",
    "matters_for",
    "raised",
    "asked",
    "kind",
    "superseded_by",
    "valid_until",
    "related",
)


def _next_id(ledger: Path) -> str:
    nums = [int(m.group(1)) for f in ledger.glob("q-*.md") if (m := _QFILE.match(f.name))]
    return f"q-{(max(nums) + 1 if nums else 1):03d}"


def _find(ledger: Path, qid: str) -> Path:
    found = sorted(ledger.glob(f"{qid}-*.md")) or sorted(ledger.glob(f"{qid}.md"))
    if not found:
        raise KeyError(f"no record {qid!r} in {ledger}")
    return found[0]


def _answer(c: Mapping) -> Answer:
    src = str(c["source"])
    link = src if re.match(r"^[a-z]+:", src) else ""
    return Answer(
        when=c.get("when") or dt.date.today().isoformat(),
        who=c.get("who", "unknown"),
        gist=c.get("gist", ""),
        where=c.get("where", "source"),
        link=link or src,
    )


def add(candidates: Iterable[Mapping], *, ledger: str | Path, dry_run: bool = False) -> list[dict]:
    """Apply candidates to the ledger folder; return what was done (or would be, with ``dry_run``)."""
    ledger = Path(ledger).expanduser()
    out = []
    for c in candidates:
        if not c.get("source"):
            raise ValueError(f"candidate without a source: {dict(c)!r}")
        verb = c.get("verb") or ("new" if not c.get("target") else "answers")
        if verb not in VERBS:
            raise ValueError(f"verb must be one of {VERBS}, not {verb!r}")
        if verb == "new":
            if not c.get("question"):
                raise ValueError(f"a new record needs a 'question': {dict(c)!r}")
            qid = _next_id(ledger)
            meta = {"id": qid, "question": c["question"], "status": c.get("status", "open")}
            meta |= {k: str(c[k]) for k in _META_KEYS if c.get(k) and k != "status"}
            meta.setdefault("raised", f"{dt.date.today().isoformat()}, from {c['source']}")
            if meta["status"] not in STATUSES:
                raise ValueError(f"status must be one of {STATUSES}")
            answers = [_answer(c)] if c.get("gist") else []
            path = ledger / f"{qid}-{slugify(c['question'])}.md"
            if not dry_run:
                ledger.mkdir(parents=True, exist_ok=True)
                path.write_text(render_question(meta, basis=c.get("basis", ""), answers=answers))
            out.append({"id": qid, "action": "new", "path": str(path)})
            continue
        path = _find(ledger, c["target"])
        q = parse_question(path.read_text(), path=str(path))
        a = _answer(c)
        meta = dict(q.meta)
        if verb == "confirms" and q.status == "answered":
            meta["status"] = "checked"
        elif verb == "answers":
            meta["status"], meta["working_answer"] = "answered", a.gist or q.working_answer
        elif verb == "contradicts":
            meta["status"] = "contradicted"
        elif verb == "supersedes":
            meta["status"], meta["working_answer"] = "answered", a.gist
        new_text = _with_answer(path.read_text(), meta, a)
        if not dry_run:
            path.write_text(new_text)
        out.append({"id": q.id, "action": verb, "path": str(path)})
    return out


def _with_answer(text: str, meta: Mapping[str, str], a: Answer) -> str:
    """The file's text with its front matter replaced and ``a`` appended under ``## Answers``."""
    front_end = text.index("\n---", 3) + len("\n---")
    body = text[front_end:]
    keys = list(meta)
    front = "---\n" + "\n".join(f"{k}: {' '.join(str(meta[k]).split())}" for k in keys) + "\n---"
    m = re.search(r"^## Answers\s*$", body, re.M)
    if not m:
        body = body.rstrip() + "\n\n## Answers\n\n" + a.line() + "\n"
    else:
        nxt = re.search(r"^## ", body[m.end() :], re.M)
        cut = m.end() + (nxt.start() if nxt else len(body) - m.end())
        section = body[m.end() : cut].rstrip()
        body = (
            body[: m.end()]
            + section
            + ("\n" if section else "\n\n")
            + a.line()
            + "\n\n"
            + body[cut:].lstrip()
        )
    return front + body.rstrip() + "\n"
