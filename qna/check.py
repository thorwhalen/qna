# SPDX-License-Identifier: MIT
"""``check``: before a question goes to a person, find what is already known about it.

For each draft question, ``check`` returns the closest passages from the scope's sources
(question records first among equals, then decisions, notes, transcripts), each with a
*hint* drawn from the record when there is one: answered, asked and never answered (chase),
assumed with a working answer, or decided. The verdict is the asking agent's, not this
function's: it reads the hits and marks each draft

- **don't ask**: answered (or answerable from our own data);
- **chase**: asked before and never answered: say so, do not ask as new;
- **narrow**: partly answered: cite what is known, ask only the gap;
- **revisit**: answered, but asked again on purpose: say that it revisits, and why;
- **ask**: nothing relevant found.

>>> from qna.sources import Passage
>>> ps = [Passage("q/q-003.md#L1", "When does the oven get serviced? Every January", "questions",
...               heading="q-003 When does the oven get serviced?",
...               record={"id": "q-003", "status": "answered", "asked": "", "answers": ["- 2025-02-10 · ada · x"]})]
>>> [r] = check(["When is the oven serviced?"], passages=ps)
>>> r.hits[0].hint
'answered in q-003 (1 answer, latest 2025-02-10): read it; ask only what it leaves open'
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field

from qna.scope import Scope, load_scope
from qna.search import Embedder, Hit, Index
from qna.sources import Passage, read_sources

__all__ = ["Draft", "Finding", "Result", "check", "parse_drafts", "render_markdown", "to_json"]

VERDICTS = ("don't ask", "chase", "narrow", "revisit", "ask")
_LABEL = re.compile(
    r"^\s*(?:[-*]|\d+[.)])?\s*\**(?P<label>[A-Za-z]{1,4}[-_.]?[A-Za-z]?\d{1,3}[a-z]?)\**\s*[.:)]\s+(?P<text>.+)$"
)
_LIST = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+")


@dataclass(frozen=True)
class Draft:
    """A question someone is about to ask, with an optional label (Q3, A-3)."""

    text: str
    label: str = ""


@dataclass(frozen=True)
class Finding:
    """One hit for a draft: where, what kind, an excerpt, and a hint from its record."""

    anchor: str
    kind: str
    heading: str
    excerpt: str
    score: float
    hint: str = ""
    date: str = ""


@dataclass
class Result:
    """A draft and what the scope already holds about it.

    ``not_searched`` names the scope's sources that could not be read, or not whole
    (``<source>: <why>``): finding nothing says nothing about them.
    """

    draft: Draft
    hits: list[Finding] = field(default_factory=list)
    not_searched: list[str] = field(default_factory=list)


def parse_drafts(text: str) -> list[Draft]:
    """Draft questions from text: one per non-empty line (list markers and labels understood),
    or a JSON list of strings or of ``{"text", "label"}`` objects.

    >>> parse_drafts("Q1: Is the shop open on Sundays?\\n- Who uses it?\\n\\n")
    [Draft(text='Is the shop open on Sundays?', label='Q1'), Draft(text='Who uses it?', label='')]
    >>> parse_drafts('[{"label": "A-3", "text": "Is the oven gas or electric?"}]')
    [Draft(text='Is the oven gas or electric?', label='A-3')]
    """
    s = text.strip()
    if s.startswith("["):
        items = json.loads(s)
        return [
            Draft(text=i, label="")
            if isinstance(i, str)
            else Draft(text=i["text"], label=str(i.get("label", "")))
            for i in items
        ]
    out = []
    for line in s.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = _LABEL.match(line)
        if m:
            out.append(Draft(text=m["text"].strip(), label=m["label"]))
        else:
            out.append(Draft(text=_LIST.sub("", line).strip()))
    return out


def _hint(p: Passage) -> str:
    r = p.record
    if p.kind == "questions" and r:
        n = len(r.get("answers") or [])
        status, qid = r.get("status", ""), r.get("id", "")
        if n:
            latest = max((re.findall(r"\d{4}-\d{2}-\d{2}", a) or [""])[0] for a in r["answers"])
            return (
                f"{status} in {qid} ({n} answer{'s' if n > 1 else ''}, latest {latest}): "
                f"read it; ask only what it leaves open"
            )
        if r.get("asked") and status not in ("answered", "checked", "retired"):
            return f"asked ({r['asked']}), no answer recorded in {qid}: chase, do not ask as new"
        if status in ("answered", "checked"):
            return f"{status} in {qid}: read it; ask only what it leaves open"
        if r.get("working_answer"):
            return f"{status} in {qid}, working answer never confirmed: ask as a yes/no on it"
        return f"{status} in {qid}, no working answer: the same question is already on record"
    if p.kind == "decision":
        return "from a decision record: read it; cite it, or say you are revisiting it"
    return ""


def _excerpt(text: str, *, chars: int = 280) -> str:
    one = " ".join(text.split())
    return one if len(one) <= chars else one[: chars - 1] + "…"


def check(
    drafts: Iterable[Draft | str],
    *,
    scope: Scope | str | None = None,
    passages: Sequence[Passage] | None = None,
    k: int = 8,
    embedder: Embedder | None = None,
) -> list[Result]:
    """What the scope (or the given passages) already holds about each draft question."""
    not_searched: list[str] = []
    if passages is None:
        if scope is None:
            raise ValueError("give a scope (name, path or Scope) or passages")
        sc = load_scope(scope) if isinstance(scope, str) else scope
        if sc.names_no_source:
            besides = " besides its ledger" if sc.sources else ""
            not_searched.append(f"scope {sc.name}: it names no source{besides}")
        passages = list(read_sources(sc.sources, skipped=not_searched))
    index = Index(passages, embedder=embedder)
    results = []
    for d in drafts:
        d = Draft(text=d) if isinstance(d, str) else d
        hits: list[Hit] = index.search(d.text, k=k)
        results.append(
            Result(
                draft=d,
                not_searched=list(not_searched),
                hits=[
                    Finding(
                        anchor=h.passage.anchor,
                        kind=h.passage.kind,
                        heading=h.passage.heading,
                        excerpt=_excerpt(h.passage.text),
                        score=h.score,
                        hint=_hint(h.passage),
                        date=h.passage.date,
                    )
                    for h in hits
                ],
            )
        )
    return results


def to_json(results: Sequence[Result]) -> str:
    """The results as JSON: a list of ``{draft, hits, not_searched}``."""
    return json.dumps(
        [asdict(r) for r in results],
        indent=2,
        ensure_ascii=False,
    )


def render_markdown(results: Sequence[Result], *, title: str = "Repeat check") -> str:
    """A report to read before asking: per draft, the hits and their hints, and a verdict line
    left for the asking agent to fill (one of: don't ask, chase, narrow, revisit, ask). Sources
    that could not be read come first: a miss there is not "never asked"."""
    lines = [
        f"# {title}",
        "",
        "Verdict per draft, to fill in after reading the hits: " + ", ".join(VERDICTS) + ".",
        "",
    ]
    not_searched = list(dict.fromkeys(s for r in results for s in r.not_searched))
    if not_searched:
        lines += [
            "**Not searched**, or not whole (so finding nothing is no answer about these):",
            "",
            *(f"- {s}" for s in not_searched),
            "",
        ]
    for n, r in enumerate(results, start=1):
        label = r.draft.label or str(n)
        lines += [f"## {label}. {r.draft.text}", "", "Verdict: _to fill_", ""]
        if not r.hits:
            lines += ["No passage shares a searchable word with this question. Try another wording.", ""]
            continue
        for h in r.hits:
            head = f" ({h.heading})" if h.heading else ""
            hint = f" **{h.hint}**" if h.hint else ""
            lines.append(f"- `{h.anchor}` [{h.kind}]{head}:{hint} {h.excerpt}")
        lines.append("")
    return "\n".join(lines)
