# SPDX-License-Identifier: MIT
"""Ranking passages against a draft question: BM25 by default, an embedder when given one.

The lexical leg is SQLite's FTS5 (``bm25()``, Porter stemming), in memory, standard library
only. A semantic leg is a seam: pass ``embedder``, any callable that maps a list of texts to a
list of vectors (a small local model such as ``model2vec``, or ``ir``'s embedders), and the
two rankings are fused by reciprocal rank. With no embedder, paraphrases that share no word
are missed; the shipped skill says so, and tells the agent to try a second wording.

>>> from qna.sources import Passage
>>> ps = [Passage("a.md#L1", "The stock count runs every Monday.", "notes"),
...       Passage("b.md#L1", "Allergen notes are required on every recipe card.", "notes")]
>>> idx = Index(ps)
>>> [h.passage.anchor for h in idx.search("How often is the stock counted?", k=1)]
['a.md#L1']
"""

from __future__ import annotations

import math
import re
import sqlite3
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from qna.sources import Passage

__all__ = ["Embedder", "Hit", "Index", "query_terms"]

Embedder = Callable[[Sequence[str]], Sequence[Sequence[float]]]

RRF_K = 60  # the usual reciprocal-rank-fusion constant
MAX_PER_FILE = 2  # hits from one file, so one long document does not fill the list

_STOP = frozenset(
    """a about above after again all also am an and any are as at be because been before being
    below between both but by can could did do does doing done down during each either else
    ever few for from further get gets had has have having he her here hers him his how i if in
    into is it its itself just let like may me might more most much must my need no nor not now
    of off on once one only or other our ours out over own per please same shall she should so
    some such than that the their theirs them then there these they this those through to too
    under until up us very via was we were what when where whether which while who whom whose
    why will with within without would yes yet you your yours could would want wants ask asks
    tell know think thing things way ways also really already still""".split()
)


def query_terms(text: str, *, min_len: int = 3) -> list[str]:
    """The words of a question worth searching for, in order, each once.

    >>> query_terms("Could you send two or three photos of the oven, so we can compare?")
    ['send', 'two', 'three', 'photos', 'oven', 'compare']
    """
    seen: dict[str, None] = {}
    for w in re.findall(r"[A-Za-z0-9_][A-Za-z0-9_'-]*", text.lower()):
        w = w.strip("'-_")
        if len(w) >= min_len and w not in _STOP:
            seen.setdefault(w, None)
    return list(seen)


@dataclass(frozen=True)
class Hit:
    """A passage, its rank score (higher is closer) and which legs found it."""

    passage: Passage
    score: float
    legs: str = "lexical"


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class Index:
    """An in-memory index of passages, searched one draft question at a time."""

    def __init__(self, passages: Iterable[Passage], *, embedder: Embedder | None = None):
        self.passages = list(passages)
        self._db = sqlite3.connect(":memory:")
        self._db.execute("CREATE VIRTUAL TABLE p USING fts5(heading, text, tokenize='porter unicode61')")
        self._db.executemany(
            "INSERT INTO p(rowid, heading, text) VALUES (?, ?, ?)",
            [(i, p.heading, p.text) for i, p in enumerate(self.passages)],
        )
        self._embedder = embedder
        self._vectors = None
        if embedder is not None and self.passages:
            self._vectors = list(embedder([f"{p.heading}\n{p.text}" for p in self.passages]))

    def _lexical(self, question: str, limit: int) -> list[tuple[int, float]]:
        terms = query_terms(question)
        if not terms:
            return []
        match = " OR ".join(f'"{t}"' for t in terms)
        rows = self._db.execute(
            "SELECT rowid, bm25(p, 2.0, 1.0) FROM p WHERE p MATCH ? ORDER BY bm25(p, 2.0, 1.0) LIMIT ?",
            (match, limit),
        ).fetchall()
        return [(rowid, -score) for rowid, score in rows]  # bm25(): lower is better

    def _dense(self, question: str, limit: int) -> list[tuple[int, float]]:
        if self._vectors is None:
            return []
        q = list(self._embedder([question]))[0]
        scored = sorted(((i, _cosine(q, v)) for i, v in enumerate(self._vectors)), key=lambda x: -x[1])
        return scored[:limit]

    def search(
        self, question: str | Sequence[str], *, k: int = 6, max_per_file: int = MAX_PER_FILE
    ) -> list[Hit]:
        """The ``k`` closest passages, at most ``max_per_file`` from any one file.

        ``question`` may be several wordings of one question (a list, or one string with
        ``||`` between wordings): each is ranked, and the rankings are fused, so the person's
        words and the project's own terms both count.
        """
        wordings = [question] if isinstance(question, str) else list(question)
        wordings = [w.strip() for x in wordings for w in x.split("||") if w.strip()]
        pool = max(50, 8 * k)
        runs = []
        for w in wordings:
            runs.append(("lexical", self._lexical(w, pool)))
            if self._vectors is not None:
                runs.append(("dense", self._dense(w, pool)))
        if len(runs) > 1:
            fused: dict[int, float] = {}
            legs: dict[int, set[str]] = {}
            for name, ranked in runs:
                for rank, (i, _) in enumerate(ranked):
                    fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + rank + 1)
                    legs.setdefault(i, set()).add(name)
            ranked = sorted(fused.items(), key=lambda x: -x[1])
            label = {i: "+".join(sorted(s)) for i, s in legs.items()}
        else:
            ranked = runs[0][1] if runs else []
            label = {i: "lexical" for i, _ in ranked}
        hits: list[Hit] = []
        per_file: dict[str, int] = {}
        for i, score in ranked:
            p = self.passages[i]
            f = p.anchor.split("#", 1)[0]
            if per_file.get(f, 0) >= max_per_file:
                continue
            per_file[f] = per_file.get(f, 0) + 1
            hits.append(Hit(passage=p, score=round(score, 4), legs=label[i]))
            if len(hits) >= k:
                break
        return hits
