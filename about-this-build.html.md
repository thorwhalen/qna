# About this build

This documentation was built on **2026-12-22 02:36 UTC** from commit 9339e65 on branch main, for **qna 0.0.4** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 9339e6548847e8f5965eae2cf0ab91094dbff904 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/qna        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/qna                                                                |
| Run          | 50955303961                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 9339e6548847e8f5965eae2cf0ab91094dbff904 (in the history of the built commit) |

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

Latest release: 0.0.4, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/qna && cd qna
git checkout 9339e6548847e8f5965eae2cf0ab91094dbff904
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
