---
name: qna
description: Before asking any person a question (a client, a colleague, a stakeholder, the owner), look up what is already known so nothing is asked twice; and keep the project's Q&A ledger (one file per question, with status and answers). Use whenever you are about to draft questions for someone (an interview, a questionnaire, "questions for X", an email or message that asks, an issue that asks, a call agenda, a "what we need from you" list), on "ask the client", "check if we already asked", "has X already answered", "repeat check", "don't ask twice", and when recording answers or extracting questions from a message, a meeting or an ADR.
---

# qna: ask only what is genuinely open

Repeating a question someone already answered costs their goodwill and says we did not read them. Every question for a person goes through `qna check` first. Last checked 2026-12-14.

## Before asking anything

1. **Write the drafts down**, one per line, labelled (`Q1: …`). Give each **two wordings joined by `||`**: the person's words, then the project's own terms (field names, decision names, the glossary's words). Paraphrases that share no word with the source are otherwise missed.
2. **Run** `qna check <scope> drafts.txt --out check.md` (scope: the project's name in `~/.config/qna/scopes/`, or its ingest profile). It returns, per draft, the closest passages from the project's question records, decisions, notes, transcripts and messages, with a hint when a record says *answered*, *asked and never answered*, or *assumed*.
3. **Read the hits, then give each draft a verdict** in the report:
   - **don't ask**: answered, or answerable from our own data or logs. Use the answer.
   - **chase**: asked before, never answered. Say so ("in March I asked …; still open"), never as new.
   - **narrow**: partly answered. Cite what they said (date, where) and ask only the gap.
   - **revisit**: answered, but you are asking again on purpose. Say that it revisits, and why.
   - **ask**: nothing relevant. Prefer a yes/no on a working answer over an open question.
4. **Check the dates.** An answer can be stale or superseded: a newer source wins, and an old answer becomes a confirmation ("on 3 March you said X: still right?").
5. **Say what was not searched** (channels not in the scope, e.g. a chat nobody filed, and the sources the report lists as not searched). A miss there is not "never asked".

The verdicts go in the draft's cover note to whoever sends it. When there is nothing to look in (no scope yet), say so in that note.

## After the answer arrives

Record it, with its source, so the next agent finds it: `qna add <scope> answers.json` (JSON in, JSON out). The verbs are `new`, `answers`, `confirms`, `contradicts` and `supersedes` (`references/record.md`). A question with no answer yet is recorded too, with `asked:` set, so it can be chased rather than re-asked.

## Extracting questions from what arrives

When a message, meeting, interview, annotation or ADR is absorbed (the `ingest` skill's tie-back step calls this), extract its Q&A pairs, including **implicit** ones: a decision or a statement answers a question nobody asked. The procedure and the candidate schema: `qna extract-spec` (`references/extract.md`).

## Limits

- `check` ranks passages, and the verdict is yours. Lexical search misses paraphrases with no shared word. `--dense model2vec` adds a semantic leg, but a second wording usually helps more.
- The ledger holds what was said, with a source. A record a client can read never carries private notes or other people's data.
