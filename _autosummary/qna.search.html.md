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

| [`query_terms`](#qna.search.query_terms)(text, \*[, min_len])   | The words of a question worth searching for, in order, each once.   |
|-------------------------------------------------------------------------------------|---------------------------------------------------------------------|

### Classes

| [`Hit`](#qna.search.Hit)(passage, score[, legs])     | A passage, its rank score (higher is closer) and which legs found it.   |
|----------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`Index`](#qna.search.Index)(passages, \*[, embedder]) | An in-memory index of passages, searched one draft question at a time.  |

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Hit`](#qna.search.Hit)]

### qna.search.query_terms(text, `*`, min_len=3)

The words of a question worth searching for, in order, each once.

```pycon
>>> query_terms("Could you send two or three photos of the oven, so we can compare?")
['send', 'two', 'three', 'photos', 'oven', 'compare']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
