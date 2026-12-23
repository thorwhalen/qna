# SPDX-License-Identifier: MIT
"""Sources: where a scope's knowledge lives, read as passages a search can rank.

A source is a file or folder, optionally read at a git ref (a branch not merged yet is often
where the newest answers sit). Each file becomes passages:

- a **question record** (front matter with ``question:``) is one passage, the whole record;
- a **GitHub issue register** (``repo = "owner/name"``) gives one passage per issue;
- a **decision** (an ADR) is cut like any text, with its title in front of every heading path;
- any other Markdown or text file is cut into passages of a few paragraphs, each carrying its
  heading path and its first line number, so a hit points at ``path#L<n>``.

>>> import tempfile, pathlib
>>> d = pathlib.Path(tempfile.mkdtemp())
>>> _ = (d / "notes.md").write_text("# Call\\n\\n## Data\\n\\nThe stock count runs weekly.\\n")
>>> [(pathlib.Path(p.anchor).name, p.heading) for p in read_source(Source(path=str(d)))]
[('notes.md#L5', 'Call > Data')]
"""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import sys
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePath, PurePosixPath

from qna.record import TEMPLATE_FILE, parse_question

__all__ = ["KINDS", "Passage", "Source", "read_source", "read_sources"]

KINDS = (
    "questions",
    "issues",
    "decision",
    "spec",
    "kb",
    "plan",
    "focus",
    "notes",
    "transcript",
    "comms",
    "other",
)
TEXT_SUFFIXES = (".md", ".markdown", ".txt")
NO_TEXT_FILE = "no text file there"
DEFAULT_CHUNK_CHARS = 1200
_DATE = re.compile(r"(20\d{2}-\d{2}-\d{2})")


@dataclass(frozen=True)
class Source:
    """A file or folder to read, with its kind, an optional git ref and a label."""

    path: str
    kind: str = "notes"
    ref: str = ""  # a git ref (branch, tag, commit) to read instead of the working tree
    label: str = ""
    audience: str = "private"  # private | shared | public: who may read what this source holds
    exclude: tuple[str, ...] = ()  # glob patterns, relative to path
    repo: str = ""  # owner/name of a GitHub repository whose issues are a question register (kind "issues")


@dataclass(frozen=True)
class Passage:
    """A piece of a source that a search ranks: its text, where it is, and what it is."""

    anchor: str  # path#L<line>, with @<ref> after the path when read from a git ref
    text: str
    kind: str
    heading: str = ""
    date: str = ""
    record: dict = field(default_factory=dict)  # for question records: id, status, asked, answers


def _git_root(path: Path) -> Path:
    out = subprocess.run(
        ["git", "-C", str(path if path.is_dir() else path.parent), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=True,
    )
    return Path(out.stdout.strip())


def _composed(name: str) -> str:
    return unicodedata.normalize("NFC", name)


def matches_any(rel: PurePath, patterns: Iterable[str]) -> bool:
    """Whether one of the glob ``patterns`` of a source's ``exclude`` leaves ``rel`` out."""
    return any(rel.match(g) for g in patterns)


def _files_at_ref(path: Path, ref: str, *, exclude: tuple[str, ...] = ()) -> Iterator[tuple[str, str]]:
    """(path, text) for each text file under ``path`` at git ``ref``, or for ``path`` when it is a file there."""
    root = _git_root(path)
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    rel = "" if rel == "." else rel
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "-z", "--name-only", ref, "--", rel or "."],
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=True,
    ).stdout.split("\0")
    names = [name for name in listed if name]
    if rel and not names:
        raise FileNotFoundError(f"no such file or folder at {ref}")
    # macOS may hand over a path with its accents decomposed, where git has them composed
    is_file = [_composed(name) for name in names] == [_composed(rel)]
    if not is_file:  # a file named as the source is read whatever its suffix
        names = [name for name in names if name.endswith(TEXT_SUFFIXES)]
        if not names:
            raise FileNotFoundError(NO_TEXT_FILE)
        depth = len(PurePosixPath(rel).parts)

        def wanted(name: str) -> bool:
            parts = PurePosixPath(name).parts
            return parts[-1] != TEMPLATE_FILE and not matches_any(PurePosixPath(*parts[depth:]), exclude)

        names = list(filter(wanted, names))
    # the name as git gave it: on macOS git composes the accents of its arguments, and misses it
    as_named = {**os.environ, "GIT_CONFIG_COUNT": "1"}
    as_named |= {"GIT_CONFIG_KEY_0": "core.precomposeunicode", "GIT_CONFIG_VALUE_0": "false"}
    for name in names:
        text = subprocess.run(
            ["git", "-C", str(root), "show", f"{ref}:{name}"],
            env=as_named,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        ).stdout
        # a name that is not UTF-8 is shown as well as it can be: a report must be printable
        yield str(root / name.encode("utf-8", "surrogateescape").decode("utf-8", "replace")), text


def _files(source: Source) -> Iterator[tuple[str, str]]:
    """(path, text) for each text file of a source.

    What can be read is yielded first; then an ``OSError`` says what could not be, so that no
    caller takes a source for read when it was not, or not whole. A link to a file is followed
    (one that leads nowhere counts as unread); a link to a folder is not.
    """
    path = Path(source.path).expanduser()
    if source.ref:
        yield from _files_at_ref(path, source.ref, exclude=source.exclude)
        return
    if path.is_file():
        yield str(path), path.read_text(errors="replace")
        return
    if not path.is_dir():
        raise FileNotFoundError("no such file or folder")
    unread: list[OSError] = []

    def refused(e: OSError) -> None:
        # silent only when the patterns leave out whatever text file the folder may hold
        folder = Path(e.filename).relative_to(path)
        if not all(matches_any(folder / f"\0{suffix}", source.exclude) for suffix in TEXT_SUFFIXES):
            unread.append(e)

    found = []
    for folder, subfolders, names in os.walk(path, onerror=refused):
        subfolders[:] = [d for d in subfolders if not d.startswith(".")]
        found += [Path(folder) / n for n in names if n.endswith(TEXT_SUFFIXES) and not n.startswith(".")]
    for f in sorted(found):
        if f.name == TEMPLATE_FILE or matches_any(f.relative_to(path), source.exclude):
            continue
        try:
            if not stat.S_ISREG(f.stat().st_mode):  # is_file() hides a refusal from Python 3.14 on
                continue
            text = f.read_text(errors="replace")
        except OSError as e:
            unread.append(e)
            continue
        yield str(f), text
    if unread:
        more = f" (and {len(unread) - 1} more)" if len(unread) > 1 else ""
        raise OSError(f"not read whole: {unread[0]}{more}")
    if not found:
        raise FileNotFoundError(NO_TEXT_FILE)


def _chunks(text: str, *, max_chars: int) -> Iterator[tuple[int, str, str]]:
    """(first line number, heading path, text) for runs of paragraphs under one heading."""
    headings: list[tuple[int, str]] = []
    buf: list[str] = []
    start = 0
    size = 0

    def heading_path() -> str:
        return " > ".join(h for _, h in headings)

    def flush():
        nonlocal buf, size
        body = "\n".join(buf).strip()
        if body:
            yield start, heading_path(), body
        buf, size = [], 0

    in_fence = False
    for n, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        h = None if in_fence else re.match(r"^(#{1,6})\s+(.*)$", line)
        if h:
            yield from flush()
            level = len(h.group(1))
            headings = [x for x in headings if x[0] < level] + [(level, h.group(2).strip())]
            continue
        if not buf and not line.strip():
            continue
        if not buf:
            start = n
        # a long run breaks at a blank line (or at any line once well over the limit)
        if size > max_chars and (not line.strip() or size > 2 * max_chars):
            yield from flush()
            if not line.strip():
                continue
            start = n
        buf.append(line)
        size += len(line) + 1
    yield from flush()


def _anchor(file: str, ref: str, line: int) -> str:
    return f"{file}@{ref}#L{line}" if ref else f"{file}#L{line}"


def _gh_issues(repo: str) -> list[dict]:
    """Every issue of ``repo`` (open and closed) with its comments, through the GitHub CLI."""
    out = subprocess.run(
        [
            "gh",
            "issue",
            "list",
            "-R",
            repo,
            "--state",
            "all",
            "--limit",
            "1000",
            "--json",
            "number,title,body,state,createdAt,closedAt,url,comments",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out or "[]")


def issue_passages(issues: Iterable[dict], *, repo: str) -> Iterator[Passage]:
    """One passage per issue of a question register: the title is the question, the body and
    comments the rest. An open issue is a question asked and not yet answered; a closed one
    was answered (or dropped) and its comments say how.

    >>> [p] = issue_passages([{"number": 4, "title": "Is the oven gas or electric?", "body": "",
    ...     "state": "OPEN", "createdAt": "2025-03-01T10:00:00Z", "url": "https://example.org/i/4",
    ...     "comments": []}], repo="acme/asks")
    >>> p.anchor, p.record["status"], p.record["asked"]
    ('https://example.org/i/4', 'open', '2025-03-01, https://example.org/i/4')
    """
    for i in issues:
        comments = i.get("comments") or []
        answers = [
            f"- {c.get('createdAt', '')[:10]} · {(c.get('author') or {}).get('login', '?')} · "
            f"{' '.join((c.get('body') or '').split())[:200]}"
            for c in comments
        ]
        closed = i.get("state", "").upper() == "CLOSED"
        record = {
            "id": f"{repo}#{i['number']}",
            "question": i["title"],
            "status": "answered" if closed else "open",
            "asked": f"{i.get('createdAt', '')[:10]}, {i.get('url', '')}",
            "working_answer": "",
            "answers": answers if closed else [],
        }
        text = "\n".join([i["title"], i.get("body") or ""] + [c.get("body") or "" for c in comments])
        yield Passage(
            anchor=i.get("url") or f"{repo}#{i['number']}",
            text=text,
            kind="questions",
            heading=f"{repo}#{i['number']} {i['title']}",
            date=i.get("createdAt", "")[:10],
            record=record,
        )


def read_source(source: Source, *, max_chars: int = DEFAULT_CHUNK_CHARS) -> Iterator[Passage]:
    """The passages of one source.

    Raises when the source could not be read, or not whole (after the passages that could be),
    and when it holds no text file at all: a folder that is not mounted is often there and empty.
    :func:`read_sources` with ``skipped=`` collects the reasons instead of raising.
    """
    if source.kind == "issues":
        yield from issue_passages(_gh_issues(source.repo), repo=source.repo)
        return
    for file, text in _files(source):
        m = _DATE.search(Path(file).name)
        date = m.group(1) if m else ""
        if text.startswith("---"):
            try:
                q = parse_question(text, path=file)
            except ValueError:
                q = None
            if q is not None:
                record = {
                    "id": q.id,
                    "status": q.status,
                    "asked": q.meta.get("asked", ""),
                    "working_answer": q.working_answer,
                    "question": q.question,
                    "answers": [a.line() for a in q.answers],
                }
                yield Passage(
                    anchor=_anchor(file, source.ref, 1),
                    text=q.text(),
                    kind="questions",
                    heading=f"{q.id} {q.question}".strip(),
                    date=date,
                    record=record,
                )
                continue
        title = ""
        if source.kind == "decision":
            # a decision answers a question even when none was asked: keep its title on every passage
            title = next(
                (ln.lstrip("# ").strip() for ln in text.splitlines() if ln.startswith("#")), Path(file).stem
            )
        for line, heading, body in _chunks(text, max_chars=max_chars):
            if title and not heading.startswith(title):
                heading = f"{title} > {heading}" if heading else title
            yield Passage(
                anchor=_anchor(file, source.ref, line),
                text=body,
                kind=source.kind,
                heading=heading,
                date=date,
            )


def read_sources(
    sources, *, max_chars: int = DEFAULT_CHUNK_CHARS, skipped: list[str] | None = None
) -> Iterator[Passage]:
    """The passages of several sources, each read once.

    A source that cannot be read, or not whole, does not stop the others: a line on stderr
    names it, and the same line (``<source>: <why>``) is appended to ``skipped`` when a list
    is given (complete once every passage has been taken).
    """
    seen: set[tuple[str, str]] = set()
    anchors: set[str] = set()  # a file inside two overlapping sources is ranked once, from the first
    for s in sources:
        key = (s.repo, "") if s.kind == "issues" else (str(Path(s.path).expanduser().resolve()), s.ref)
        if key in seen:
            continue
        seen.add(key)
        try:
            for p in read_source(s, max_chars=max_chars):
                if p.anchor not in anchors:
                    anchors.add(p.anchor)
                    yield p
        except (subprocess.CalledProcessError, OSError, ValueError) as e:
            # one unreadable source (a branch since deleted, a missing folder, no gh) must not
            # stop the lookup; say which one was skipped so the report can name it as not searched
            where = s.repo or f"{s.path}{'@' + s.ref if s.ref else ''}"
            detail = (getattr(e, "stderr", "") or str(e)).strip().splitlines()[:1]
            line = f"{where}: {detail[0] if detail else e}"
            if skipped is not None:
                skipped.append(line)
            print(f"qna: skipped source, or part of it: {line}", file=sys.stderr)
