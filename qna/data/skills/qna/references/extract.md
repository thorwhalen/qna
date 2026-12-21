# Extracting Q&A candidates from one text

Input: one text (a message, a thread, meeting notes, a transcript, an interview write-up, an annotated document, an ADR) with its **source anchor** (a link, or `<profile>:<record id>/<part file>` from ingest), the project, and the people in it.

Output: a JSON list of candidates for `qna add <scope> -` (or for ingest to turn into proposals with `target_kind: questions`).

## What to extract

1. **Questions asked** (explicit): who asked whom, the question in one sentence, and the answer if the text gives one.
2. **Answers given**, also to questions asked elsewhere. First run `qna check` on the question, so the answer attaches to the existing record (`target` + verb) instead of making a duplicate.
3. **Implicit questions**: a decision, a rule or a firm statement answers a question nobody asked ("the north shop takes deliveries on Tuesdays" answers "which day are deliveries made?"). An ADR's context and decision imply its question. Phrase the question as someone would ask it next time.
4. **Open points**: "to check", "not sure", "will get back to you", "TBD". Record them as `open` with `asked` set. They are what gets chased.

Skip small talk, anything about a person's health, beliefs or private life, and anything the reader of the ledger may not see.

## Candidate schema

```json
{"question": "Which day are deliveries made to the north shop?",
 "status": "answered",
 "working_answer": "Tuesday mornings",
 "asked_of": "lena",
 "when": "2025-03-05", "who": "lena",
 "gist": "Tuesday mornings, before 9",
 "source": "https://example.org/mail/88",
 "kind": "implicit",
 "verb": "new"}
```

To update an existing record, use `{"target": "q-015", "verb": "answers|confirms|contradicts|supersedes", "when", "who", "gist", "source"}`. Every candidate needs a `source`: an answer nobody can re-open is not recorded. `gist` is a paraphrase in a line, never a whole message body. `answers` appends the line and leaves the record's status and working answer alone, except on an `open` record with no working answer (then the gist becomes it and the status `answered`); add `status` or `working_answer` to the candidate to set them. A `source` is a bare link or anchor, optionally followed by a note in brackets (`https://… (Part 2)`); other text is kept as text.

## Quality bar

Precision over recall: a wrong "answered" suppresses a question that needed asking. When unsure whether a statement answers a question, record it with status `assumed` and name the doubt in `basis`.
