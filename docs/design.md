# qna design: never ask a person a question that is already answered

14 Dec 2026. Research: [part 1](research/2026-12-14-asking-once-rationale-faq-traceability.md) (design rationale, ADRs, FAQ mining and KCS, elicitation and traceability, organisational memory, registers; 85 references) and [part 2](research/2026-12-14-asking-once-dedup-memory-sufficiency.md) (duplicate-question retrieval, decomposition, clarifying questions, agent memory, extraction, temporal validity; 70 references).

## The failure it prevents

Questions get repeated when whoever drafts them starts from their own open points instead of from what the person has already said. Earlier answers are usually reachable, but they are spread over many documents and messages, none of them organised by question, and a "search first" rule written into a procedure helps only if the procedure is actually used.

So the design has to do three things. It puts the lookup at the moment of asking, searches everything that may hold an answer, and grows a question-keyed record so that later lookups are cheap and exact.

## The form: a question ledger, IBIS-lite

Research part 1 §7: capture failed historically because the people who recorded were not the ones who benefited, and lookup sat outside the moment of asking. Agents remove both problems: they record at no human cost, and the agent that asks is the one that must look. Full IBIS or QOC argument graphs cost too much to keep. What survives is:

- **a question record**: one canonical wording (variants found through search, not stored as duplicates), a status lifecycle, a working answer, and answers with provenance (who, when, where, a gist), newest last, never edited. Flat `key: value` front matter, so simple registers kept by hand are read in place;
- **IEEE 830's fields for an open item**: why it is open (`basis`), what it changes (`matters_for`), who can answer (`ask`), whether it was asked (`asked`);
- **decisions stay in ADRs**: an ADR is read as the answer to the question it implies, and nothing is copied out of it;
- **time**: answers carry their date; `valid_until` and `superseded_by` mark staleness and replacement (research part 2 §6, the bi-temporal model of Zep/Graphiti without the service). A stale answer turns a question into a confirmation ("on 3 March you said X: still right?").

## The lookup: `qna check`

1. The asking agent writes its drafts, each in **two wordings**: the person's words and the project's terms. This is the cheap form of query expansion (research part 2 §1–2): lexical search misses a paraphrase that shares no word, and the project's own terms are what its documents use. A small embedding model is the optional second leg; whether it adds anything over a second wording is to be measured per corpus.
2. `check` ranks passages from every source in the scope (question records, decisions, specifications, notes, transcripts, messages, git branches not merged yet) with SQLite FTS5 BM25 and Porter stemming. That is the standard library only, with no service and no index on disk. A semantic leg is a seam (`embedder=`), fused by reciprocal rank.
3. Hits carry hints from the records: *answered in q-N*, *asked and never answered: chase*, *assumed, never confirmed*, *from a decision record*. The report names the sources that could not be read, or not whole: a silent gap there would make "nothing found" look like "never asked".
4. **The verdict is the agent's** (research part 2 §1: judge sufficiency, not similarity; no global cosine threshold). It sorts each draft into don't ask, chase, narrow, revisit or ask, and cites what is known.

## Extraction and the record's growth

Every absorbed message, meeting, interview or annotation is a chance to extract Q&A pairs, explicit and implicit (`references/extract.md`). The `ingest` package owns the absorbing and calls this extraction in its tie-back step. Its candidates come back as proposals with the verbs `new`, `answers`, `confirms`, `contradicts` and `supersedes`, and `qna add` applies them. The work is split along one line: ingest owns the verbatim copy, its anchor and the gate, and qna owns the question record, the lookup and the extraction procedure. Neither imports the other; the contract is JSON on the command line.

## Where it is called (routing)

The lookup belongs at every place a question for a person is drafted or sent. The strongest place is a gate no agent can skip:

| Rung | Where | State |
|---|---|---|
| skill | `qna` skill (shipped here): "before asking anything" | this package |
| routed line | every skill that drafts questions for a person (a message, an issue, an interview, a register's own skill) | one line each |
| code gate | any send gate that holds outgoing messages for review, and any register of outbound asks: flag an ask that has no check report | per tool |
| data | a brief about a person that lists the questions asked of them and their answers | per tool |

## What is deliberately not here

- No LLM call inside `check`: the asking agent is the judge, and the package stays dependency-free.
- No database: the records are Markdown files in git, the index is rebuilt in memory per call. This is a few seconds for a few thousand passages.
- No project data: scopes and ledgers live with each project's private material.
