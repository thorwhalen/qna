# SPDX-License-Identifier: MIT
"""Scopes: which sources one project's (or person's) questions are checked against.

A scope is a TOML file, written by hand and kept with the project's private material (it
names private paths, so it never belongs in this package). It is found by name under
``$QNA_SCOPES`` or ``~/.config/qna/scopes/``, or given as a path.

A project that already has an ``ingest`` profile need not repeat it: ``ingest_profile``
reads that profile's ``[[knowledge]]`` and ``[raw]`` folders as sources (the profile is read
as data; ``ingest`` is never imported)::

    name = "example"
    root = "~/work/example-hub"          # relative paths resolve here (default: this file's folder)
    ingest_profile = "example"           # optional: also read ~/.config/ingest/profiles/example.toml

    [ledger]
    path = "docs/questions"              # where `qna add` writes new question records; read as a source too

    [[source]]
    path = "docs/meetings"
    kind = "notes"

    [[source]]
    repo = "example-org/asks"            # a GitHub repository whose issues are questions put to someone

    [[source]]
    path = "../shared-kb/docs/questions"
    kind = "questions"
    ref = "answers-branch"               # read a branch that is not merged yet
    audience = "shared"

>>> import tempfile, pathlib
>>> d = pathlib.Path(tempfile.mkdtemp()).resolve()
>>> _ = (d / "s.toml").write_text('name = "demo"\\n[[source]]\\npath = "notes"\\n')
>>> s = load_scope(str(d / "s.toml"))
>>> s.name, [x.path == str(d / "notes") for x in s.sources]
('demo', [True])
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from qna.sources import Source, matches_any

__all__ = ["Scope", "load_scope", "scopes_dir"]


def scopes_dir() -> Path:
    """Where scopes are found by name: ``$QNA_SCOPES``, else ``~/.config/qna/scopes``."""
    return Path(os.environ.get("QNA_SCOPES", "~/.config/qna/scopes")).expanduser()


def _ingest_profiles_dir() -> Path:
    return Path(os.environ.get("INGEST_PROFILES", "~/.config/ingest/profiles")).expanduser()


@dataclass(frozen=True)
class Scope:
    """A named set of sources, and where new question records go."""

    name: str
    sources: tuple[Source, ...]
    ledger: str = ""  # folder for new records; default: the first local `questions` source

    @property
    def names_no_source(self) -> bool:
        """Whether the scope file names nothing to read (its ledger is read all the same)."""
        return all(s == _ledger_source(self.ledger) for s in self.sources)

    def ledger_path(self) -> Path:
        if self.ledger:
            return Path(self.ledger)
        for s in self.sources:
            if s.kind == "questions" and not s.ref:
                return Path(s.path)
        raise ValueError(f"scope {self.name!r} has no [ledger] path and no local `questions` source")


def _resolve(root: Path, path: str) -> str:
    p = Path(path).expanduser()
    return str(p if p.is_absolute() else (root / p).resolve())


def _source(root: Path, d: dict, *, default_kind: str = "notes") -> Source:
    if d.get("repo"):  # a GitHub issue register
        return Source(
            path="",
            kind="issues",
            repo=d["repo"],
            label=d.get("label", ""),
            audience=d.get("audience", "shared"),
        )
    return Source(
        path=_resolve(root, d["path"]),
        kind=d.get("kind", default_kind),
        ref=d.get("ref", ""),
        label=d.get("label", d.get("description", "")),
        audience=d.get("audience", "private"),
        exclude=tuple(d.get("exclude", ())),
    )


# Files ingest writes about its records rather than records themselves: the generated index,
# the per-run digests and findings. The takeaways beside each record carry the same claims.
INGEST_GENERATED = ("INDEX.md", "*__digest.md", "*__findings.json")


def _from_ingest(name: str, *, generated: tuple[str, ...] = INGEST_GENERATED) -> list[Source]:
    """The sources an ingest profile names: its knowledge folders, then its raw records
    (without the files ingest generates about them, ``generated``)."""
    f = Path(name).expanduser()
    if not f.is_file():
        f = _ingest_profiles_dir() / f"{name}.toml"
    data = tomllib.loads(f.read_text())
    root = Path(data.get("root", f.parent)).expanduser()
    out = [_source(root, k) for k in data.get("knowledge", [])]
    if "raw" in data and data["raw"].get("path"):
        out.append(_source(root, {"path": data["raw"]["path"], "kind": "comms", "exclude": list(generated)}))
    return out


def _find(name_or_path: str) -> Path | None:
    p = Path(name_or_path).expanduser()
    if p.is_file():
        return p
    p = scopes_dir() / f"{name_or_path}.toml"
    return p if p.is_file() else None


def _ledger_source(ledger: str) -> Source:
    """The source a ledger is when no ``[[source]]`` covers it."""
    return Source(path=ledger, kind="questions", label="the ledger, named under [ledger] only")


# A record as `qna add` names it, to ask whether a source's patterns leave records out.
_A_RECORD = "q-001-a-question.md"


def _covers(source: Source, folder: str) -> bool:
    """Whether reading ``source`` reads the records that are written in ``folder``."""
    if source.ref or source.kind == "issues":
        return False
    path, target = Path(source.path).expanduser().resolve(), Path(folder).resolve()
    if target == path:
        return True
    if not target.is_relative_to(path):
        return False
    rel = target.relative_to(path)
    hidden = any(part.startswith(".") for part in rel.parts)
    return not hidden and not matches_any(rel / _A_RECORD, source.exclude)


def load_scope(name_or_path: str) -> Scope:
    """Load a scope by name or path; with no qna scope file, fall back to an ingest profile."""
    f = _find(name_or_path)
    if f is None:
        try:
            return Scope(name=name_or_path, sources=tuple(_from_ingest(name_or_path)))
        except FileNotFoundError:
            raise FileNotFoundError(
                f"no scope {name_or_path!r}: write {scopes_dir() / (name_or_path + '.toml')} "
                f"(or an ingest profile of that name); see `qna scope-help`"
            ) from None
    data = tomllib.loads(f.read_text())
    root = Path(data.get("root", f.parent)).expanduser()
    sources = [_source(root, s) for s in data.get("source", [])]
    if data.get("ingest_profile"):
        sources += _from_ingest(data["ingest_profile"])
    ledger = data.get("ledger", {}).get("path", "")
    if ledger:
        ledger = _resolve(root, ledger)
        if not any(_covers(s, ledger) for s in sources):
            sources.append(_ledger_source(ledger))
    return Scope(name=data.get("name", f.stem), sources=tuple(sources), ledger=ledger)
