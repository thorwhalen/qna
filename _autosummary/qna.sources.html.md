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

| [`read_source`](#qna.sources.read_source)(source, \*[, max_chars])            | The passages of one source.                      |
|--------------------------------------------------------------------------------------------------|--------------------------------------------------|
| [`read_sources`](#qna.sources.read_sources)(sources, \*[, max_chars, skipped]) | The passages of several sources, each read once. |

### Classes

| [`Passage`](#qna.sources.Passage)(anchor, text, kind[, heading, date, ...])   | A piece of a source that a search ranks: its text, where it is, and what it is.   |
|------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`Source`](#qna.sources.Source)(path[, kind, ref, label, audience, ...])     | A file or folder to read, with its kind, an optional git ref and a label.         |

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
[`read_sources()`](#qna.sources.read_sources) with `skipped=` collects the reasons instead of raising.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Passage`](#qna.sources.Passage)]

### qna.sources.read_sources(sources, `*`, max_chars=1200, skipped=None)

The passages of several sources, each read once.

A source that cannot be read, or not whole, does not stop the others: a line on stderr
names it, and the same line (`<source>: <why>`) is appended to `skipped` when a list
is given (complete once every passage has been taken).

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Passage`](#qna.sources.Passage)]
