> built 2026-12-23 13:36 UTC from 8b32177 (main) · qna 0.0.6. Details: build_info.json

# index.html.md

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


# api.html.md

# API reference

| [`qna`](_autosummary/qna.html.md#module-qna)   | qna: never ask a person a question that is already answered.   |
|-------------------------------------------------------------------|----------------------------------------------------------------|


# _autosummary/qna.html.md

# qna

qna: never ask a person a question that is already answered.

A Q&A ledger (one Markdown file per question, with its status and answers) and the lookup
every question-asking agent runs before it asks: `check` finds what a project’s sources
already hold about each draft question (question records, decisions, notes, transcripts), so
the agent asks only the gap, chases what was asked and never answered, and says so when it
revisits something on purpose.

```pycon
>>> from qna import check, parse_drafts
>>> callable(check), parse_drafts("Q1: Is the shop open on Sundays?")[0].label
(True, 'Q1')
```

### Functions

| [`add`](_autosummary/qna.html.md#qna.add)(candidates, \*, ledger[, dry_run])            | Apply candidates to the ledger folder; return what was done (or would be, with `dry_run`).                                                                                  |
|----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`check`](_autosummary/qna.html.md#qna.check)(drafts, \*[, scope, passages, k, embedder]) | What the scope (or the given passages) already holds about each draft question.                                                                                             |
| [`load_scope`](_autosummary/qna.html.md#qna.load_scope)(name_or_path)                          | Load a scope by name or path; with no qna scope file, fall back to an ingest profile.                                                                                       |
| [`parse_drafts`](_autosummary/qna.html.md#qna.parse_drafts)(text)                                | Draft questions from text: one per non-empty line (list markers and labels understood), or a JSON list of strings or of `{"text", "label"}` objects.                        |
| [`parse_question`](_autosummary/qna.html.md#qna.parse_question)(text, \*[, path])                  | Parse a question file's text.                                                                                                                                               |
| [`query_terms`](_autosummary/qna.html.md#qna.query_terms)(text, \*[, min_len])                  | The words of a question worth searching for, in order, each once.                                                                                                           |
| [`read_source`](_autosummary/qna.html.md#qna.read_source)(source, \*[, max_chars])              | The passages of one source.                                                                                                                                                 |
| [`read_sources`](_autosummary/qna.html.md#qna.read_sources)(sources, \*[, max_chars, skipped])   | The passages of several sources, each read once.                                                                                                                            |
| [`render_markdown`](_autosummary/qna.html.md#qna.render_markdown)(results, \*[, title])             | A report to read before asking: per draft, the hits and their hints, and a verdict line left for the asking agent to fill (one of: don't ask, chase, narrow, revisit, ask). |
| [`render_question`](_autosummary/qna.html.md#qna.render_question)(meta, \*[, basis, answers, ...])  | The text of a question file, front matter keys in the usual order.                                                                                                          |
| [`scopes_dir`](_autosummary/qna.html.md#qna.scopes_dir)()                                      | Where scopes are found by name: `$QNA_SCOPES`, else `~/.config/qna/scopes`.                                                                                                 |
| [`to_json`](_autosummary/qna.html.md#qna.to_json)(results)                                  | The results as JSON: a list of `{draft, hits, not_searched}`.                                                                                                               |

### Classes

| [`Answer`](_autosummary/qna.html.md#qna.Answer)(when, who, gist[, where, link])            | One answer line: when, who, where (a link), and its gist in brief.              |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`Draft`](_autosummary/qna.html.md#qna.Draft)(text[, label])                              | A question someone is about to ask, with an optional label (Q3, A-3).           |
| [`Finding`](_autosummary/qna.html.md#qna.Finding)(anchor, kind, heading, excerpt, score)    | One hit for a draft: where, what kind, an excerpt, and a hint from its record.  |
| [`Hit`](_autosummary/qna.html.md#qna.Hit)(passage, score[, legs])                       | A passage, its rank score (higher is closer) and which legs found it.           |
| [`Index`](_autosummary/qna.html.md#qna.Index)(passages, \*[, embedder])                   | An in-memory index of passages, searched one draft question at a time.          |
| [`Passage`](_autosummary/qna.html.md#qna.Passage)(anchor, text, kind[, heading, date, ...]) | A piece of a source that a search ranks: its text, where it is, and what it is. |
| [`Question`](_autosummary/qna.html.md#qna.Question)(meta[, body, answers, path])             | A question record: its front matter, its answers, and the rest of its body.     |
| [`Result`](_autosummary/qna.html.md#qna.Result)(draft[, hits, not_searched])               | A draft and what the scope already holds about it.                              |
| [`Scope`](_autosummary/qna.html.md#qna.Scope)(name, sources[, ledger])                    | A named set of sources, and where new question records go.                      |
| [`Source`](_autosummary/qna.html.md#qna.Source)(path[, kind, ref, label, audience, ...])   | A file or folder to read, with its kind, an optional git ref and a label.       |

### *class* qna.Answer(when, who, gist, where='', link='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One answer line: when, who, where (a link), and its gist in brief.

#### line()

The `## Answers` line for this answer.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* qna.Draft(text, label='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A question someone is about to ask, with an optional label (Q3, A-3).

### *class* qna.Finding(anchor, kind, heading, excerpt, score, hint='', date='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One hit for a draft: where, what kind, an excerpt, and a hint from its record.

### *class* qna.Hit(passage, score, legs='lexical')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A passage, its rank score (higher is closer) and which legs found it.

### *class* qna.Index(passages, `*`, embedder=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

An in-memory index of passages, searched one draft question at a time.

#### search(question, `*`, k=6, max_per_file=2)

The `k` closest passages, at most `max_per_file` from any one file.

`question` may be several wordings of one question (a list, or one string with
`||` between wordings): each is ranked, and the rankings are fused, so the person’s
words and the project’s own terms both count.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Hit`](_autosummary/qna.search.html.md#qna.search.Hit)]

### *class* qna.Passage(anchor, text, kind, heading='', date='', record=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A piece of a source that a search ranks: its text, where it is, and what it is.

### *class* qna.Question(meta, body='', answers=list(), path='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A question record: its front matter, its answers, and the rest of its body.

#### section(name)

The text under `## <name>`, without its heading or HTML comments.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### text()

What a search sees: the question, its working answer, its answers and basis.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* qna.Result(draft, hits=list(), not_searched=list())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A draft and what the scope already holds about it.

`not_searched` names the scope’s sources that could not be read, or not whole
(`<source>: <why>`): finding nothing says nothing about them.

### *class* qna.Scope(name, sources, ledger='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A named set of sources, and where new question records go.

#### *property* names_no_source *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the scope file names nothing to read (its ledger is read all the same).

### *class* qna.Source(path, kind='notes', ref='', label='', audience='private', exclude=(), repo='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A file or folder to read, with its kind, an optional git ref and a label.

### qna.add(candidates, `*`, ledger, dry_run=False)

Apply candidates to the ledger folder; return what was done (or would be, with `dry_run`).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### qna.check(drafts, `*`, scope=None, passages=None, k=8, embedder=None)

What the scope (or the given passages) already holds about each draft question.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Result`](_autosummary/qna.html.md#qna.Result)]

### qna.load_scope(name_or_path)

Load a scope by name or path; with no qna scope file, fall back to an ingest profile.

* **Return type:**
  [`Scope`](_autosummary/qna.scope.html.md#qna.scope.Scope)

### qna.parse_drafts(text)

Draft questions from text: one per non-empty line (list markers and labels understood),
or a JSON list of strings or of `{"text", "label"}` objects.

```pycon
>>> parse_drafts("Q1: Is the shop open on Sundays?\n- Who uses it?\n\n")
[Draft(text='Is the shop open on Sundays?', label='Q1'), Draft(text='Who uses it?', label='')]
>>> parse_drafts('[{"label": "A-3", "text": "Is the oven gas or electric?"}]')
[Draft(text='Is the oven gas or electric?', label='A-3')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Draft`](_autosummary/qna.html.md#qna.Draft)]

### qna.parse_question(text, `*`, path='')

Parse a question file’s text. Raises `ValueError` when it has no `question:` key.

* **Return type:**
  [`Question`](_autosummary/qna.record.html.md#qna.record.Question)

### qna.query_terms(text, `*`, min_len=3)

The words of a question worth searching for, in order, each once.

```pycon
>>> query_terms("Could you send two or three photos of the oven, so we can compare?")
['send', 'two', 'three', 'photos', 'oven', 'compare']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### qna.read_source(source, `*`, max_chars=1200)

The passages of one source.

Raises when the source could not be read, or not whole (after the passages that could be),
and when it holds no text file at all: a folder that is not mounted is often there and empty.
[`read_sources()`](_autosummary/qna.html.md#qna.read_sources) with `skipped=` collects the reasons instead of raising.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Passage`](_autosummary/qna.sources.html.md#qna.sources.Passage)]

### qna.read_sources(sources, `*`, max_chars=1200, skipped=None)

The passages of several sources, each read once.

A source that cannot be read, or not whole, does not stop the others: a line on stderr
names it, and the same line (`<source>: <why>`) is appended to `skipped` when a list
is given (complete once every passage has been taken).

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Passage`](_autosummary/qna.sources.html.md#qna.sources.Passage)]

### qna.render_markdown(results, `*`, title='Repeat check')

A report to read before asking: per draft, the hits and their hints, and a verdict line
left for the asking agent to fill (one of: don’t ask, chase, narrow, revisit, ask). Sources
that could not be read come first: a miss there is not “never asked”.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### qna.render_question(meta, `*`, basis='', answers=(), extra_sections='')

The text of a question file, front matter keys in the usual order.

```pycon
>>> text = render_question({"status": "open", "question": "Is the shop open on Sundays?", "id": "q-002"})
>>> text.splitlines()[:5]
['---', 'id: q-002', 'question: Is the shop open on Sundays?', 'status: open', '---']
>>> parse_question(text).question
'Is the shop open on Sundays?'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### qna.scopes_dir()

Where scopes are found by name: `$QNA_SCOPES`, else `~/.config/qna/scopes`.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### qna.to_json(results)

The results as JSON: a list of `{draft, hits, not_searched}`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### Modules

| [`record`](_autosummary/qna.record.html.md#module-qna.record)   | The question record: one Markdown file per question, front matter then free sections.   |
|-----------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`scope`](_autosummary/qna.scope.html.md#module-qna.scope)     | Scopes: which sources one project's (or person's) questions are checked against.        |
| [`search`](_autosummary/qna.search.html.md#module-qna.search)   | Ranking passages against a draft question: BM25 by default, an embedder when given one. |
| [`sources`](_autosummary/qna.sources.html.md#module-qna.sources) | Sources: where a scope's knowledge lives, read as passages a search can rank.           |


# _autosummary/qna.record.html.md

# qna.record

The question record: one Markdown file per question, front matter then free sections.

A record is a question someone could be asked, with what is known about its answer:

```default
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
```

The front matter is flat `key: value` lines, so a person can edit it and any tool can read
it with no dependency. Answers are lines under `## Answers` (`date · who · [where](link):
gist`), never a field, so a reply is appended, not merged. A record keeps every answer it
ever had: a newer one supersedes by being newer, and `superseded_by` points to another
record when the question itself was replaced.

```pycon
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
```

### Functions

| [`front_lines`](_autosummary/qna.record.html.md#qna.record.front_lines)(meta)                                | `key: value` lines, one per key: a value's line breaks become spaces.   |
|---------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`parse_question`](_autosummary/qna.record.html.md#qna.record.parse_question)(text, \*[, path])                 | Parse a question file's text.                                           |
| [`render_question`](_autosummary/qna.record.html.md#qna.record.render_question)(meta, \*[, basis, answers, ...]) | The text of a question file, front matter keys in the usual order.      |
| [`section_span`](_autosummary/qna.record.html.md#qna.record.section_span)(body, name)                         | Where the text under `## <name>` starts and ends in `body`, or `None`.  |
| [`slugify`](_autosummary/qna.record.html.md#qna.record.slugify)(text, \*[, max_words])                   | A short file-name slug from a question.                                 |

### Classes

| [`Answer`](_autosummary/qna.record.html.md#qna.record.Answer)(when, who, gist[, where, link])   | One answer line: when, who, where (a link), and its gist in brief.                  |
|-------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`Question`](_autosummary/qna.record.html.md#qna.record.Question)(meta[, body, answers, path])    | A question record: its front matter, its answers, and the rest of its body.         |
| [`Template`](_autosummary/qna.record.html.md#qna.record.Template)(fields, body)                   | A ledger's `_template.md`: the front-matter keys and the sections its records have. |

### *class* qna.record.Answer(when, who, gist, where='', link='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One answer line: when, who, where (a link), and its gist in brief.

#### line()

The `## Answers` line for this answer.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* qna.record.Question(meta, body='', answers=list(), path='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A question record: its front matter, its answers, and the rest of its body.

#### section(name)

The text under `## <name>`, without its heading or HTML comments.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### text()

What a search sees: the question, its working answer, its answers and basis.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* qna.record.Template(fields, body)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A ledger’s `_template.md`: the front-matter keys and the sections its records have.

Its text is placeholder prose, which must not be recorded as if it were true. So its body
keeps only the 

```
``
```

## \`\` headings and the comments, and the keys that say something about one question
(its working answer, when it was asked, what it matters for) keep no value. Any other key’s
value is the default for new records. The front matter is flat, as a record’s is.

```pycon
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

## Answers

<!-- one line per answer -->

## Checks
```

#### *classmethod* parse(text)

The template in `text`. Raises `ValueError` when it does not open with front matter.

* **Return type:**
  [`Template`](_autosummary/qna.record.html.md#qna.record.Template)

#### render(meta, `*`, basis='')

The text of a new record: the template’s keys, in its order and filled by `meta`, then the rest.

`ask` and `asked_of` are one key, written under the template’s name.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### qna.record.front_lines(meta)

`key: value` lines, one per key: a value’s line breaks become spaces.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### qna.record.parse_question(text, `*`, path='')

Parse a question file’s text. Raises `ValueError` when it has no `question:` key.

* **Return type:**
  [`Question`](_autosummary/qna.record.html.md#qna.record.Question)

### qna.record.render_question(meta, `*`, basis='', answers=(), extra_sections='')

The text of a question file, front matter keys in the usual order.

```pycon
>>> text = render_question({"status": "open", "question": "Is the shop open on Sundays?", "id": "q-002"})
>>> text.splitlines()[:5]
['---', 'id: q-002', 'question: Is the shop open on Sundays?', 'status: open', '---']
>>> parse_question(text).question
'Is the shop open on Sundays?'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### qna.record.section_span(body, name)

Where the text under `## <name>` starts and ends in `body`, or `None`.

```pycon
>>> body = "## Basis\nWhy.\n## Answers\n"
>>> body[slice(*section_span(body, "Basis"))]
'\nWhy.\n'
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`int`](https://docs.python.org/3/builtins/functions.html#int), [`int`](https://docs.python.org/3/builtins/functions.html#int)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### qna.record.slugify(text, `*`, max_words=6)

A short file-name slug from a question.

```pycon
>>> slugify("Is the rye loaf baked on Saturdays?")
'is-the-rye-loaf-baked-on'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/qna.scope.html.md

# qna.scope

Scopes: which sources one project’s (or person’s) questions are checked against.

A scope is a TOML file, written by hand and kept with the project’s private material (it
names private paths, so it never belongs in this package). It is found by name under
`$QNA_SCOPES` or `~/.config/qna/scopes/`, or given as a path.

A project that already has an `ingest` profile need not repeat it: `ingest_profile`
reads that profile’s `[[knowledge]]` and `[raw]` folders as sources (the profile is read
as data; `ingest` is never imported):

```default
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
```

```pycon
>>> import tempfile, pathlib
>>> d = pathlib.Path(tempfile.mkdtemp()).resolve()
>>> _ = (d / "s.toml").write_text('name = "demo"\n[[source]]\npath = "notes"\n')
>>> s = load_scope(str(d / "s.toml"))
>>> s.name, [x.path == str(d / "notes") for x in s.sources]
('demo', [True])
```

### Functions

| [`load_scope`](_autosummary/qna.scope.html.md#qna.scope.load_scope)(name_or_path)   | Load a scope by name or path; with no qna scope file, fall back to an ingest profile.   |
|-----------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`scopes_dir`](_autosummary/qna.scope.html.md#qna.scope.scopes_dir)()               | Where scopes are found by name: `$QNA_SCOPES`, else `~/.config/qna/scopes`.             |

### Classes

| [`Scope`](_autosummary/qna.scope.html.md#qna.scope.Scope)(name, sources[, ledger])   | A named set of sources, and where new question records go.   |
|-----------------------------------------------------------------------------------|--------------------------------------------------------------|

### *class* qna.scope.Scope(name, sources, ledger='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A named set of sources, and where new question records go.

#### *property* names_no_source *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the scope file names nothing to read (its ledger is read all the same).

### qna.scope.load_scope(name_or_path)

Load a scope by name or path; with no qna scope file, fall back to an ingest profile.

* **Return type:**
  [`Scope`](_autosummary/qna.scope.html.md#qna.scope.Scope)

### qna.scope.scopes_dir()

Where scopes are found by name: `$QNA_SCOPES`, else `~/.config/qna/scopes`.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)


# _autosummary/qna.search.html.md

# qna.search

Ranking passages against a draft question: BM25 by default, an embedder when given one.

The lexical leg is SQLite’s FTS5 (`bm25()`, Porter stemming), in memory, standard library
only. A semantic leg is a seam: pass `embedder`, any callable that maps a list of texts to a
list of vectors (a small local model such as `model2vec`, or `ir`’s embedders), and the
two rankings are fused by reciprocal rank. With no embedder, paraphrases that share no word
are missed; the shipped skill says so, and tells the agent to try a second wording.

```pycon
>>> from qna.sources import Passage
>>> ps = [Passage("a.md#L1", "The stock count runs every Monday.", "notes"),
...       Passage("b.md#L1", "Allergen notes are required on every recipe card.", "notes")]
>>> idx = Index(ps)
>>> [h.passage.anchor for h in idx.search("How often is the stock counted?", k=1)]
['a.md#L1']
```

### Functions

| [`query_terms`](_autosummary/qna.search.html.md#qna.search.query_terms)(text, \*[, min_len])   | The words of a question worth searching for, in order, each once.   |
|-------------------------------------------------------------------------------------|---------------------------------------------------------------------|

### Classes

| [`Hit`](_autosummary/qna.search.html.md#qna.search.Hit)(passage, score[, legs])     | A passage, its rank score (higher is closer) and which legs found it.   |
|----------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`Index`](_autosummary/qna.search.html.md#qna.search.Index)(passages, \*[, embedder]) | An in-memory index of passages, searched one draft question at a time.  |

### *class* qna.search.Hit(passage, score, legs='lexical')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A passage, its rank score (higher is closer) and which legs found it.

### *class* qna.search.Index(passages, `*`, embedder=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

An in-memory index of passages, searched one draft question at a time.

#### search(question, `*`, k=6, max_per_file=2)

The `k` closest passages, at most `max_per_file` from any one file.

`question` may be several wordings of one question (a list, or one string with
`||` between wordings): each is ranked, and the rankings are fused, so the person’s
words and the project’s own terms both count.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Hit`](_autosummary/qna.search.html.md#qna.search.Hit)]

### qna.search.query_terms(text, `*`, min_len=3)

The words of a question worth searching for, in order, each once.

```pycon
>>> query_terms("Could you send two or three photos of the oven, so we can compare?")
['send', 'two', 'three', 'photos', 'oven', 'compare']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]


# _autosummary/qna.sources.html.md

# qna.sources

Sources: where a scope’s knowledge lives, read as passages a search can rank.

A source is a file or folder, optionally read at a git ref (a branch not merged yet is often
where the newest answers sit). Each file becomes passages:

- a **question record** (front matter with `question:`) is one passage, the whole record;
- a **GitHub issue register** (`repo = "owner/name"`) gives one passage per issue;
- a **decision** (an ADR) is cut like any text, with its title in front of every heading path;
- any other Markdown or text file is cut into passages of a few paragraphs, each carrying its
  heading path and its first line number, so a hit points at `path#L<n>`.

```pycon
>>> import tempfile, pathlib
>>> d = pathlib.Path(tempfile.mkdtemp())
>>> _ = (d / "notes.md").write_text("# Call\n\n## Data\n\nThe stock count runs weekly.\n")
>>> [(pathlib.Path(p.anchor).name, p.heading) for p in read_source(Source(path=str(d)))]
[('notes.md#L5', 'Call > Data')]
```

### Functions

| [`read_source`](_autosummary/qna.sources.html.md#qna.sources.read_source)(source, \*[, max_chars])            | The passages of one source.                      |
|--------------------------------------------------------------------------------------------------|--------------------------------------------------|
| [`read_sources`](_autosummary/qna.sources.html.md#qna.sources.read_sources)(sources, \*[, max_chars, skipped]) | The passages of several sources, each read once. |

### Classes

| [`Passage`](_autosummary/qna.sources.html.md#qna.sources.Passage)(anchor, text, kind[, heading, date, ...])   | A piece of a source that a search ranks: its text, where it is, and what it is.   |
|------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`Source`](_autosummary/qna.sources.html.md#qna.sources.Source)(path[, kind, ref, label, audience, ...])     | A file or folder to read, with its kind, an optional git ref and a label.         |

### *class* qna.sources.Passage(anchor, text, kind, heading='', date='', record=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A piece of a source that a search ranks: its text, where it is, and what it is.

### *class* qna.sources.Source(path, kind='notes', ref='', label='', audience='private', exclude=(), repo='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A file or folder to read, with its kind, an optional git ref and a label.

### qna.sources.read_source(source, `*`, max_chars=1200)

The passages of one source.

Raises when the source could not be read, or not whole (after the passages that could be),
and when it holds no text file at all: a folder that is not mounted is often there and empty.
[`read_sources()`](_autosummary/qna.sources.html.md#qna.sources.read_sources) with `skipped=` collects the reasons instead of raising.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Passage`](_autosummary/qna.sources.html.md#qna.sources.Passage)]

### qna.sources.read_sources(sources, `*`, max_chars=1200, skipped=None)

The passages of several sources, each read once.

A source that cannot be read, or not whole, does not stop the others: a line on stderr
names it, and the same line (`<source>: <why>`) is appended to `skipped` when a list
is given (complete once every passage has been taken).

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Passage`](_autosummary/qna.sources.html.md#qna.sources.Passage)]


# ai-agents.html.md

# For AI agents

`qna` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `qna`

Before asking any person a question (a client, a colleague, a stakeholder, the owner), look up what is already known so nothing is asked twice; and keep the project’s Q&A ledger (one file per question, with status and answers). Use whenever you are about to draft questions for someone (an interview, a questionnaire, “questions for X”, an email or message that asks, an issue that asks, a call agenda, a “what we need from you” list), on “ask the client”, “check if we already asked”, “has X already answered”, “repeat check”, “don’t ask twice”, and when recording answers or extracting questions from a message, a meeting or an ADR.

```bash
gh skill install thorwhalen/qna qna --agent claude-code
```

Source: [`qna/data/skills/qna`](https://github.com/thorwhalen/qna/tree/HEAD/qna/data/skills/qna) (bundled with the pip package).

The bundled skills are also on disk after `pip install qna`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/qna/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`qna.md`](https://thorwhalen.github.io/qna/qna.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/qna/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-23 13:36 UTC** from commit 8b32177 on branch main, for **qna 0.0.6** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 8b32177c6fa4fdd63654f29f96eff272ed1779ab |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/qna        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/qna                                                                |
| Run          | 51345083132                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 8b32177c6fa4fdd63654f29f96eff272ed1779ab (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme pydata_sphinx_theme) |
| accent        | #844700                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.6, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/qna && cd qna
git checkout 8b32177c6fa4fdd63654f29f96eff272ed1779ab
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


