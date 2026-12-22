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
    "TEMPLATE_FILE",
    "Answer",
    "Question",
    "parse_question",
    "render_from_template",
    "render_question",
    "slugify",
    "template_fields",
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

# The file in a ledger folder that shows what its records look like. It is not a record.
TEMPLATE_FILE = "_template.md"

# What a template says for these is a placeholder, never a default: inherited, it would make a new
# record claim an answer, a date it was asked or a source that nobody gave.
_STATED_KEYS = frozenset(
    {"id", "question", "status", "working_answer", "raised", "asked", "superseded_by", "valid_until", "source"}
)
_ASK_NAMES = ("ask", "asked_of")  # two names for whom to ask; a record uses its template's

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
    front = _front_lines({k: meta[k] for k in sorted(meta, key=_key_rank)})
    lines = "\n".join(a.line() for a in answers)
    out = f"---\n{front}\n---\n\n## Basis\n\n{basis.strip()}\n\n## Answers\n\n{lines}\n"
    if extra_sections.strip():
        out += "\n" + extra_sections.strip() + "\n"
    return out


def _section_span(body: str, name: str) -> tuple[int, int] | None:
    """Where the text under ``## <name>`` starts and ends in ``body``, or ``None``."""
    m = re.search(rf"^## {re.escape(name)}[ \t]*$", body, re.M)
    if not m:
        return None
    following = re.search(r"^## ", body[m.end() :], re.M)
    return m.end(), m.end() + following.start() if following else len(body)


def _with_section(body: str, name: str, text: str) -> str:
    """``body`` with ``text`` under ``## <name>``; a missing section is added before the others."""
    span = _section_span(body, name)
    text = f"\n\n{text.strip()}\n\n" if text.strip() else "\n\n"
    if span:
        return body[: span[0]] + text + body[span[1] :]
    first = re.search(r"^## ", body, re.M)
    at = first.start() if first else len(body)
    return body[:at] + f"## {name}{text}" + body[at:]


def template_fields(template: str) -> dict[str, str]:
    """The front-matter keys of a ledger's template with their values, YAML comments left out.

    >>> template_fields("---\\nid: q-000\\n# who decides\\nweight: low   # or high\\n---\\n")
    {'id': 'q-000', 'weight': 'low'}
    """
    m = _FRONT.match(template)
    if not m:
        raise ValueError(f"{TEMPLATE_FILE}: no front matter")
    lines = [line for line in m.group(1).splitlines() if not line.lstrip().startswith("#")]
    return {k: re.sub(r"(^|\s+)#\s.*$", "", v) for k, v in _parse_front("\n".join(lines)).items()}


def render_from_template(template: str, meta: Mapping[str, str], *, basis: str = "") -> str:
    """The text of a new question file shaped like ``template``: its keys, in its order, and its sections.

    ``meta`` fills the template's keys, and its other keys follow them. A key ``meta`` lacks keeps
    the template's value, except those that state something about the question itself (its status,
    its working answer, when it was asked): those are written empty. ``ask`` and ``asked_of`` are
    one key, under the template's name. The ``## Answers`` section keeps only its comments.

    >>> print(render_from_template('''---
    ... id: q-000
    ... question: One sentence
    ... status: assumed
    ... working_answer: Our best guess
    ... weight: medium   # low, medium or high
    ... ask: lena
    ... ---
    ...
    ... ## Answers
    ...
    ... <!-- one line per answer -->
    ...
    ... ## Checks
    ... ''', {"id": "q-004", "question": "Is rye in stock?", "status": "open", "asked_of": "ada"}))
    ---
    id: q-004
    question: Is rye in stock?
    status: open
    working_answer:
    weight: medium
    ask: ada
    ---
    <BLANKLINE>
    ## Answers
    <BLANKLINE>
    <!-- one line per answer -->
    <BLANKLINE>
    ## Checks
    <BLANKLINE>
    """
    shape, body = template_fields(template), _FRONT.match(template).group(2)
    given = dict(meta)
    for name, other in (_ASK_NAMES, _ASK_NAMES[::-1]):
        if name in shape and other not in shape and other in given and name not in given:
            given[name] = given.pop(other)
    front = {k: given.pop(k, "" if k in _STATED_KEYS else v) for k, v in shape.items()}
    front |= {k: given[k] for k in sorted(given, key=_key_rank)}
    if basis.strip():
        body = _with_section(body, "Basis", basis)
    if span := _section_span(body, "Answers"):
        body = _with_section(body, "Answers", "\n".join(_COMMENT.findall(body[slice(*span)])))
    return f"---\n{_front_lines(front)}\n---\n\n{body.strip()}\n"


def _key_rank(key: str) -> int:
    return KEY_ORDER.index(key) if key in KEY_ORDER else len(KEY_ORDER)


def _front_lines(meta: Mapping[str, str]) -> str:
    """``key: value`` lines, one per key: a value's line breaks become spaces."""
    return "\n".join(f"{k}: {' '.join(str(v).split())}".rstrip() for k, v in meta.items())
