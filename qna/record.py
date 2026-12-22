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
    "Template",
    "front_lines",
    "parse_question",
    "render_question",
    "section_span",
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
_COMMENT_LINES = re.compile(r"^(## [^\n]*?|[ \t]*)<!--.*?-->", re.S | re.M)

# The file in a ledger folder that shows what its records look like. It is not a record.
TEMPLATE_FILE = "_template.md"

# The keys that say something about one question: a template's text for them is a placeholder.
_PER_QUESTION_KEYS = frozenset(
    ("id", "question", "status", "working_answer", "confidence", "matters_for", "raised", "asked")
    + ("superseded_by", "valid_until", "related", "source")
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
        span = section_span(self.body, name)
        return _COMMENT.sub("", self.body[slice(*span)]).strip() if span else ""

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
    front = front_lines({k: meta[k] for k in sorted(meta, key=_key_rank)})
    lines = "\n".join(a.line() for a in answers)
    out = f"---\n{front}\n---\n\n## Basis\n\n{basis.strip()}\n\n## Answers\n\n{lines}\n"
    if extra_sections.strip():
        out += "\n" + extra_sections.strip() + "\n"
    return out


def _sections(body: str) -> list[tuple[str, int, int, int]]:
    """Each ``## `` section: its title, where its heading starts, and where its text starts and ends.

    A line inside a comment is not a heading. Only a comment that opens a line, or on a
    heading, counts: a stray ``<!--`` in someone's prose hides nothing.
    """
    visible = _COMMENT_LINES.sub(lambda m: m[1] + " " * (len(m[0]) - len(m[1])), body)
    heads = list(re.finditer(r"^## (.*)$", visible, re.M))
    ends = [m.start() for m in heads[1:]] + [len(body)]
    return [(m[1].strip(), m.start(), m.end(), end) for m, end in zip(heads, ends, strict=False)]


def section_span(body: str, name: str) -> tuple[int, int] | None:
    """Where the text under ``## <name>`` starts and ends in ``body``, or ``None``.

    >>> body = "## Basis\\nWhy.\\n## Answers\\n"
    >>> body[slice(*section_span(body, "Basis"))]
    '\\nWhy.\\n'
    """
    return next(((start, end) for title, _, start, end in _sections(body) if title == name), None)


@dataclass(frozen=True)
class Template:
    """A ledger's ``_template.md``: the front-matter keys and the sections its records have.

    Its text is placeholder prose, which must not be recorded as if it were true. So its body
    keeps only the ``## `` headings and the comments, and the keys that say something about one question
    (its working answer, when it was asked, what it matters for) keep no value. Any other key's
    value is the default for new records. The front matter is flat, as a record's is.

    >>> t = Template.parse('''---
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
    ... ''')
    >>> print(t.render({"id": "q-004", "question": "Is rye in stock?", "status": "open", "asked_of": "ada"}))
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

    fields: Mapping[str, str]
    body: str

    @classmethod
    def parse(cls, text: str) -> Template:
        """The template in ``text``. Raises ``ValueError`` when it does not open with front matter."""
        m = _FRONT.match(text.lstrip("\ufeff \t\r\n"))
        if not m:
            raise ValueError(f"{TEMPLATE_FILE}: it must open with front matter between two '---' lines")
        lines = [line for line in m[1].splitlines() if not line.lstrip().startswith("#")]
        fields = {
            k: "" if k in _PER_QUESTION_KEYS else _without_comment(v)
            for k, v in _parse_front("\n".join(lines)).items()
        }
        parts = _COMMENT.findall(m[2][: _first_heading(m[2])])
        for title, at, _, end in _sections(m[2]):
            parts += [f"## {title}", *_COMMENT.findall(m[2][at:end])]
        return cls(fields=fields, body="\n\n".join(parts))

    def render(self, meta: Mapping[str, str], *, basis: str = "") -> str:
        """The text of a new record: the template's keys, in its order and filled by ``meta``, then the rest.

        ``ask`` and ``asked_of`` are one key, written under the template's name.
        """
        given = dict(meta)
        asks = [k for k in self.fields if k in _ASK_NAMES]
        asked = [given.pop(k) for k in _ASK_NAMES if k in given] if asks else []
        if asked:
            given |= dict.fromkeys(asks, next(filter(None, asked), ""))
        front = {k: given.pop(k, v) for k, v in self.fields.items()}
        front |= {k: given[k] for k in sorted(given, key=_key_rank)}
        body = self.body
        if basis.strip():
            if not section_span(body, "Basis"):
                at = _first_heading(body)
                body = f"{body[:at].rstrip()}\n\n## Basis\n\n{body[at:]}"
            at = section_span(body, "Basis")[1]  # after the section's comments
            body = f"{body[:at].rstrip()}\n\n{basis.strip()}\n\n{body[at:]}"
        return f"---\n{front_lines(front)}\n---\n\n{body.strip()}\n"


def _first_heading(body: str) -> int:
    return min((at for _, at, _, _ in _sections(body)), default=len(body))


def _without_comment(value: str) -> str:
    """A template's value without the ``# note`` or ``<!-- note -->`` after it."""
    if value[:1] in ("'", '"'):
        quoted = re.match(r"""("(?:\\.|[^"\\])*"|'(?:''|[^'])*')\s*(?:(?<=\s)#\s.*|<!--.*)?$""", value)
        return quoted[1] if quoted else value
    return re.sub(r"(^|\s+)#\s.*$", "", _COMMENT.sub("", value)).strip()


def _key_rank(key: str) -> int:
    return KEY_ORDER.index(key) if key in KEY_ORDER else len(KEY_ORDER)


def front_lines(meta: Mapping[str, str]) -> str:
    """``key: value`` lines, one per key: a value's line breaks become spaces."""
    return "\n".join(f"{k}: {' '.join(str(v).split())}".rstrip() for k, v in meta.items())
