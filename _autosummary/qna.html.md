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

| [`add`](#qna.add)(candidates, \*, ledger[, dry_run])            | Apply candidates to the ledger folder; return what was done (or would be, with `dry_run`).                                                                                  |
|----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`check`](#qna.check)(drafts, \*[, scope, passages, k, embedder]) | What the scope (or the given passages) already holds about each draft question.                                                                                             |
| [`load_scope`](#qna.load_scope)(name_or_path)                          | Load a scope by name or path; with no qna scope file, fall back to an ingest profile.                                                                                       |
| [`parse_drafts`](#qna.parse_drafts)(text)                                | Draft questions from text: one per non-empty line (list markers and labels understood), or a JSON list of strings or of `{"text", "label"}` objects.                        |
| [`parse_question`](#qna.parse_question)(text, \*[, path])                  | Parse a question file's text.                                                                                                                                               |
| [`query_terms`](#qna.query_terms)(text, \*[, min_len])                  | The words of a question worth searching for, in order, each once.                                                                                                           |
| [`read_source`](#qna.read_source)(source, \*[, max_chars])              | The passages of one source.                                                                                                                                                 |
| [`read_sources`](#qna.read_sources)(sources, \*[, max_chars, skipped])   | The passages of several sources, each read once.                                                                                                                            |
| [`render_markdown`](#qna.render_markdown)(results, \*[, title])             | A report to read before asking: per draft, the hits and their hints, and a verdict line left for the asking agent to fill (one of: don't ask, chase, narrow, revisit, ask). |
| [`render_question`](#qna.render_question)(meta, \*[, basis, answers, ...])  | The text of a question file, front matter keys in the usual order.                                                                                                          |
| [`scopes_dir`](#qna.scopes_dir)()                                      | Where scopes are found by name: `$QNA_SCOPES`, else `~/.config/qna/scopes`.                                                                                                 |
| [`to_json`](#qna.to_json)(results)                                  | The results as JSON: a list of `{draft, hits, not_searched}`.                                                                                                               |

### Classes

| [`Answer`](#qna.Answer)(when, who, gist[, where, link])            | One answer line: when, who, where (a link), and its gist in brief.              |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`Draft`](#qna.Draft)(text[, label])                              | A question someone is about to ask, with an optional label (Q3, A-3).           |
| [`Finding`](#qna.Finding)(anchor, kind, heading, excerpt, score)    | One hit for a draft: where, what kind, an excerpt, and a hint from its record.  |
| [`Hit`](#qna.Hit)(passage, score[, legs])                       | A passage, its rank score (higher is closer) and which legs found it.           |
| [`Index`](#qna.Index)(passages, \*[, embedder])                   | An in-memory index of passages, searched one draft question at a time.          |
| [`Passage`](#qna.Passage)(anchor, text, kind[, heading, date, ...]) | A piece of a source that a search ranks: its text, where it is, and what it is. |
| [`Question`](#qna.Question)(meta[, body, answers, path])             | A question record: its front matter, its answers, and the rest of its body.     |
| [`Result`](#qna.Result)(draft[, hits, not_searched])               | A draft and what the scope already holds about it.                              |
| [`Scope`](#qna.Scope)(name, sources[, ledger])                    | A named set of sources, and where new question records go.                      |
| [`Source`](#qna.Source)(path[, kind, ref, label, audience, ...])   | A file or folder to read, with its kind, an optional git ref and a label.       |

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Hit`](qna.search.html.md#qna.search.Hit)]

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Result`](#qna.Result)]

### qna.load_scope(name_or_path)

Load a scope by name or path; with no qna scope file, fall back to an ingest profile.

* **Return type:**
  [`Scope`](qna.scope.html.md#qna.scope.Scope)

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Draft`](#qna.Draft)]

### qna.parse_question(text, `*`, path='')

Parse a question file’s text. Raises `ValueError` when it has no `question:` key.

* **Return type:**
  [`Question`](qna.record.html.md#qna.record.Question)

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
[`read_sources()`](#qna.read_sources) with `skipped=` collects the reasons instead of raising.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Passage`](qna.sources.html.md#qna.sources.Passage)]

### qna.read_sources(sources, `*`, max_chars=1200, skipped=None)

The passages of several sources, each read once.

A source that cannot be read, or not whole, does not stop the others: a line on stderr
names it, and the same line (`<source>: <why>`) is appended to `skipped` when a list
is given (complete once every passage has been taken).

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Passage`](qna.sources.html.md#qna.sources.Passage)]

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

| [`record`](qna.record.html.md#module-qna.record)   | The question record: one Markdown file per question, front matter then free sections.   |
|-----------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`scope`](qna.scope.html.md#module-qna.scope)     | Scopes: which sources one project's (or person's) questions are checked against.        |
| [`search`](qna.search.html.md#module-qna.search)   | Ranking passages against a draft question: BM25 by default, an embedder when given one. |
| [`sources`](qna.sources.html.md#module-qna.sources) | Sources: where a scope's knowledge lives, read as passages a search can rank.           |
