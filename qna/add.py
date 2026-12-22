# SPDX-License-Identifier: MIT
"""``add``: write question candidates into a scope's ledger, as new records or as answers.

A candidate is a JSON object. With no ``target`` (or verb ``new``) it becomes a new record;
with ``target`` (a record id) and a verb, it updates that record:

- ``confirms``: append the answer; status becomes ``checked`` if it was ``answered``;
- ``answers``: append the answer; the status and working answer change only when the
  candidate carries ``status`` or ``working_answer``, or the record is ``open`` with no
  working answer yet (then the gist is its first working answer and the status ``answered``);
- ``contradicts``: append the answer; status becomes ``contradicted``;
- ``supersedes``: append the answer; working answer replaced, status ``answered``.

A new record has the shape of the ledger's ``_template.md`` when there is one: its front matter
keys, in its order, and its sections.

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

from qna.record import (
    STATUSES,
    TEMPLATE_FILE,
    Answer,
    parse_question,
    render_from_template,
    render_question,
    slugify,
    template_fields,
)

__all__ = ["VERBS", "add"]

VERBS = ("new", "answers", "confirms", "contradicts", "supersedes")
_QFILE = re.compile(r"^q-(\d{3,})(?:-.*)?\.md$")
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
# What a candidate says about its answer or about itself: never a key of the record.
_CANDIDATE_KEYS = frozenset({"target", "verb", "gist", "who", "when", "where", "basis"})


def _next_id(ledger: Path, *, assigned: Iterable[str] = ()) -> str:
    """The next free id: after every file in the ledger and every id ``assigned`` earlier in a batch."""
    nums = [int(m.group(1)) for f in ledger.glob("q-*.md") if (m := _QFILE.match(f.name))]
    nums += [int(i.split("-")[1]) for i in assigned]
    return f"q-{(max(nums) + 1 if nums else 1):03d}"


_SOURCE_NOTE = re.compile(r"^(?P<link>.+?)\s+\((?P<note>[^()]+)\)$")
_SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*://", re.I)
_LINKISH = re.compile(r"^\S*[/#]\S*$|^\S+\.\w{1,5}$")  # a path, an anchor or a file name


def _split_source(src: str) -> tuple[str, str, str]:
    """A candidate's ``source`` as ``(link, note, prose)``.

    ``'https://x/spec.md (Part 2, A13)'`` is a link and its note; ``'notes.md#L3'`` a link;
    anything that does not look like a link or an anchor (``'Meeting with Ada (2025-03-01)'``)
    is ``prose``, kept as text rather than made into a broken link.
    """
    src = src.strip()
    m = _SOURCE_NOTE.match(src)
    link, note = (m["link"].strip(), m["note"].strip()) if m else (src, "")
    if _SCHEME.match(link) or _LINKISH.match(link):
        return _safe_link(link), note, ""
    return "", "", src


def _safe_link(link: str) -> str:
    """``link`` with the characters that end a markdown link target encoded."""
    return link.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def _check_status(status) -> str:
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}, not {status!r}")
    return status


def _find(ledger: Path, qid: str) -> Path:
    found = sorted(ledger.glob(f"{qid}-*.md")) or sorted(ledger.glob(f"{qid}.md"))
    if not found:
        raise KeyError(f"no record {qid!r} in {ledger}")
    return found[0]


def _answer(c: Mapping) -> Answer:
    link, note, prose = _split_source(str(c["source"]))
    return Answer(
        when=c.get("when") or dt.date.today().isoformat(),
        who=c.get("who", "unknown"),
        gist=c.get("gist", ""),
        where=c.get("where") or note or prose or "source",  # the note labels the link
        link=link,
    )


def add(candidates: Iterable[Mapping], *, ledger: str | Path, dry_run: bool = False) -> list[dict]:
    """Apply candidates to the ledger folder; return what was done (or would be, with ``dry_run``)."""
    ledger = Path(ledger).expanduser()
    out = []
    assigned: list[str] = []  # ids given earlier in this batch, so a dry run numbers them too
    template_path = ledger / TEMPLATE_FILE
    template = template_path.read_text() if template_path.is_file() else ""
    for c in candidates:
        if not c.get("source"):
            raise ValueError(f"candidate without a source: {dict(c)!r}")
        verb = c.get("verb") or ("new" if not c.get("target") else "answers")
        if verb not in VERBS:
            raise ValueError(f"verb must be one of {VERBS}, not {verb!r}")
        if verb == "new":
            if not c.get("question"):
                raise ValueError(f"a new record needs a 'question': {dict(c)!r}")
            qid = _next_id(ledger, assigned=assigned)
            assigned.append(qid)
            meta = {"id": qid, "question": c["question"], "status": c.get("status", "open")}
            meta |= {k: str(c[k]) for k in _META_KEYS if c.get(k) and k != "status"}
            link, note, prose = _split_source(str(c["source"]))
            origin = prose or link + (f" ({note})" if note else "")
            meta.setdefault("raised", f"{dt.date.today().isoformat()}, from {origin}")
            if meta["status"] not in STATUSES:
                raise ValueError(f"status must be one of {STATUSES}")
            answers = [_answer(c)] if c.get("gist") else []
            path = ledger / f"{qid}-{slugify(c['question'])}.md"
            text = _new_record(c, meta, answers, template=template)
            if not dry_run:
                ledger.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            out.append({"id": qid, "action": "new", "path": str(path)})
            continue
        path = _find(ledger, c["target"])
        q = parse_question(path.read_text(), path=str(path))
        a = _answer(c)
        meta = dict(q.meta)
        if verb == "confirms" and q.status == "answered":
            meta["status"] = "checked"
        elif verb == "answers":
            # An answer line; the record's own fields stay, unless the candidate gives them or
            # the record had no working answer yet (then the answer is its first one).
            first = q.status == "open" and not q.working_answer and bool(a.gist)
            if c.get("status"):
                meta["status"] = _check_status(c["status"])
            elif first:
                meta["status"] = "answered"
            if c.get("working_answer"):
                meta["working_answer"] = str(c["working_answer"])
            elif first:
                meta["working_answer"] = a.gist
        elif verb == "contradicts":
            meta["status"] = "contradicted"
        elif verb == "supersedes":
            meta["status"], meta["working_answer"] = "answered", a.gist
        new_text = _with_answer(path.read_text(), meta, a)
        if not dry_run:
            path.write_text(new_text)
        out.append({"id": q.id, "action": verb, "path": str(path)})
    return out


def _new_record(c: Mapping, meta: Mapping[str, str], answers: list[Answer], *, template: str) -> str:
    """The text of a new record: shaped like the ledger's ``template`` when it has one."""
    if not template:
        return render_question(meta, basis=c.get("basis", ""), answers=answers)
    # The template may have keys of its own; the candidate can fill those by name too.
    own = template_fields(template).keys() - _CANDIDATE_KEYS
    meta = {k: str(c[k]) for k in own if c.get(k)} | dict(meta)
    text = render_from_template(template, meta, basis=c.get("basis", ""))
    for a in answers:
        text = _with_answer(text, parse_question(text).meta, a)
    return text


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
