# About this build

This documentation was built on **2026-12-21 09:58 UTC** from commit 1656a51 on branch main, for **qna 0.0.3** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.3) is behind the latest release on PyPI (0.0.4): `pip install qna` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 1656a51e4a23672a4c413cf5f01c46553558f89f |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/qna        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/qna                                                                |
| Run          | 50775029119                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 1656a51e4a23672a4c413cf5f01c46553558f89f (in the history of the built commit) |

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

Latest release: 0.0.4, newer than the documented version (0.0.3).

## Reproduce

```bash
git clone https://github.com/thorwhalen/qna && cd qna
git checkout 1656a51e4a23672a4c413cf5f01c46553558f89f
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
