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

| [`load_scope`](#qna.scope.load_scope)(name_or_path)   | Load a scope by name or path; with no qna scope file, fall back to an ingest profile.   |
|-----------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`scopes_dir`](#qna.scope.scopes_dir)()               | Where scopes are found by name: `$QNA_SCOPES`, else `~/.config/qna/scopes`.             |

### Classes

| [`Scope`](#qna.scope.Scope)(name, sources[, ledger])   | A named set of sources, and where new question records go.   |
|-----------------------------------------------------------------------------------|--------------------------------------------------------------|

### *class* qna.scope.Scope(name, sources, ledger='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A named set of sources, and where new question records go.

#### *property* names_no_source *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the scope file names nothing to read (its ledger is read all the same).

### qna.scope.load_scope(name_or_path)

Load a scope by name or path; with no qna scope file, fall back to an ingest profile.

* **Return type:**
  [`Scope`](#qna.scope.Scope)

### qna.scope.scopes_dir()

Where scopes are found by name: `$QNA_SCOPES`, else `~/.config/qna/scopes`.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
