# SPDX-License-Identifier: MIT
"""qna: never ask a person a question that is already answered.

A Q&A ledger (one Markdown file per question, with its status and answers) and the lookup
every question-asking agent runs before it asks: ``check`` finds what a project's sources
already hold about each draft question (question records, decisions, notes, transcripts), so
the agent asks only the gap, chases what was asked and never answered, and says so when it
revisits something on purpose.

>>> from qna import check, parse_drafts
>>> callable(check), parse_drafts("Q1: Is the shop open on Sundays?")[0].label
(True, 'Q1')
"""

from qna.add import VERBS, add
from qna.check import Draft, Finding, Result, check, parse_drafts, render_markdown, to_json
from qna.record import STATUSES, Answer, Question, parse_question, render_question
from qna.scope import Scope, load_scope, scopes_dir
from qna.search import Hit, Index, query_terms
from qna.sources import Passage, Source, read_source, read_sources

__all__ = [
    "STATUSES",
    "VERBS",
    "Answer",
    "Draft",
    "Finding",
    "Hit",
    "Index",
    "Passage",
    "Question",
    "Result",
    "Scope",
    "Source",
    "add",
    "check",
    "load_scope",
    "parse_drafts",
    "parse_question",
    "query_terms",
    "read_source",
    "read_sources",
    "render_markdown",
    "render_question",
    "scopes_dir",
    "to_json",
]
