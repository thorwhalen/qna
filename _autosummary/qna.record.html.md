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

| [`front_lines`](#qna.record.front_lines)(meta)                                | `key: value` lines, one per key: a value's line breaks become spaces.   |
|---------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`parse_question`](#qna.record.parse_question)(text, \*[, path])                 | Parse a question file's text.                                           |
| [`render_question`](#qna.record.render_question)(meta, \*[, basis, answers, ...]) | The text of a question file, front matter keys in the usual order.      |
| [`section_span`](#qna.record.section_span)(body, name)                         | Where the text under `## <name>` starts and ends in `body`, or `None`.  |
| [`slugify`](#qna.record.slugify)(text, \*[, max_words])                   | A short file-name slug from a question.                                 |

### Classes

| [`Answer`](#qna.record.Answer)(when, who, gist[, where, link])   | One answer line: when, who, where (a link), and its gist in brief.                  |
|-------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`Question`](#qna.record.Question)(meta[, body, answers, path])    | A question record: its front matter, its answers, and the rest of its body.         |
| [`Template`](#qna.record.Template)(fields, body)                   | A ledger's `_template.md`: the front-matter keys and the sections its records have. |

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
  [`Template`](#qna.record.Template)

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
  [`Question`](#qna.record.Question)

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
