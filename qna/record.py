# SPDX-License-Identifier: MIT
"""The question record: one Markdown file per question, front matter then free sections.

A record is a question someone could be asked, with what is known about its answer::

    ---
    id: q-015
    question: Which day are deliveries made to the north shop?
    status: answered
    working_answer: Tuesday mornings
    asked_of: lena
    raised: 2025-03-02, by an agent, from the rota spreadsheet
    asked: 2025-03-04, https://example.org/threads/17
    ---

    ## Basis

    Why the working answer holds.

    ## Answers

    - 2025-03-05 · lena · [email](https://example.org/mail/88): Tuesday mornings, before 9.

The front matter is flat ``key: value`` lines, so a person can edit it and any tool can read
it with no dependency. Answers are lines under ``## Answers`` (``date · who · [where](link):
gist``), never a field, so a reply is appended, not merged. A record keeps every answer it
ever had: a newer one supersedes by being newer, and ``superseded_by`` points to another
record when the question itself was replaced.

>>> q = parse_question('''---
... id: q-001
... question: When does the oven get serviced?
... status: answered
... working_answer: Every January
... ---
...
... ## Answers
...
... - 2025-02-10 · ada · [notes](https://example.org/n#L3): every January.
... ''')
>>> q.id, q.status, q.answers[0].who, q.answers[0].when
('q-001', 'answered', 'ada', '2025-02-10')
>>> 'When does the oven get serviced?' in q.text()
True
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

__all__ = [
    "STATUSES",
    "Answer",
    "Question",
    "parse_question",
    "render_question",
    "slugify",
]

# open: no working answer, what depends on it waits. assumed: acted on, nobody confirmed.
# answered: someone who knows answered. checked: an independent source agrees.
# contradicted: sources disagree. superseded: replaced by another record. retired: no longer matters.
STATUSES = ("open", "contradicted", "assumed", "answered", "checked", "superseded", "retired")

_FRONT = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.S)
_ANSWER = re.compile(
    r"^-\s*(?P<when>\d{4}-\d{2}-\d{2})\s*·\s*(?P<who>[^·]+?)\s*·\s*"
    r"(?:\[(?P<where>[^\]]*)\]\((?P<link>[^)]*)\)\s*:?\s*)?(?P<gist>.*)$"
)
_COMMENT = re.compile(r"<!--.*?-->", re.S)

# Keys written first, in this order; any other key keeps its place after them.
KEY_ORDER = (
    "id",
    "question",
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
    "source",
)


@dataclass(frozen=True)
class Answer:
    """One answer line: when, who, where (a link), and its gist in brief."""

    when: str
    who: str
    gist: str
    where: str = ""
    link: str = ""

    def line(self) -> str:
        """The ``## Answers`` line for this answer."""
        if self.link:
            where = f"[{self.where or 'source'}]({self.link}): "
        elif self.where and self.where != "source":  # a source that is text, not a link
            where = f"({self.where}) "
        else:
            where = ""
        return f"- {self.when} · {self.who} · {where}{self.gist}"


@dataclass
class Question:
    """A question record: its front matter, its answers, and the rest of its body."""

    meta: dict[str, str]
    body: str = ""
    answers: list[Answer] = field(default_factory=list)
    path: str = ""

    @property
    def id(self) -> str:
        return self.meta.get("id", "")

    @property
    def question(self) -> str:
        return self.meta.get("question", "")

    @property
    def status(self) -> str:
        return self.meta.get("status", "open") or "open"

    @property
    def working_answer(self) -> str:
        return self.meta.get("working_answer", "")

    def section(self, name: str) -> str:
        """The text under ``## <name>``, without its heading or HTML comments."""
        m = re.search(rf"^## {re.escape(name)}\s*$(.*?)(?=^## |\Z)", self.body, re.M | re.S)
        return _COMMENT.sub("", m.group(1)).strip() if m else ""

    def text(self) -> str:
        """What a search sees: the question, its working answer, its answers and basis."""
        parts = [self.question, self.working_answer, self.meta.get("matters_for", "")]
        parts += [a.gist for a in self.answers]
        parts.append(self.section("Basis"))
        return "\n".join(p for p in parts if p)


def _parse_front(block: str) -> dict[str, str]:
    """Flat ``key: value`` lines; a line without a key continues the previous value."""
    meta: dict[str, str] = {}
    last = None
    for line in block.splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s?(.*)$", line)
        if m:
            last = m.group(1)
            meta[last] = m.group(2).strip()
        elif last and line.strip():
            meta[last] = (meta[last] + " " + line.strip()).strip()
    return meta


def parse_question(text: str, *, path: str = "") -> Question:
    """Parse a question file's text. Raises ``ValueError`` when it has no ``question:`` key."""
    m = _FRONT.match(text)
    if not m:
        raise ValueError(f"{path or 'text'}: no front matter")
    meta = _parse_front(m.group(1))
    if "question" not in meta:
        raise ValueError(f"{path or 'text'}: front matter has no 'question:' key")
    q = Question(meta=meta, body=m.group(2), path=path)
    for line in q.section("Answers").splitlines():
        a = _ANSWER.match(line.strip())
        if a:
            q.answers.append(
                Answer(
                    when=a["when"],
                    who=a["who"].strip(),
                    gist=a["gist"].strip(),
                    where=a["where"] or "",
                    link=a["link"] or "",
                )
            )
    return q


def slugify(text: str, *, max_words: int = 6) -> str:
    """A short file-name slug from a question.

    >>> slugify("Is the rye loaf baked on Saturdays?")
    'is-the-rye-loaf-baked-on'
    """
    words = re.findall(r"[a-z0-9]+", text.lower())
    return "-".join(words[:max_words]) or "question"


def render_question(
    meta: Mapping[str, str], *, basis: str = "", answers: Iterable[Answer] = (), extra_sections: str = ""
) -> str:
    """The text of a question file, front matter keys in the usual order.

    >>> text = render_question({"status": "open", "question": "Is the shop open on Sundays?", "id": "q-002"})
    >>> text.splitlines()[:5]
    ['---', 'id: q-002', 'question: Is the shop open on Sundays?', 'status: open', '---']
    >>> parse_question(text).question
    'Is the shop open on Sundays?'
    """
    keys = [k for k in KEY_ORDER if k in meta] + [k for k in meta if k not in KEY_ORDER]
    front = "\n".join(f"{k}: {' '.join(str(meta[k]).split())}" for k in keys)
    lines = "\n".join(a.line() for a in answers)
    out = f"---\n{front}\n---\n\n## Basis\n\n{basis.strip()}\n\n## Answers\n\n{lines}\n"
    if extra_sections.strip():
        out += "\n" + extra_sections.strip() + "\n"
    return out
