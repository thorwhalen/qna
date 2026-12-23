# qna

Never ask a person a question that is already answered.

```bash
pip install qna
qna check myproject drafts.txt          # what the project already holds about each draft question
```

`drafts.txt` holds one question per line, optionally labelled (`Q1: …`), each ideally in two wordings: the person’s words, then the project’s own terms, joined by `||`. `qna check` ranks passages from everything the project’s scope names (question records, decisions, specifications, notes, transcripts, messages, even a git branch not merged yet) and prints, per draft, the closest hits with a hint: *answered in q-015*, *asked and never answered: chase*, *assumed, never confirmed*, *from a decision record*. Sources that could not be read are listed first as *not searched* (`not_searched` in the JSON). The asking agent then marks each draft **don’t ask**, **chase**, **narrow**, **revisit** or **ask**, and asks only the gap.

Standard library only (SQLite FTS5 for BM25). An optional semantic leg: `pip install qna[dense]`, then `--dense model2vec`.

## The ledger

One Markdown file per question, front matter then sections:

```markdown
---
id: q-015
question: Which day are deliveries made to the north shop?
status: answered
working_answer: Tuesday mornings
asked: 2025-03-04, https://example.org/threads/17
---

## Answers

- 2025-03-05 · lena · [email](https://example.org/mail/88): Tuesday mornings, before 9.
```

Statuses: `open`, `assumed`, `answered`, `checked`, `contradicted`, `superseded`, `retired`. Record answers with `qna add <scope> answers.json` (JSON in, JSON out; verbs `new`, `answers`, `confirms`, `contradicts`, `supersedes`). Every answer needs a source. New records take the shape of the ledger’s `_template.md` when it has one.

## Scopes

A scope says where a project’s knowledge lives: `~/.config/qna/scopes/<name>.toml`. With no scope file, `qna check <name>` reads the `ingest` profile of that name (its knowledge folders and raw records).

```toml
name = "myproject"
root = "~/work/myproject-hub"
ingest_profile = "myproject"     # optional

[ledger]
path = "docs/questions"

[[source]]
path = "docs/meetings"
kind = "notes"
exclude = ["drafts/*"]           # patterns relative to the source, also at a ref

[[source]]
path = "../shared-kb/docs"
kind = "kb"
ref = "answers-branch"           # a branch not merged yet
```

The ledger is read as a source too, so what `qna add` writes there is found without naming it twice.

## In Python

```python
from qna import check, render_markdown

results = check(["Which day are deliveries made? || north shop delivery rota"], scope="myproject")
print(render_markdown(results))
```

## For agents

The shipped skill (`qna/data/skills/qna/SKILL.md`) is the procedure every question-asking agent follows. `qna extract-spec` prints how to extract Q&A pairs (explicit and implicit) from a message, meeting or ADR. The design, and the research behind it (155 references), are in [docs/](docs/design.md).

## Commands

| command                      | does                                                                                               |
|------------------------------|----------------------------------------------------------------------------------------------------|
| `qna check SCOPE [DRAFTS]`   | lookup before asking; `--json`, `-k N`, `--out FILE`, `--dense model2vec`                          |
| `qna add SCOPE [CANDIDATES]` | apply JSON candidates to the ledger; `--dry-run`                                                   |
| `qna list SCOPE`             | the question records the scope holds                                                               |
| `qna sources SCOPE`          | the sources a scope reads, with passage counts (`-`: nothing could be read; `12+`: not read whole) |
| `qna extract-spec`           | the extraction procedure and candidate schema                                                      |
