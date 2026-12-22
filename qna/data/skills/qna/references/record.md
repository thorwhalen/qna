# The question record and the scope

## A record

One Markdown file per question, `q-NNN-<slug>.md`, in the project's ledger folder (a private repository, or a shared one the person can read: then nothing private goes in it).

```markdown
---
id: q-015
question: Which day are deliveries made to the north shop?
status: answered
working_answer: Tuesday mornings
confidence: high
weight: medium
ask: lena
matters_for: The delivery rota
raised: 2025-03-02, by an agent, from the rota spreadsheet
asked: 2025-03-04, https://example.org/threads/17
---

## Basis

Why the working answer holds, with dated evidence.

## Answers

- 2025-03-05 · lena · [email](https://example.org/mail/88): Tuesday mornings, before 9.

## Checks

- 2025-03-20 · against the delivery log: agrees.
```

Statuses: `open` (no working answer: what depends on it waits), `assumed` (acted on, unconfirmed), `answered`, `checked` (an independent source agrees), `contradicted`, `superseded` (see `superseded_by`), `retired`. Optional keys: `asked_of`, `kind` (`explicit`, `implicit`, `assumption`), `superseded_by`, `valid_until` (when an answer is expected to go stale), `related`, `source`.

Answers are lines, newest last, never edited: a later answer supersedes an earlier one by being later. This keeps both the time it was true and the time we learned it.

### The ledger's template

A ledger folder may hold a `_template.md`: a record with placeholder text. `qna add` then gives new records its shape: its front-matter keys in its order, and its `## ` sections with their comments (instructions go in a comment; any other text stays in the template). The value of a key such as `weight: medium` is the default for new records. Placeholder prose is never copied, since it would read (and be found) as if it were true: the sections start empty, and so do the keys about one question (`working_answer`, `confidence`, `matters_for`, `asked`, `superseded_by`, `valid_until`, `related`). A new record starts `open`. `ask` and `asked_of` are the same key, written under the template's name. No lookup reads a file named `_template.md`, in any source.

## A scope

`~/.config/qna/scopes/<name>.toml` (private: it names private paths):

```toml
name = "example"
root = "~/work/example-hub"
ingest_profile = "example"        # optional: also read the ingest profile's folders

[ledger]
path = "docs/questions"           # where `qna add` writes

[[source]]
path = "docs/meetings"
kind = "notes"                    # questions | decision | spec | kb | plan | focus | notes | transcript | comms

[[source]]
path = "../shared/docs"
kind = "kb"
ref = "answers-branch"            # read a git branch not merged yet
audience = "shared"
exclude = ["drafts/*"]
```

Any file with front matter holding `question:` is read as a record, wherever it sits. With no scope file, `qna check <name>` reads the ingest profile of that name.
