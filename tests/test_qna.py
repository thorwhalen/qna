# SPDX-License-Identifier: MIT
"""End-to-end tests of qna on an invented project: records, decisions, notes, a git branch, an ingest profile."""

import json
import re
import subprocess
import textwrap
from pathlib import Path

import pytest

from qna.record import Template, parse_question
from qna import add, check, load_scope, parse_drafts, read_sources
from qna.__main__ import main


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip())
    return path


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A small invented project: a ledger, an ADR, meeting notes, and a scope that names them."""
    root = tmp_path / "hub"
    _write(root / "questions" / "q-001-delivery-day.md", """
        ---
        id: q-001
        question: Which day are deliveries made to the north shop?
        status: answered
        working_answer: Tuesday mornings
        asked: 2025-03-04, https://example.org/threads/17
        ---

        ## Basis

        From the rota spreadsheet.

        ## Answers

        - 2025-03-05 · lena · [email](https://example.org/mail/88): Tuesday mornings, before 9.
        """)
    _write(root / "questions" / "q-002-weekly-stock-count.md", """
        ---
        id: q-002
        question: Can the flour stock be counted every week?
        status: open
        asked: 2025-03-10, https://example.org/threads/21
        ---

        ## Answers

        """)
    _write(root / "decisions" / "0003-day-old-loaves.md", """
        # 0003. Day-old loaves go to the food bank

        ## Context

        Unsold bread piles up at closing time.

        ## Decision

        Unsold loaves go to the food bank each evening; none are sold the next day.
        """)
    _write(root / "notes" / "2025-03-01-rota.md", """
        # Rota, 1 March

        ## Opening hours

        The café opens at seven on weekdays and at eight on Sundays.
        """)
    scopes = tmp_path / "scopes"
    _write(scopes / "demo.toml", f"""
        name = "demo"
        root = '{root}'
        [ledger]
        path = "questions"
        [[source]]
        path = "questions"
        kind = "questions"
        [[source]]
        path = "decisions"
        kind = "decision"
        [[source]]
        path = "notes"
        kind = "notes"
        """)
    monkeypatch.setenv("QNA_SCOPES", str(scopes))
    monkeypatch.setenv("INGEST_PROFILES", str(tmp_path / "profiles"))
    return root


def test_check_finds_answered_record_and_hints(project):
    [r] = check(["On which day does the north shop get its deliveries?"], scope="demo")
    top = r.hits[0]
    assert "q-001" in top.anchor and top.kind == "questions"
    assert top.hint.startswith("answered in q-001")


def test_check_hints_chase_for_asked_and_unanswered(project):
    [r] = check(["Could the flour stock be counted weekly?"], scope="demo")
    assert "chase" in r.hits[0].hint


def test_decision_answers_an_unasked_question(project):
    [r] = check(["Can yesterday's unsold bread be sold the next morning?"], scope="demo")
    assert any(h.kind == "decision" and "0003" in h.anchor for h in r.hits)


def test_second_wording_finds_what_the_first_misses(project):
    first = check(["When can customers first get a coffee?"], scope="demo")[0]
    both = check(["When can customers first get a coffee? || café opening hours weekdays Sundays"], scope="demo")[0]
    assert not any("2025-03-01-rota" in h.anchor for h in first.hits[:1])
    assert "2025-03-01-rota" in both.hits[0].anchor


def test_git_ref_source(tmp_path):
    repo = tmp_path / "repo"
    _write(repo / "docs" / "a.md", "# A\n\nOn main.\n")
    run = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
    run("init", "-q", "-b", "main")
    run("-c", "user.email=a@example.org", "-c", "user.name=a", "add", ".")
    run("-c", "user.email=a@example.org", "-c", "user.name=a", "commit", "-qm", "a")
    run("checkout", "-qb", "answers")
    _write(repo / "docs" / "b.md", "# B\n\nThe answer sits on a branch.\n")
    _write(repo / "docs" / "_template.md", "---\nquestion: One\n---\n")
    run("-c", "user.email=a@example.org", "-c", "user.name=a", "add", ".")
    run("-c", "user.email=a@example.org", "-c", "user.name=a", "commit", "-qm", "b")
    run("checkout", "-q", "main")
    from qna import Source
    ps = list(read_sources([Source(path=str(repo / "docs"), ref="answers")]))
    assert not any("_template.md" in p.anchor for p in ps)
    assert any("b.md@answers#L3" in p.anchor for p in ps)


def test_add_new_then_answer_then_contradict(project):
    ledger = project / "questions"
    [r] = add([{"question": "Is the rye loaf baked on Saturdays?", "source": "notes.md#L1"}], ledger=ledger)
    assert r["id"] == "q-003"
    add([{"target": "q-003", "verb": "answers", "when": "2025-04-02", "who": "ada", "gist": "yes, two batches",
          "source": "https://example.org/m/9"}], ledger=ledger)
    add([{"target": "q-003", "verb": "contradicts", "when": "2025-04-03", "who": "bram", "gist": "only in winter",
          "source": "https://example.org/m/10"}], ledger=ledger)
    text = next(ledger.glob("q-003-*.md")).read_text()
    assert "status: contradicted" in text and text.count("· ada ·") == 1 and "only in winter" in text
    with pytest.raises(ValueError):
        add([{"question": "No source?"}], ledger=ledger)


def test_ingest_profile_fallback(tmp_path, monkeypatch):
    _write(tmp_path / "hub" / "docs" / "decisions" / "0001-x.md", "# 0001. X\n\nWe chose X.\n")
    _write(tmp_path / "profiles" / "acme.toml", f"""
        name = "acme"
        root = '{tmp_path / "hub"}'
        [raw]
        path = "docs/comms"
        [[knowledge]]
        path = "docs/decisions"
        kind = "decision"
        """)
    monkeypatch.setenv("QNA_SCOPES", str(tmp_path / "none"))
    monkeypatch.setenv("INGEST_PROFILES", str(tmp_path / "profiles"))
    s = load_scope("acme")
    assert [x.kind for x in s.sources] == ["decision", "comms"]


def test_cli_check_and_add_json(project, tmp_path, capsys):
    drafts = _write(tmp_path / "d.txt", "Q1: On which day does the north shop get deliveries?\n")
    assert main(["check", "demo", str(drafts), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out[0]["draft"]["label"] == "Q1" and "q-001" in out[0]["hits"][0]["anchor"]
    cands = _write(tmp_path / "c.json", json.dumps([{"question": "New one?", "source": "x.md#L1"}]))
    assert main(["add", "demo", str(cands), "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["action"] == "new"


def test_parse_drafts_labels():
    ds = parse_drafts("1. Plain question?\nA-3: Labelled one?\n")
    assert [(d.label, d.text) for d in ds] == [("", "Plain question?"), ("A-3", "Labelled one?")]


def test_an_unreadable_source_is_skipped_not_fatal(tmp_path, capsys):
    from qna.sources import Source, read_sources
    good = tmp_path / "notes"
    _write(good / "a.md", "# Hours\n\nThe café opens at seven.\n")
    missing = Source(path=str(tmp_path / "repo"), ref="no-such-branch")
    (tmp_path / "repo").mkdir()
    passages = list(read_sources([missing, Source(path=str(good))]))
    assert any("seven" in p.text for p in passages)
    assert "skipped source" in capsys.readouterr().err


def test_ingest_generated_files_skipped_and_overlap_ranked_once(tmp_path, monkeypatch):
    from qna.scope import _from_ingest
    from qna.sources import Source, read_sources
    comms = tmp_path / "hub" / "docs" / "comms"
    _write(comms / "20250301__oven-visit" / "takeaways.md", "# Visit\n\nThe oven is serviced every January.\n")
    _write(comms / "INDEX.md", "Generated by `ingest index`\n\nThe oven is serviced every January.\n")
    _write(comms / "20250301__digest.md", "# Digest\n\nThe oven is serviced every January.\n")
    _write(tmp_path / "profiles" / "acme.toml", f"""
        root = '{tmp_path / "hub"}'
        [raw]
        path = "docs/comms"
        """)
    monkeypatch.setenv("INGEST_PROFILES", str(tmp_path / "profiles"))
    sources = _from_ingest("acme")
    names = {Path(p.anchor.split("#")[0]).name for p in read_sources(sources)}
    assert names == {"takeaways.md"}
    both = list(read_sources([Source(path=str(tmp_path / "hub" / "docs")), *sources]))
    anchors = [p.anchor for p in both]
    assert len(anchors) == len(set(anchors))


def test_dry_run_numbers_a_batch_like_the_real_run(tmp_path):
    ledger = tmp_path / "q"
    batch = [{"question": f"Question number {w}?", "source": "n.md#L1"} for w in ("one", "two", "three")]
    dry = [r["id"] for r in add(batch, ledger=ledger, dry_run=True)]
    assert not ledger.exists()
    real = [r["id"] for r in add(batch, ledger=ledger)]
    assert dry == real == ["q-001", "q-002", "q-003"]


def test_answers_appends_a_line_and_keeps_the_working_answer(tmp_path):
    ledger = tmp_path / "q"
    add([{"question": "When is the stock count?", "source": "n.md#L1", "status": "assumed",
          "working_answer": "Weekly, Mondays"}], ledger=ledger)
    add([{"target": "q-001", "verb": "answers", "gist": "not spelled out", "who": "ada",
          "source": "https://example.org/m/1"}], ledger=ledger)
    text = next(ledger.glob("q-001-*.md")).read_text()
    assert "working_answer: Weekly, Mondays" in text and "status: assumed" in text
    assert "not spelled out" in text
    add([{"target": "q-001", "verb": "answers", "gist": "Mondays", "who": "bram", "status": "answered",
          "working_answer": "Mondays", "source": "https://example.org/m/2"}], ledger=ledger)
    text = next(ledger.glob("q-001-*.md")).read_text()
    assert "working_answer: Mondays" in text and "status: answered" in text


def test_a_source_with_a_note_becomes_a_link_and_a_label(tmp_path):
    ledger = tmp_path / "q"
    add([{"question": "Is it in the spec?", "gist": "yes", "who": "ada",
          "source": "https://example.org/spec.md (Part 2, A13)"}], ledger=ledger)
    text = next(ledger.glob("q-001-*.md")).read_text()
    assert "[Part 2, A13](https://example.org/spec.md)" in text
    assert "(https://example.org/spec.md (" not in text


def test_answers_on_an_open_record_gives_it_its_first_working_answer(tmp_path):
    ledger = tmp_path / "q"
    add([{"question": "Who signs the order?", "source": "n.md#L1"}], ledger=ledger)
    add([{"target": "q-001", "gist": "the shop manager", "who": "ada", "source": "https://x.org/1"}],
        ledger=ledger)
    text = next(ledger.glob("q-001-*.md")).read_text()
    assert "status: answered" in text and "working_answer: the shop manager" in text


def test_a_bad_status_on_answers_is_refused(tmp_path):
    ledger = tmp_path / "q"
    add([{"question": "Who signs the order?", "source": "n.md#L1"}], ledger=ledger)
    with pytest.raises(ValueError, match="status must be one of"):
        add([{"target": "q-001", "verb": "answers", "status": "bogus", "gist": "x",
              "source": "https://x.org/1"}], ledger=ledger)


def test_links_with_brackets_or_spaces_and_prose_sources_stay_readable(tmp_path):
    ledger = tmp_path / "q"
    add([{"question": "Is Foo documented?", "gist": "yes", "who": "ada",
          "source": "https://en.wikipedia.org/wiki/Foo_(bar)"}], ledger=ledger)
    add([{"question": "Was the meeting held?", "gist": "yes", "who": "ada",
          "source": "Meeting with Ada (2025-03-01)"}], ledger=ledger)
    q1 = parse_question(next(ledger.glob("q-001-*.md")).read_text())
    q2 = parse_question(next(ledger.glob("q-002-*.md")).read_text())
    assert q1.answers[0].link == "https://en.wikipedia.org/wiki/Foo_%28bar%29" and q1.answers[0].gist == "yes"
    assert q2.answers[0].link == "" and q2.answers[0].gist.startswith("(Meeting with Ada (2025-03-01))")
    assert "from Meeting with Ada (2025-03-01)" in next(ledger.glob("q-002-*.md")).read_text()


def test_next_id_sees_a_file_named_without_a_slug(tmp_path):
    ledger = tmp_path / "q"
    ledger.mkdir()
    (ledger / "q-001.md").write_text("---\nid: q-001\nquestion: x\n---\n")
    [r] = add([{"question": "Another one?", "source": "n.md#L1"}], ledger=ledger)
    assert r["id"] == "q-002"


def test_a_prose_source_does_not_reach_the_working_answer_and_spaces_in_urls_are_encoded(tmp_path):
    ledger = tmp_path / "q"
    add([{"question": "Who signs?", "source": "n.md#L1"}], ledger=ledger)
    add([{"target": "q-001", "gist": "the manager", "who": "ada",
          "source": "Meeting with Ada (2025-03-01)"}], ledger=ledger)
    q = parse_question(next(ledger.glob("q-001-*.md")).read_text())
    assert q.working_answer == "the manager" and q.status == "answered"
    add([{"question": "Spaces?", "gist": "yes", "who": "ada", "source": "https://x.org/a b.md"}],
        ledger=ledger)
    q2 = parse_question(next(ledger.glob("q-002-*.md")).read_text())
    assert q2.answers[0].link == "https://x.org/a%20b.md"


def test_answers_gives_a_first_working_answer_only_to_an_open_record(tmp_path):
    ledger = tmp_path / "q"
    add([{"question": "Who signs?", "source": "n.md#L1", "status": "retired"}], ledger=ledger)
    add([{"target": "q-001", "gist": "late answer", "who": "ada", "source": "https://x.org/1"}],
        ledger=ledger)
    q = parse_question(next(ledger.glob("q-001-*.md")).read_text())
    assert q.status == "retired" and q.working_answer == "" and len(q.answers) == 1


TEMPLATE = """
    ---
    id: q-000
    question: The question, in one sentence
    status: assumed
    working_answer: Our best guess, in one sentence
    team: bakery   # or front of house
    weight: medium
    ask: lena
    matters_for: What changes with the answer
    raised: YYYY-MM-DD, by whom
    asked: 2025-01-01, https://example.org/placeholder
    ---

    ## Basis

    Why the working answer holds.

    ## Answers

    <!-- one line per answer -->

    - 2025-01-01 · someone · an example line

    ## Checks

    <!-- one line per check
    ## Answers are not checks -->

    - 2025-01-01 · against the log: agrees.
    """


@pytest.fixture
def templated(tmp_path):
    ledger = tmp_path / "q"
    _write(ledger / "_template.md", TEMPLATE)
    return ledger


def _headings(text):
    return [line for line in re.sub("<!--.*?-->", "", text, flags=re.S).splitlines() if line.startswith("## ")]


def test_a_new_record_has_the_shape_of_the_ledgers_template(templated):
    [r] = add([{"question": "Is rye in stock?", "ask": "ada", "matters_for": "The Saturday order",
                "basis": "The last delivery note.", "source": "n.md#L1"}], ledger=templated)
    text = Path(r["path"]).read_text()
    q = parse_question(text)
    assert list(q.meta) == ["id", "question", "status", "working_answer", "team", "weight", "ask",
                            "matters_for", "raised", "asked"]
    assert (q.meta["ask"], q.meta["matters_for"]) == ("ada", "The Saturday order")
    assert (q.meta["team"], q.meta["weight"]) == ("bakery", "medium")
    assert q.meta["raised"].endswith("from n.md#L1")
    assert _headings(text) == ["## Basis", "## Answers", "## Checks"]
    assert q.section("Basis") == "The last delivery note."
    assert "<!-- one line per answer -->" in text and "## Answers are not checks -->" in text


def test_a_templates_placeholders_never_state_an_answer(templated):
    [r] = add([{"question": "Is rye in stock?", "source": "n.md#L1"}], ledger=templated)
    q = parse_question(Path(r["path"]).read_text())
    assert (q.status, q.working_answer, q.meta["asked"], q.answers) == ("open", "", "", [])
    assert q.text() == "Is rye in stock?" and "agrees" not in q.body
    add([{"target": r["id"], "gist": "yes", "who": "ada", "source": "https://x.org/1"}], ledger=templated)
    q = parse_question(Path(r["path"]).read_text())
    assert (q.status, q.working_answer, len(q.answers)) == ("answered", "yes", 1)


def test_ask_and_asked_of_are_written_under_the_templates_name(templated):
    [r] = add([{"question": "One?", "asked_of": "ada", "source": "n.md#L1"}], ledger=templated)
    meta = parse_question(Path(r["path"]).read_text()).meta
    assert meta["ask"] == "ada" and "asked_of" not in meta
    template = templated / "_template.md"
    template.write_text(template.read_text().replace("ask: lena", "asked_of: lena"))
    [r] = add([{"question": "Two?", "ask": "ada", "source": "n.md#L1"}], ledger=templated)
    meta = parse_question(Path(r["path"]).read_text()).meta
    assert meta["asked_of"] == "ada" and "ask" not in meta


def test_a_templated_record_takes_an_answer_the_templates_own_keys_and_other_keys(templated):
    [r] = add([{"question": "Is rye in stock?", "gist": "yes", "who": "ada", "team": "shop", "kind": "explicit",
                "unknown": "dropped", "status": "answered", "source": "https://x.org/1"}], ledger=templated)
    text = Path(r["path"]).read_text()
    q = parse_question(text)
    assert [a.gist for a in q.answers] == ["yes"] and _headings(text)[-1] == "## Checks"
    assert q.meta["team"] == "shop" and list(q.meta)[-1] == "kind" and "unknown" not in q.meta
    assert text.index("one line per answer") < text.index("· ada ·") < text.index("## Checks")


def test_a_template_without_basis_or_answers_gets_them_when_the_candidate_has_them(tmp_path):
    ledger = tmp_path / "q"
    _write(ledger / "_template.md", "---\nquestion: One sentence\n---\n\n## Checks\n")
    [r] = add([{"question": "Rye?", "gist": "yes", "basis": "Seen it.", "source": "https://x.org/1"}],
              ledger=ledger)
    text = Path(r["path"]).read_text()
    q = parse_question(text)
    assert _headings(text) == ["## Basis", "## Checks", "## Answers"]
    assert q.id == "q-001" and q.section("Basis") == "Seen it." and len(q.answers) == 1


def test_a_template_with_no_front_matter_is_refused_by_name_and_writes_nothing(tmp_path):
    ledger = tmp_path / "q"
    _write(ledger / "_template.md", "# Just prose\n")
    with pytest.raises(ValueError, match="_template.md"):
        add([{"question": "Rye?", "source": "n.md#L1"}], ledger=ledger)
    assert [f.name for f in ledger.iterdir()] == ["_template.md"]


def test_a_value_the_candidate_gives_wins_even_when_it_is_false_or_empty(templated):
    template = templated / "_template.md"
    template.write_text(template.read_text().replace("weight: medium", "weight: medium\nurgent: true"))
    [r] = add([{"question": "One?", "ask": "", "urgent": False, "weight": 0, "team": None, "source": "n.md#L1"}],
              ledger=templated)
    meta = parse_question(Path(r["path"]).read_text()).meta
    assert (meta["ask"], meta["urgent"], meta["weight"], meta["team"]) == ("", "false", "0", "bakery")


def test_the_two_names_for_whom_to_ask_never_disagree(templated):
    [r] = add([{"question": "One?", "ask": "ada", "asked_of": "bram", "source": "n.md#L1"}], ledger=templated)
    meta = parse_question(Path(r["path"]).read_text()).meta
    assert meta["ask"] == "ada" and "asked_of" not in meta
    [r] = add([{"question": "None?", "ask": "", "asked_of": "ada", "source": "n.md#L1"}], ledger=templated)
    assert parse_question(Path(r["path"]).read_text()).meta["ask"] == "ada"
    template = templated / "_template.md"
    template.write_text(template.read_text().replace("ask: lena", "ask: lena\nasked_of: lena"))
    [r] = add([{"question": "Two?", "asked_of": "ada", "source": "n.md#L1"}], ledger=templated)
    meta = parse_question(Path(r["path"]).read_text()).meta
    assert meta["ask"] == meta["asked_of"] == "ada"


def test_a_candidates_answer_fields_never_become_keys_of_the_record(templated):
    template = templated / "_template.md"
    template.write_text(template.read_text().replace("weight: medium", "weight: medium\nwho: owner"))
    [r] = add([{"question": "One?", "who": "ada", "gist": "yes", "source": "n.md#L1"}], ledger=templated)
    assert parse_question(Path(r["path"]).read_text()).meta["who"] == "owner"


def test_a_dry_run_with_a_template_checks_it_and_writes_nothing(templated):
    batch = [{"question": "One?", "source": "n.md#L1"}]
    dry = add(batch, ledger=templated, dry_run=True)
    assert [f.name for f in templated.iterdir()] == ["_template.md"]
    assert add(batch, ledger=templated) == dry
    (templated / "_template.md").write_text("# Just prose\n")
    with pytest.raises(ValueError, match="_template.md"):
        add(batch, ledger=templated, dry_run=True)


def test_a_broken_template_stops_a_batch_before_it_writes_but_not_a_batch_of_answers(templated):
    [r] = add([{"question": "One?", "source": "n.md#L1"}], ledger=templated)
    before = Path(r["path"]).read_text()
    (templated / "_template.md").write_text("# Just prose\n")
    answer = {"target": r["id"], "gist": "yes", "who": "ada", "source": "https://x.org/1"}
    with pytest.raises(ValueError, match="_template.md"):
        add([answer, {"question": "Two?", "source": "n.md#L1"}], ledger=templated)
    assert Path(r["path"]).read_text() == before
    add([answer], ledger=templated)
    assert len(parse_question(Path(r["path"]).read_text()).answers) == 1


def test_a_template_of_bare_prose_still_takes_a_basis(tmp_path):
    ledger = tmp_path / "q"
    _write(ledger / "_template.md", "\n---\nquestion: One\n---\nSome prose")
    [r] = add([{"question": "Rye?", "basis": "Seen it.", "source": "n.md#L1"}], ledger=ledger)
    assert parse_question(Path(r["path"]).read_text()).section("Basis") == "Seen it."


def test_prose_above_the_sections_and_a_comment_on_a_heading(tmp_path):
    ledger = tmp_path / "q"
    _write(ledger / "_template.md", """
        ---
        question: One
        team: "front # back"   # who bakes
        confidence: high
        ---

        # Copy this file and fill it in

        Example answer: Tuesdays.

        <!-- one file per question -->

        ## Answers <!-- one line per answer,
        newest last -->

        - 2025-01-01 · someone · an example line
        """)
    [r] = add([{"question": "Rye?", "gist": "yes", "who": "ada", "source": "https://x.org/1"}], ledger=ledger)
    text = Path(r["path"]).read_text()
    q = parse_question(text)
    assert "Copy this file" not in text and "Tuesdays" not in text
    assert "<!-- one file per question -->" in text and "newest last -->" in text
    assert _headings(text) == ["## Answers"]
    assert [a.gist for a in q.answers] == ["yes"]
    assert q.meta["team"] == '"front # back"' and q.meta["confidence"] == ""


def test_a_default_that_only_begins_with_a_quoted_word_is_kept_whole(tmp_path):
    values = ['"front" or "back"', '"say \\"hi\\""', "'it''s # x'"]
    front = "".join(f"k{i}: {v}   # note\n" for i, v in enumerate(values[1:], 1))
    fields = Template.parse(f"---\nquestion: One\nk0: {values[0]}\n{front}---\n").fields
    assert [fields[f"k{i}"] for i in range(3)] == values


def test_a_stray_comment_mark_in_prose_hides_no_section(templated):
    [r] = add([{"question": "One?", "basis": "The page has a stray `<!--` in its header.", "gist": "yes",
                "who": "ada", "source": "https://x.org/1"}], ledger=templated)
    add([{"target": r["id"], "gist": "it opens with <!-- and never closes", "who": "bram",
          "source": "https://x.org/2"}], ledger=templated)
    add([{"target": r["id"], "gist": "later", "who": "ada", "source": "https://x.org/3"}], ledger=templated)
    text = Path(r["path"]).read_text()
    assert parse_question(text).section("Basis").endswith("in its header.")
    gists = [a.gist for a in parse_question(text).answers]
    assert gists == ["yes", "it opens with <!-- and never closes", "later"]
    assert text.index("later") < text.index("## Checks")


def test_the_template_is_not_read_as_a_record(project):
    _write(project / "questions" / "_template.md", TEMPLATE)
    passages = list(read_sources(load_scope("demo").sources))
    assert passages and not any("_template.md" in p.anchor for p in passages)


@pytest.fixture
def scope_with_gaps(tmp_path, monkeypatch):
    _write(tmp_path / "notes" / "a.md", "# Hours\n\nThe bakery opens at seven.\n")
    _write(tmp_path / "scopes" / "gaps.toml", f"""
        root = '{tmp_path}'
        [[source]]
        path = "notes"
        [[source]]
        path = "ntoes"
        """)
    monkeypatch.setenv("QNA_SCOPES", str(tmp_path / "scopes"))
    return "gaps"


def test_a_missing_folder_is_named_in_the_report(scope_with_gaps, tmp_path, capsys):
    from qna.check import render_markdown, to_json
    results = check(["When does the bakery open?", "Who bakes?"], scope=scope_with_gaps)
    want = f"{tmp_path / 'ntoes'}: no such file or folder"
    assert [r.not_searched for r in results] == [[want], [want]]
    assert results[0].hits  # the others are still searched
    report = render_markdown(results)
    assert report.count(want) == 1 and report.index("Not searched") < report.index("## 1.")
    assert all(r["not_searched"] == [want] for r in json.loads(to_json(results)))
    assert want in capsys.readouterr().err


def test_no_note_when_every_source_was_read(project):
    from qna.check import render_markdown
    assert "Not searched" not in render_markdown(check(["Which day are deliveries made?"], scope="demo"))


def test_sources_marks_the_one_it_cannot_read(scope_with_gaps, capsys):
    from qna.__main__ import main
    assert main(["sources", scope_with_gaps]) == 0
    first, second = capsys.readouterr().out.splitlines()
    assert first.split()[0] == "1" and second.split()[0] == "-" and second.endswith("ntoes")


def test_a_folder_missing_at_a_git_ref_is_skipped_aloud(tmp_path):
    from qna.sources import Source, read_sources
    repo = tmp_path / "repo"
    _write(repo / "docs" / "a.md", "text\n")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org"]
    for args in (["init", "-q", "-b", "main"], ["add", "."], ["commit", "-qm", "x"]):
        subprocess.run([*git, *args], check=True)
    skipped = []
    sources = [Source(path=str(repo / d), ref="main") for d in ("docs", "dcos")]
    assert len(list(read_sources(sources, skipped=skipped))) == 1
    assert skipped == [f"{repo / 'dcos'}@main: no such file or folder at main"]


def _skipped(*sources):
    skipped = []
    return [p.text for p in read_sources(sources, skipped=skipped)], skipped


def test_an_empty_folder_is_not_a_searched_one(tmp_path):
    from qna.sources import Source
    (tmp_path / "mount").mkdir()
    _write(tmp_path / "pdfs" / "a.pdf", "x")
    sources = [Source(path=str(tmp_path / d)) for d in ("mount", "pdfs")]
    assert _skipped(*sources) == ([], [f"{s.path}: no text file there" for s in sources])


def test_a_source_read_in_part_gives_its_passages_and_is_named(tmp_path, monkeypatch):
    import os
    from qna.sources import Source
    for name in ("a.md", "b.md", "c.md", "shut/d.md"):
        _write(tmp_path / "notes" / name, f"text of {name}\n")
    read_text, scandir = Path.read_text, os.scandir

    def refuse(path):
        raise PermissionError(13, "Permission denied", str(path))

    monkeypatch.setattr(Path, "read_text", lambda p, *a, **k: refuse(p) if p.name == "b.md" else read_text(p, *a, **k))
    monkeypatch.setattr(os, "scandir", lambda d=".": refuse(d) if str(d).endswith("shut") else scandir(d))
    texts, [why] = _skipped(Source(path=str(tmp_path / "notes")))
    assert texts == ["text of a.md", "text of c.md"]
    assert "not read whole" in why and "shut" in why and "(and 1 more)" in why


def test_what_the_scope_leaves_out_raises_no_alarm(tmp_path, monkeypatch):
    import os
    from qna.sources import Source
    for name in ("a.md", ".cache/b.md", "private/c.md"):
        _write(tmp_path / "notes" / name, f"text of {name}\n")
    _write(tmp_path / "ledger" / "_template.md", "---\nquestion: One\n---\n")
    scandir = os.scandir

    def refuse_some(d="."):
        if str(d).endswith((".cache", "private")):
            raise PermissionError(13, "Permission denied", str(d))
        return scandir(d)

    monkeypatch.setattr(os, "scandir", refuse_some)
    notes = Source(path=str(tmp_path / "notes"), exclude=("private/*",))
    assert _skipped(notes, Source(path=str(tmp_path / "ledger"))) == (["text of a.md"], [])


@pytest.mark.skipif(not hasattr(__import__("os"), "geteuid"), reason="links need a privilege on Windows")
def test_a_link_to_nothing_is_named(tmp_path):
    from qna.sources import Source
    _write(tmp_path / "notes" / "a.md", "here\n")
    (tmp_path / "notes" / "b.md").symlink_to(tmp_path / "not-mounted" / "b.md")
    texts, [why] = _skipped(Source(path=str(tmp_path / "notes")))
    assert texts == ["here"] and "b.md" in why


@pytest.mark.skipif(not getattr(__import__("os"), "geteuid", int)(), reason="permissions do not bind root")
def test_a_folder_that_cannot_be_entered_does_not_stop_the_source(tmp_path):
    from qna.sources import Source
    for name in ("a.md", "mid/m.md", "z.md"):
        _write(tmp_path / "notes" / name, f"text of {name}\n")
    mid = tmp_path / "notes" / "mid"
    mid.chmod(0o444)
    try:
        texts, [why] = _skipped(Source(path=str(tmp_path / "notes")))
    finally:
        mid.chmod(0o755)
    assert texts == ["text of a.md", "text of z.md"] and "not read whole" in why


@pytest.mark.parametrize("pattern", ["private/*", "sub", "a*", "???"])
def test_a_refused_folder_is_named_when_a_pattern_does_not_cover_its_files(tmp_path, monkeypatch, pattern):
    import os
    from qna.sources import Source
    _write(tmp_path / "notes" / "keep.md", "here\n")
    for folder in ("private/x", "sub"):
        _write(tmp_path / "notes" / folder / "deep.md", "there\n")
    scandir = os.scandir

    def refuse_some(d="."):
        if Path(d).name in ("x", "sub"):
            raise PermissionError(13, "Permission denied", str(d))
        return scandir(d)

    monkeypatch.setattr(os, "scandir", refuse_some)
    texts, [why] = _skipped(Source(path=str(tmp_path / "notes"), exclude=(pattern,)))
    assert texts == ["here"] and "(and 1 more)" in why


def test_a_file_whose_stat_is_refused_is_named(tmp_path, monkeypatch):
    from qna.sources import Source
    for name in ("a.md", "b.md"):
        _write(tmp_path / "notes" / name, f"text of {name}\n")
    real = Path.stat

    def refuse(self, **kw):
        if self.name == "b.md":
            raise PermissionError(13, "Permission denied", str(self))
        return real(self, **kw)

    monkeypatch.setattr(Path, "stat", refuse)
    texts, [why] = _skipped(Source(path=str(tmp_path / "notes")))
    assert texts == ["text of a.md"] and "not read whole" in why


def test_issues_that_cannot_be_listed_do_not_stop_the_others(tmp_path, monkeypatch):
    from qna import sources as qs
    _write(tmp_path / "a.md", "here\n")
    monkeypatch.setattr(qs, "_gh_issues", lambda repo: json.loads("<html>"))
    texts, [why] = _skipped(qs.Source(path="", kind="issues", repo="acme/asks"), qs.Source(path=str(tmp_path / "a.md")))
    assert texts == ["here"] and why.startswith("acme/asks: ")


def test_a_scope_with_no_source_says_so(tmp_path):
    scope = _write(tmp_path / "typo.toml", """
        [[sources]]
        path = "notes"
        """)
    [r] = check(["Anything?"], scope=str(scope))
    assert r.not_searched == ["scope typo: it names no source"]


@pytest.fixture
def branch(tmp_path):
    """An invented repository whose branch ``answers`` holds files its working tree does not."""
    repo = tmp_path / "repo"
    _write(repo / "docs" / "a.md", "on main\n")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org"]

    def run(*args):
        subprocess.run([*git, *args], check=True, capture_output=True)

    run("init", "-q", "-b", "main")
    run("add", ".")
    run("commit", "-qm", "a")
    run("checkout", "-qb", "answers")
    (repo / "docs" / "café.md").write_text("the menu\n", encoding="utf-8")
    _write(repo / "docs" / "drafts" / "b.md", "a draft\n")
    _write(repo / "docs" / "notes.org", "the oven is electric\n")
    run("add", ".")
    run("commit", "-qm", "b")
    run("checkout", "-q", "main")
    return repo


def test_a_file_name_with_accents_is_read_at_a_git_ref(branch):
    from qna.sources import Source
    texts, skipped = _skipped(Source(path=str(branch / "docs"), ref="answers"))
    assert sorted(texts) == ["a draft", "on main", "the menu"] and skipped == []


@pytest.mark.parametrize("folder, pattern", [("docs", "drafts/*"), ("docs", "b.md"), ("", "docs/drafts/*")])
def test_exclude_applies_at_a_git_ref(branch, folder, pattern):
    from qna.sources import Source
    texts, skipped = _skipped(Source(path=str(branch / folder), ref="answers", exclude=(pattern,)))
    assert sorted(texts) == ["on main", "the menu"] and skipped == []


def test_a_file_named_as_the_source_is_read_at_a_ref_whatever_its_suffix(branch):
    from qna.sources import Source
    texts, skipped = _skipped(Source(path=str(branch / "docs" / "notes.org"), ref="answers"))
    assert texts == ["the oven is electric"] and skipped == []


@pytest.mark.parametrize("sources", [
    "",
    '[[source]]\npath = "docs"\nexclude = ["questions/*"]',
    '[[source]]\npath = "docs/questions"\nref = "other"',
])
def test_the_ledger_is_read_when_no_source_covers_it(tmp_path, capsys, sources):
    scope = tmp_path / "s.toml"
    scope.write_text(f'[ledger]\npath = "docs/questions"\n{sources}\n')
    sc = load_scope(str(scope))
    add([{"question": "Is the rye loaf baked on Saturdays?", "source": "notes.md#L1"}], ledger=sc.ledger_path())
    assert main(["list", str(scope)]) == 0
    assert "Is the rye loaf baked on Saturdays?" in capsys.readouterr().out
    [r] = check(["Is the rye loaf baked on Saturdays?"], scope=str(scope))
    assert r.hits[0].kind == "questions"


@pytest.mark.parametrize("path, ledger, n", [
    ("docs", "docs/questions", 1), ("docs/questions", "docs/questions", 1),
    ("docs/q", "docs/questions", 2), ("docs", "docs/.questions", 2),
    ('docs"\nexclude = ["INDEX.md", "drafts/*"]\nlabel = "', "docs/questions", 1),
])
def test_the_ledger_is_not_named_twice(tmp_path, path, ledger, n):
    scope = tmp_path / "s.toml"
    scope.write_text(f'[ledger]\npath = "{ledger}"\n[[source]]\npath = "{path}"\n')
    assert len(load_scope(str(scope)).sources) == n


def test_a_mistyped_source_table_is_still_named_when_the_scope_has_a_ledger(tmp_path):
    scope = tmp_path / "typo.toml"
    scope.write_text('[ledger]\npath = "q"\n[[sources]]\npath = "notes"\n')
    add([{"question": "Anything?", "source": "n.md#L1"}], ledger=tmp_path / "q")
    [r] = check(["Anything?"], scope=str(scope))
    assert r.hits and r.not_searched == ["scope typo: it names no source besides its ledger"]


@pytest.mark.parametrize("name, text", [("", "the menu"), ("menu.org", "a list")])
def test_a_path_with_decomposed_accents_is_read_at_a_git_ref(tmp_path, monkeypatch, name, text):
    """What macOS does: git is asked for the decomposed path and answers with the composed one."""
    import unicodedata
    import qna.sources as qs
    composed, listed = "café/" + (name or "menu.md"), subprocess.CompletedProcess
    answers = {"rev-parse": f"{tmp_path}\n", "ls-tree": composed + "\0", "show": text}
    monkeypatch.setattr(qs.subprocess, "run", lambda args, **kw: listed(args, 0, next(v for k, v in answers.items() if k in args), ""))
    path = tmp_path / unicodedata.normalize("NFD", "café") / name
    assert _skipped(qs.Source(path=str(path), ref="main")) == ([text], [])


def test_a_file_name_that_is_not_utf_8_is_read_and_printable(tmp_path, monkeypatch):
    import qna.sources as qs
    answers = {"rev-parse": f"{tmp_path}\n", "ls-tree": "docs/caf\udce9.md\0", "show": "the menu"}
    monkeypatch.setattr(qs.subprocess, "run", lambda args, **kw: subprocess.CompletedProcess(args, 0, next(v for k, v in answers.items() if k in args), ""))
    [p] = qs.read_source(qs.Source(path=str(tmp_path / "docs"), ref="main"))
    assert p.text == "the menu" and "caf\ufffd.md" in p.anchor.encode("utf-8").decode()


def test_a_name_that_git_holds_with_decomposed_accents_is_read_at_a_ref(tmp_path):
    import qna.sources as qs

    def git(*args, **kw):
        done = subprocess.run(["git", "-C", str(tmp_path), *args], capture_output=True, check=True, **kw)
        return done.stdout.decode().strip()

    git("init", "-q")
    (tmp_path / "docs").mkdir()
    blob = git("hash-object", "-w", "--stdin", input=b"the menu")
    names = ("docs/a.md", '"docs/cafe\\314\\201.md"', "docs/z.md")
    git("update-index", "--index-info", input="".join(f"100644 {blob}\t{name}\n" for name in names).encode())
    commit = git("-c", "user.name=t", "-c", "user.email=t@example.org", "commit-tree", git("write-tree"), "-m", "a")
    texts, skipped = _skipped(qs.Source(path=str(tmp_path / "docs"), ref=commit))
    assert (texts, skipped) == (["the menu"] * 3, [])
