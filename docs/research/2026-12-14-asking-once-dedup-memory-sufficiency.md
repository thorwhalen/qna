# Never ask twice: research for a question-and-answer ledger (part 2 of 2)

Date: 2026-12-14. Scope: six themes behind one mechanism, a ledger of questions and answers taken from every communication and document, and a lookup step that every agent drafting a question for a stakeholder must run first: find existing answers (exact and paraphrased), judge whether they suffice, say what is known, and ask only the gap. Every claim below carries a source; where a number could not be checked against its primary source, the text says so.

## Summary

1. **The lookup is a solved retrieval problem; the judgement is the hard part.** Duplicate-question retrieval has a decade of public benchmarks (Quora Question Pairs, CQADupStack, SemEval 2016/2017 Task 3, AskUbuntu). The standing lessons: BM25 is a strong zero-shot baseline, dense bi-encoders add paraphrase recall, and a cross-encoder reranker on top of BM25 was the best zero-shot configuration in BEIR, beating BM25 on 16 of 18 datasets [1]. Hybrid fusion of lexical and dense scores is cheap and robust [2][3]. For a corpus of hundreds to a few thousand items per client, retrieval quality is not the bottleneck; the decision "does what we found actually answer this?" is.
2. **Judge sufficiency, not similarity.** Google's "sufficient context" work gives the right frame: a separate judgement of whether the retrieved material contains enough to answer definitively, done by an LLM autorater that reached at least 93% accuracy against human labels [4][5]. A similarity score tells you two questions look alike; it cannot tell you the earlier answer covers the new question's scope, date and conditions. The ledger lookup should therefore end in an LLM verdict per atomic sub-question: answered, partly answered, answered but possibly stale, contradicted, or not found.
3. **Decompose first, then look up each piece.** Broad questions hide several atomic ones; decomposition methods (QDMR, least-to-most, self-ask) and atomic-fact verification (FActScore, SAFE) show that small units are easier to check than big ones [6][7][8][9][10]. The "ask only the gap" behaviour is the composition of decomposition and per-unit lookup.
4. **Ask only when the answer would change something.** Clarification research (Qulac, ClariQ, CLAMBER) shows a single good clarifying question can help a lot, but LLMs are poor at deciding when to ask [11][12][13]. The decision-theoretic answer is expected value of information [14]. Survey research and service surveys show that length and repeated requests reduce participation, and repeating information is a commonly reported frustration [15][16][17]; no study found measures the trust lost per repeated question.
5. **Borrow the bi-temporal fact model from Zep/Graphiti, not the service.** The memory systems most relevant to a ledger are those that keep provenance and invalidate rather than delete: Zep's bi-temporal edges (valid time and ingestion time) and Mem0's ADD/UPDATE/DELETE/NOOP reconciliation [18][19][20]. Both need an LLM and, for Zep, a graph database; the ideas transfer to Markdown records in git with no service.
6. **Recommended stack:** exact-key match, then hybrid BM25 + small embedding model (fused by reciprocal rank), index questions, answers and LLM-generated "questions this statement answers", pass the top 10 to an LLM judge with the record's dates; no global cosine threshold. The open-source `ir` engine already offers lexical, dense and hybrid modes, cross-encoder reranking, registered file corpora and calibrated abstention floors, so it is the first candidate substrate (see the synthesis).

## 1. Duplicate and semantically similar question detection

### Terminology

Duplicate question detection, paraphrase identification (pairwise classification), question retrieval or similar-question retrieval (ranking), community question answering (cQA), question-question similarity (SemEval Task 3 subtask B), semantic textual similarity (STS), bi-encoder (two texts embedded separately, compared by cosine) versus cross-encoder (both texts read together, one score), hybrid retrieval (lexical plus dense), rank fusion, answerability, abstention, sufficient context.

### Key works and numbers

| Benchmark | What it is | Representative numbers |
|---|---|---|
| Quora Question Pairs (QQP), 2017 | Over 400,000 question pairs labelled duplicate or not; dev and test sets of 10,000 pairs each in the common split [21] | Best model in Tomar et al. reached 88.4% test accuracy; baselines ranged from 79.6% (Siamese CNN) to 88.2% (BiMPM) [21]. Labels are noisy: a blind re-annotation of 200 rows agreed with Quora's label 83.5% of the time [22]. |
| CQADupStack, 2015 | Threads from twelve StackExchange subforums with duplicate annotations and fixed splits [23] | In BEIR (zero-shot), nDCG@10 was 0.299 for BM25, 0.153 for DPR, 0.314 for TAS-B, 0.350 for ColBERT and 0.370 for BM25 plus a cross-encoder reranker [1]. |
| SemEval-2016 Task 3, subtask B | Rerank the top 10 questions a search engine returns for a new question [24] | Best MAP 76.70 [24]. |
| SemEval-2017 Task 3, subtask B | Same task, new test set | Best MAP 47.22; the 2017 test set was about 30 points harder than 2016's for all systems; the search-engine baseline scored 41.85 MAP [25][26]. |
| AskUbuntu | StackExchange question retrieval | BM25: MAP 56.0, MRR 68.0, P@1 53.8; gated-convolution model with pretraining: MAP 62.3, MRR 75.6, P@1 62.0 [27]. |
| BEIR Quora row | Zero-shot duplicate retrieval on Quora | nDCG@10: BM25 0.789, ANCE 0.852, ColBERT 0.854, BM25 plus cross-encoder 0.825 [1]. |

What these numbers say for the ledger: on clean, short, paraphrase-heavy questions (Quora), BM25 already gets most of the way and dense models add a few points; on longer, technical, domain-specific questions (CQADupStack, SemEval 2017), absolute scores are low for everything, and the gain from a neural model over BM25 is real but modest (AskUbuntu: +6.3 MAP). A stakeholder ledger is closer to the second kind: domain vocabulary, project-specific names, long answers.

### Bi-encoder and cross-encoder

Sentence-BERT made embedding-based similarity practical: finding the most similar pair among 10,000 sentences takes about 65 hours with a BERT cross-encoder on a V100 and about 5 seconds with SBERT embeddings plus cosine [28]. The library's documented pattern is retrieve and re-rank: a bi-encoder or lexical search fetches about 100 candidates, a cross-encoder rescores them [29]. For all-pairs duplicate finding inside a collection, `paraphrase_mining` chunks the comparison and keeps the top_k matches per sentence; it applies no similarity threshold of its own [30].

Thresholds are model-specific. A cross-encoder fine-tuned on Quora duplicates reports test accuracy 0.894 at a probability threshold of 0.509, and F1 0.861 (precision 0.818, recall 0.909) at a threshold of 0.386 [31]. Bi-encoder cosine thresholds reported on model cards for the same task sit around 0.79 to 0.81, with lower accuracy (0.82 to 0.86) (search summary of sentence-transformers model cards; not re-checked against each card). The lesson is that a threshold has no meaning outside the model and the data it was calibrated on; it must be fitted on the ledger's own labelled pairs.

### Hybrid lexical and dense retrieval

Reciprocal rank fusion (RRF) merges ranked lists by summing 1/(k + rank) and beat Condorcet fusion and individual learned rankers in the original TREC and LETOR experiments [2]; k = 60 is the customary constant (the value is reported by later work as the one the original paper found best; not checked in the original text). Bruch et al. found that a convex combination of normalised lexical and dense scores beats RRF in and out of domain, that RRF is sensitive to its parameter, and that the combination weight can be tuned from a small number of examples [3]. Practical reading: start with RRF (no tuning needed), switch to a tuned convex combination once a few dozen labelled lookups exist.

### Partly answered: answerability and sufficiency

The second half of theme 1 is not "is this a duplicate?" but "does the old answer cover this question?". Three lines of work matter.

- **Answerability.** SQuAD 2.0 added over 50,000 adversarial unanswerable questions; a strong model fell from about 86% F1 on SQuAD 1.1 to 66.3% F1, against 89.5% for humans [32]. Knowing that the context does not contain the answer is a separate skill from answering. The abstention literature surveys how LLMs refuse or defer, from the query, model and human-values sides [33].
- **Sufficient context.** Joren et al. define context as sufficient when it contains everything needed for a definitive answer, and insufficient when information is missing, incomplete, inconclusive or contradictory [4][5]. Their LLM autorater (Gemini 1.5 Pro, one-shot prompt, no fine-tuning) classified sufficiency with at least 93% accuracy on 115 human-labelled examples [5]. Two findings bear directly on the ledger: models answered correctly 35 to 62% of the time even with insufficient context (so a model's confident answer is not evidence that the ledger covers the question) [4], and adding insufficient context raised one model's incorrect-answer rate from 10.2% to 66.1% [5]. Combining the sufficiency label with self-rated confidence in selective generation raised the share of correct answers among those given by 2 to 10% [4].
- **LLM as judge.** Strong LLM judges agree with human preferences over 80% of the time, about the level of agreement between humans, with known position and verbosity biases [34].

What to borrow: the sufficiency label (sufficient / insufficient, with the reason: missing, partial, inconclusive, contradictory) as the output of the lookup, computed without needing the true answer; and the habit of treating retrieval similarity only as a shortlist filter.

### Libraries and models (licence, maturity as of 2026-12-14)

| Component | Licence | Notes |
|---|---|---|
| sentence-transformers [35] | Apache-2.0 | Reference library for bi-encoders, cross-encoders, paraphrase mining; actively maintained. |
| bm25s [36] | MIT | Fast pure-Python BM25 (sparse matrices); active. |
| rank_bm25 | Apache-2.0 | Older, simple BM25; still maintained (GitHub API, last push 2026-05). |
| SQLite FTS5 + sqlite-vec [37] | public domain / Apache-2.0 | Lexical and vector search inside one SQLite file; no server. |
| model2vec [38] | MIT | Static embeddings distilled from sentence transformers (potion-base-8M, about 7.6M parameters); CPU-only speed. |
| qmd [39] | MIT | Local search over Markdown: SQLite FTS5 BM25, sqlite-vec vectors, RRF, LLM reranking, query expansion, MCP server; Node/Bun runtime. A close external analogue of the recommended stack. |
| all-MiniLM-L6-v2 [40] | Apache-2.0 | About 23M parameters; the most downloaded small embedding model. |
| bge-small-en-v1.5 [41] | MIT | About 33M parameters; English. |
| multilingual-e5-small | MIT | About 118M parameters; for mixed-language corpora. |
| cross-encoder/ms-marco-MiniLM-L6-v2 [42] | Apache-2.0 | About 23M parameters; general reranker. |
| Qwen3-Reranker-0.6B, Qwen3-Embedding-0.6B | Apache-2.0 | About 0.6B parameters; stronger, still laptop-sized. |

(Licences and parameter counts from the Hugging Face and GitHub APIs on 2026-12-14.)

## 2. Question decomposition and gap-focused asking

### Terminology

Question decomposition, multi-hop questions, sub-questions, QDMR (Question Decomposition Meaning Representation), compositionality gap, atomic facts or atomic claims, propositions (as retrieval units), verification questions, question under discussion (QUD).

### Key works

- **QDMR / Break (2020).** A question is represented as an ordered list of simpler steps, each answerable on its own; the Break dataset has 83,978 decompositions from 10 datasets; using decompositions raised HotpotQA F1 from 43.3 to 52.4 with a reading-comprehension model [6].
- **Least-to-most prompting (2022).** Reduce a problem to sub-problems, solve them in order; 99.7% on SCAN with 14 exemplars versus 16% for chain of thought [7].
- **Self-ask (2022, Findings of EMNLP 2023).** The "compositionality gap" (answering every sub-question correctly but the composite wrongly) stays near 40% across model sizes; prompting the model to pose and answer follow-up questions narrows it, and each follow-up can be routed to a search engine [8]. The routing is exactly the ledger lookup: each follow-up goes to the ledger before it goes to a person.
- **FActScore (EMNLP 2023).** Split a long text into atomic facts and score the share supported by a knowledge source; ChatGPT scored 58% on biographies; the automated estimator was within 2% of the human-based score [9].
- **SAFE (NeurIPS 2024).** An LLM splits a response into individual facts and checks each with search; it agreed with crowd annotators 72% of the time on about 16,000 facts, won 76% of 100 disagreements, and cost more than 20 times less than humans [10].
- **Chain-of-Verification (Findings of ACL 2024).** Plan verification questions, answer them independently of the draft, revise; the model answers the short verification questions more accurately than the original long query, and answering them without seeing the draft reduces repeated errors [43].
- **Propositions as retrieval units (EMNLP 2024).** Indexing self-contained atomic propositions instead of passages improved Recall@20 by about 10 points for unsupervised dense retrievers and 2 to 3 points for supervised ones [44].
- **Question under discussion (Roberts 1996/2012).** Discourse is organised around a stack of questions, each utterance addressing the current one [45]. This is the linguistic name for what a project's ledger tracks: which questions are open, which are settled.

### What to borrow

- Decompose each drafted question into atomic sub-questions (a short list, each self-contained: subject, scope, time frame stated) before lookup. This is the FActScore move applied to questions instead of claims.
- Look up each sub-question separately, so a single broad question can come back as "three of five already answered; ask two".
- Answer independently, as CoVe does: the judge sees the sub-question and the retrieved records, not the agent's draft, so the draft's framing does not leak into the verdict.
- Store answers as propositions as well as as raw quotes: retrieval on atomic statements is easier and a proposition can be matched to many differently phrased questions.

## 3. Clarifying questions and when to ask

### Terminology

Clarifying question, mixed initiative, ask-or-answer decision, ambiguity detection, expected value of (perfect) information (EVPI), respondent burden, survey fatigue, the "once-only" or "tell us once" principle.

### Key works and evidence

- **Qulac (SIGIR 2019).** First offline framework for clarifying questions in open-domain search; in oracle experiments, one good clarifying question improved P@1 and nDCG@1 by over 150% relative, with larger gains for short and ambiguous queries [11].
- **ClariQ / ConvAI3 (2020).** Frames two sub-problems explicitly: when to ask, and what to ask; 187 training topics, 3,929 questions in the training split [12].
- **EVPI ranking (ACL 2018).** Rank candidate clarification questions by the expected utility of their possible answers; 77K StackExchange posts with clarification questions [14]. This is the formal version of "only ask if the answer would change what we do".
- **CLAMBER (ACL 2024).** About 12K examples over a taxonomy of ambiguity; current LLMs have limited ability to identify ambiguity and to write good clarifying questions, and chain of thought and few-shot prompting can make them overconfident [13].
- **Future-turn simulation (ICLR 2025).** Labelling preferences by simulating how the conversation would go after asking versus answering improved the ask-versus-answer decision by 3% accuracy and answer F1 by 5% [46].

### Burden and repetition

- **Length lowers participation and quality.** An announced 10-minute web survey was started by 75% of invitees versus 65% for 20 minutes; longer questionnaires were associated with faster, shorter and more uniform answers towards the end [15].
- **Repeated requests lower later response.** Administering several surveys to students in one year significantly suppressed response to the later ones [16]; a commentary notes that season and topic may confound this (search summary, not checked).
- **Repetition is a named frustration.** In a 2022 consumer survey of 1,014 US adults (vendor-sponsored), 83% reported having had to give the same health information repeatedly, and 42% spent six minutes or more recounting their history at each appointment [17]. Vendor surveys of customer service put "having to repeat information" among top frustrations at shares from 12% to 53% depending on wording (search summary; individual surveys not checked, all vendor-sponsored).
- **Public policy has a principle for it.** The EU "once-only" principle aims for citizens and businesses to give the same data to public administrations only once, implemented through the Once-Only Technical System under the Single Digital Gateway Regulation [47]. An estimate of up to EUR 5 billion a year in net savings from applying it EU-wide recurs in Commission and project material [48] (not checked against the underlying 2014 study).

I found no peer-reviewed study that measures how much trust a consultant loses per repeated question; the evidence above is about burden and frustration, and the trust link is an inference.

### What to borrow

- Treat the ask decision as a value-of-information test: a sub-question that the ledger answers is not asked; a sub-question whose answer would not change the deliverable is not asked either (the agent states its assumption instead).
- When the ledger holds an answer that may be stale, ask for **confirmation** of what is known ("On 3 March you said X; is that still right?") rather than the open question. This costs the stakeholder seconds, shows the record exists, and is the middle ground between repeating and assuming.
- Batch the gaps into one message per stakeholder, shortest first, as survey practice suggests.

## 4. Agent memory architectures

### Terminology

Working, episodic, semantic and procedural memory (CoALA); memory stream; reflection; virtual context; core, recall and archival memory (MemGPT/Letta); memory consolidation; hot-path versus background memory formation; temporal knowledge graph; bi-temporal model (valid time, transaction or ingestion time); edge invalidation; provenance.

### Key works and numbers

| System | Idea | Evidence | Licence |
|---|---|---|---|
| CoALA (TMLR 2024) [49] | Taxonomy: working memory for the current cycle; episodic (past experiences), semantic (knowledge about the world and self), procedural (code, prompts, weights); learning actions write to long-term memory | Conceptual framework | paper |
| Generative Agents (UIST 2023) [50] | Memory stream of observations; retrieval score = recency (decay 0.995 per game hour) + importance (LLM-rated 1 to 10) + relevance (cosine), each normalised, all weights 1; reflections when summed importance exceeds 150, citing the memories they rest on | Qualitative and ablation evaluations of believability | research code |
| MemGPT / Letta [51][52] | OS-style paging between the context window and external storage; core memory (in prompt), recall memory (conversation log), archival memory (vector store) | Document analysis and multi-session chat | Apache-2.0 |
| A-MEM (NeurIPS 2025) [53] | Zettelkasten-style notes with keywords, tags and links; new notes can update old ones | Improvements over baselines on six foundation models | MIT |
| Mem0 (2025) [19] | Extract candidate facts; for each, retrieve the 10 most similar memories; an LLM chooses ADD, UPDATE, DELETE or NOOP; the graph variant marks obsolete relations invalid instead of deleting them | On LoCoMo: 26% relative LLM-judge improvement over OpenAI's memory, 91% lower p95 latency and over 90% fewer tokens than full context | Apache-2.0 |
| Zep / Graphiti (2025) [18][20] | Temporal knowledge graph; each fact edge carries valid time (t_valid, t_invalid) and ingestion time (t'_created, t'_expired); a contradicting new edge sets the old edge's t_invalid; hybrid search (embeddings, BM25, graph traversal); provenance to source episodes | DMR 94.8% vs MemGPT 93.4% (gpt-4-turbo); LongMemEval accuracy +18.5% with gpt-4o and latency down about 90% versus full context | Apache-2.0; needs a graph backend (Neo4j, FalkorDB, Neptune, or an embedded option) and an LLM with structured output |
| LangMem [54] | Semantic memory as collections (many records) or profiles (one current-state document); hot-path versus background extraction; over-extraction hurts precision, under-extraction hurts recall | Documentation, no benchmark | MIT |

Benchmarks for this layer: LoCoMo (conversations of about 300 turns over up to 35 sessions) [55], and LongMemEval (500 questions testing extraction, multi-session reasoning, temporal reasoning, knowledge updates and abstention; commercial assistants lost about 30% accuracy over sustained interactions) [56]. The "knowledge updates" and "abstention" abilities are the two the ledger most needs. Most headline numbers in this table come from the systems' own authors (Mem0, Zep); treat them as vendor-reported.

### Which fits a ledger of (question, answer, who, when, source, status, superseded-by)?

None of these systems is a ledger. They are tuned to personalise a chat assistant, extract free-form "memories" and hide the store behind an API. A question-and-answer ledger for stakeholders needs records that a person can read and correct, a source quote for every answer, an explicit status, and history that is never silently deleted. The closest model is Zep/Graphiti's: facts with provenance, bi-temporal validity and invalidation instead of deletion. The closest operation set is Mem0's ADD/UPDATE/DELETE/NOOP, with DELETE replaced by SUPERSEDE. In CoALA terms the ledger is semantic memory (what was established) with episodic pointers (the message or document where it was established). LangMem's distinction is also useful: a per-stakeholder profile (current state, small, edited in place) can be generated from the ledger's collection (all records, append-mostly). W3C PROV-O supplies standard words for the provenance links: wasDerivedFrom, wasRevisionOf, generatedAtTime, invalidatedAtTime [57].

## 5. Extracting question-and-answer pairs from conversations and documents

### Terminology

Question-answer pair detection (email, forums), question detection, answer linking, dialogue acts, decision detection, action-item detection, implicit questions, question generation, document expansion by query prediction (doc2query), QA-SRL, propositions.

### Key works and numbers

- **Email.** Shrestha and McKeown (COLING 2004) detected question-answer pairs in email threads for summarisation; features from thread structure beat lexical similarity alone [58].
- **Forums.** Cong et al. (SIGIR 2008) detected questions with sequential-pattern classification and found answers by graph propagation; 90% of 40 forums examined contained question-answer knowledge [59].
- **Meetings.** MeetingQA (ACL 2023): questions asked by meeting participants and their answers, often multi-span and multi-speaker; models reached F1 57.3 versus 84.6 for humans [60].
- **Decisions in meetings.** Hsueh and Moore (2007) detected decision-related dialogue acts in the AMI corpus with F 0.35 [61]; Fernández et al. (2008) modelled decision-making as roles (raising an issue, proposing a resolution, agreeing) and reached F1 0.58 versus 0.50 for the earlier approach on manual transcripts, as reported by Bui et al. [62][63].
- **Statements as question-answer pairs.** QA-SRL represents the predicate-argument structure of a sentence as wh-questions with answers taken from the sentence, without a predefined role inventory; precision is easy to get from annotators, recall is hard; QA-SRL Bank 2.0 has over 250,000 pairs [64].
- **Questions a text answers.** doc2query predicts the queries a document would answer and appends them before indexing; with T5, MS MARCO MRR@10 rose from 0.184 (BM25) to 0.277 [65].
- **LLM-era evaluation.** I found no standard 2024 to 2026 benchmark for LLM extraction of question-answer pairs or decisions from business communications; recent work evaluates meeting minutes and summaries with LLM or claim-level judges (search summary of recent minuting benchmarks; not examined in detail). Evaluation for the ledger will have to be built in-house.

### Implicit questions

Most answers a consultant receives were never asked as questions: "We'll go with the cheaper hosting" answers "which hosting?" without anyone asking. Two borrowings handle this:

- The Fernández decision scheme (issue raised, resolution proposed, agreement) is the template for an implicit question: the issue is the question, the agreed resolution is the answer, and the agreement act is the evidence [62].
- doc2query and QA-SRL show that generating the questions a statement answers is effective for retrieval and natural for annotators [65][64]. For the ledger: for each decision or factual statement extracted, generate one to three canonical questions it answers and index them with the record, marked `extraction: implicit`.

### Evaluating extraction

Report precision and recall separately, on a small hand-labelled sample per source type (email, meeting transcript, document), as FActScore and QA-SRL do. Over-extraction pollutes the ledger with false "answers" that then suppress needed questions; under-extraction causes the repeated questions the ledger exists to prevent (LangMem names the same trade-off [54]). For this use, a missed answer costs a repeated question; a false answer costs a wrong deliverable. Prefer recall at extraction time and precision at judgement time, with a human-confirmable status on every record.

## 6. Temporal validity

### Terminology

Valid time (when a fact is true in the world), transaction time (when the database recorded it), bitemporal tables [66]; belief revision, contraction, expansion (AGM) [67][68]; knowledge updates; temporal or situated questions; fast- and slow-changing knowledge.

### Key works

- **Bitemporal data.** Snodgrass's treatment of valid-time, transaction-time and bitemporal tables in SQL is the standard reference [66]; Zep applies the same two axes to agent memory, invalidating rather than deleting [18].
- **Belief revision.** AGM (1985) formalises contracting a belief set to remove a proposition and revising it to accept a new one while changing as little as possible; it remains the core of belief-revision theory [67][68]. For the ledger, the practical consequence is minimal change: a new answer supersedes only the records it contradicts, and the rest stand.
- **Answers change with time and place.** SituatedQA found that about 16.5% of NQ-Open questions have answers that depend on time or place, and that models trained on past data lose about 15 points on present-day questions [69].
- **Volatility classes.** FreshQA sorts questions into never-changing, slow-changing (changes over years), fast-changing (within a year) and false-premise, 600 questions in all; all models struggled on fast-changing and false-premise questions [70].
- **Provenance.** PROV-O gives generatedAtTime and invalidatedAtTime for an entity's lifetime and wasRevisionOf for a revised version [57].

### What to borrow

- Two time axes on every answer: when it holds in the world (`valid_from`, `valid_to`) and when the ledger learned it (`recorded_at`, `invalidated_at`). Git history supplies a third audit trail for free but should not be the only one: rebases and file moves lose it.
- A volatility class per record (stable, slow, fast), borrowed from FreshQA, which sets a default `review_after` date. A lookup that finds an answer past its review date returns "answered on X, may be stale", and the drafting agent asks for confirmation instead of the open question.
- Supersede, never delete: a contradicting new answer sets the old record's `valid_to` and `superseded_by`, as Zep does with t_invalid [18].
- Watch for false premises: a drafted question that presumes something the ledger contradicts is itself a finding (FreshQA's fourth class).

## Synthesis

### Recommended retrieval stack (laptop, no service, Markdown in git)

At hundreds to low thousands of records per client, everything fits in memory and indexes rebuild in seconds. The recommendation, in the order a lookup runs:

1. **Exact key match.** Normalise the canonical question (case, punctuation, whitespace) and look it up by hash, scoped to client and stakeholder. Cheap, deterministic, catches literal repeats.
2. **Hybrid recall.** BM25 (SQLite FTS5 or bm25s) plus a small embedding model (bge-small-en-v1.5 or all-MiniLM-L6-v2 for English; multilingual-e5-small when the corpus mixes languages), fused with RRF (k = 60) until labelled data allows a tuned convex combination [2][3]. Index four fields per record: the canonical question, its variants, the answer proposition(s), and the generated "questions this answers" for implicit records [65][44]. Always pass the top 10 per sub-question onward; do not cut on a similarity threshold at this stage.
3. **Optional rerank.** A cross-encoder (ms-marco-MiniLM-L6-v2, or Qwen3-Reranker-0.6B) over the top 20 to 30 helps when the shortlist is noisy [1][29]. With a ledger this small the LLM judge can read the top 10 directly, so the reranker is a later addition, justified only if judge cost or latency matters.
4. **Sufficiency judgement (LLM).** For each atomic sub-question, the judge sees the sub-question, the shortlisted records with their dates, sources and statuses, and today's date, and returns: `answered` (with record ids and the quote), `partial` (what is covered, what is missing), `stale` (answered, past `review_after` or volatile), `contradicted` (records disagree), or `not_found`. It must not see the drafting agent's message, only the sub-question (CoVe's factored answering [43]). This is the sufficient-context autorater [4] applied to a ledger.

An existing component covers steps 1 to 3: the open-source `ir` engine (i2mint/ir) offers lexical, dense and hybrid modes, RRF and blend fusion, cross-encoder reranking, registered `files` corpora, metadata filters and calibrated abstention floors. Its own notes warn that hybrid RRF can under-weight BM25 in some installs and that scores are not comparable across modes. The ledger should be an `ir` corpus with a client filter, not a new search engine; qmd [39] is the external comparison to read for ideas (Markdown-native, SQLite FTS5 plus sqlite-vec, RRF, LLM rerank, MCP). Whether `ir` meets the ledger's needs exactly is to be checked before building on it.

### Thresholds and process

- **No global similarity threshold.** Published thresholds vary by model and data (0.39 to 0.51 for one Quora cross-encoder, about 0.8 cosine for bi-encoders) [31]. Calibrate on the ledger's own data: hand-label 100 to 200 (sub-question, record) pairs drawn from real lookups as answers / partly answers / does not answer, and set any retrieval floor at the score that keeps recall at or above 0.95 on that set. Precision is the judge's job.
- **Asymmetric errors.** A false "answered" verdict suppresses a needed question and puts a wrong assumption into a deliverable; a false "not found" causes a repeated question. Route `partial`, `stale` and `contradicted` to a confirmation question rather than to silence or to the open question.
- **Value-of-information gate.** After the lookup, drop any remaining gap whose answer would not change the deliverable, and state the assumption instead [14].
- **Compose the message.** One message per stakeholder: first what is known (with dates), then confirmations, then the open gaps, shortest first.
- **Close the loop.** Every question sent enters the ledger as `open`; the extraction pass that later reads the reply links the answer and sets `answered`.
- **Measure.** Track the repeat-ask rate (questions sent that an auditor finds already answered in the ledger at send time), the false-suppression rate (sub-questions judged answered that the auditor finds not answered), and judge agreement with a human on a monthly sample.

### Minimal record schema (one Markdown file with YAML front matter per record)

```yaml
id: qa-2026-0042                 # stable id
scope: {client: <slug>, project: <slug>}
question: "Which hosting provider will production use?"   # canonical, self-contained
variants: ["where will the app be hosted", ...]           # paraphrases seen or generated
parent: qa-2026-0040             # broader question this decomposes, if any
asked:                           # absent for implicit questions
  by: <agent or person>
  to: <stakeholder id>
  at: 2026-03-02T10:14Z
  source: {kind: email, ref: <message id>}
answer: "The cheaper managed provider, decided in the steering call."
answer_quote: "Let's go with ..."  # verbatim evidence
answered:
  by: <stakeholder id>
  at: 2026-03-03                 # when it was said
  source: {kind: meeting, ref: <transcript path>#t=00:41:10}
extraction: explicit | implicit | inferred
extractor: <model or person, version>
status: open | answered | partial | superseded | retracted | declined
review: unreviewed | confirmed   # confirmed by a person
volatility: stable | slow | fast
valid_from: 2026-03-03           # world time: when the answer holds
valid_to: null
recorded_at: 2026-03-03T18:02Z   # ledger time: when we learned it
invalidated_at: null             # ledger time: when we stopped believing it
review_after: 2026-09-03         # from volatility; lookups past this say "may be stale"
supersedes: [qa-2026-0011]
superseded_by: null
sensitivity: normal | confidential
```

Fields map to the sources above: the two time axes to bitemporal tables and Zep [66][18]; `supersedes` and `superseded_by` to PROV-O's wasRevisionOf [57]; `volatility` to FreshQA's classes [70]; `extraction` and `review` to the precision and recall concerns of extraction [64][54]; `parent` to decomposition [6].

### Top recommendations

1. Make the lookup end in a per-sub-question sufficiency verdict from an LLM judge over a hybrid top-10 shortlist, never in a similarity threshold.
2. Store answers bitemporally with source quotes, volatility and supersession, and turn stale or partial matches into confirmation questions rather than repeats.
3. Build on the `ir` engine (or any hybrid retriever) for retrieval, index generated "questions this answers" so implicit answers are found, and calibrate on a small labelled set of the ledger's own lookups.

## REFERENCES

1. [Thakur N, Reimers N, Rücklé A, Srivastava A, Gurevych I. BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. NeurIPS Datasets and Benchmarks; 2021.](https://arxiv.org/abs/2104.08663)
2. [Cormack GV, Clarke CLA, Büttcher S. Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. SIGIR; 2009.](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)
3. [Bruch S, Gai S, Ingber A. An analysis of fusion functions for hybrid retrieval. ACM Transactions on Information Systems; 2023.](https://arxiv.org/abs/2210.11934)
4. [Joren H, Zhang J, Ferng CS, Juan DC, Taly A, Rashtchian C. Sufficient context: a new lens on retrieval augmented generation systems. ICLR; 2025.](https://arxiv.org/abs/2411.06037)
5. [Google Research. Deeper insights into retrieval augmented generation: the role of sufficient context. Google Research Blog; 2025.](https://research.google/blog/deeper-insights-into-retrieval-augmented-generation-the-role-of-sufficient-context/)
6. [Wolfson T, Geva M, Gupta A, Gardner M, Goldberg Y, Deutch D, Berant J. Break it down: a question understanding benchmark. Transactions of the ACL; 2020.](https://aclanthology.org/2020.tacl-1.13)
7. [Zhou D, Schärli N, Hou L, Wei J, Scales N, Wang X, et al. Least-to-most prompting enables complex reasoning in large language models. ICLR; 2023.](https://arxiv.org/abs/2205.10625)
8. [Press O, Zhang M, Min S, Schmidt L, Smith NA, Lewis M. Measuring and narrowing the compositionality gap in language models. Findings of EMNLP; 2023.](https://arxiv.org/abs/2210.03350)
9. [Min S, Krishna K, Lyu X, Lewis M, Yih W, Koh PW, et al. FActScore: fine-grained atomic evaluation of factual precision in long form text generation. EMNLP; 2023.](https://arxiv.org/abs/2305.14251)
10. [Wei J, Yang C, Song X, Lu Y, Hu N, Huang J, et al. Long-form factuality in large language models. NeurIPS; 2024.](https://arxiv.org/abs/2403.18802)
11. [Aliannejadi M, Zamani H, Crestani F, Croft WB. Asking clarifying questions in open-domain information-seeking conversations. SIGIR; 2019.](https://arxiv.org/abs/1907.06554)
12. [Aliannejadi M, Kiseleva J, Chuklin A, Dalton J, Burtsev M. ConvAI3: generating clarifying questions for open-domain dialogue systems (ClariQ). arXiv; 2020.](https://arxiv.org/abs/2009.11352)
13. [Zhang T, Qin P, Deng Y, Huang C, Lei W, Liu J, et al. CLAMBER: a benchmark of identifying and clarifying ambiguous information needs in large language models. ACL; 2024.](https://aclanthology.org/2024.acl-long.578)
14. [Rao S, Daumé III H. Learning to ask good questions: ranking clarification questions using neural expected value of perfect information. ACL; 2018.](https://aclanthology.org/P18-1255/)
15. [Galesic M, Bosnjak M. Effects of questionnaire length on participation and indicators of response quality in a web survey. Public Opinion Quarterly; 2009.](https://doi.org/10.1093/poq/nfp031)
16. [Porter SR, Whitcomb ME, Weitzer WH. Multiple surveys of students and survey fatigue. New Directions for Institutional Research; 2004.](https://doi.org/10.1002/ir.101)
17. [Carta Healthcare. Survey reveals 83% of patients had to provide the same health information or duplicate health information at a doctor's office. Business Wire; 2022.](https://www.businesswire.com/news/home/20221215005170/en/Carta-Healthcare-Survey-Reveals-83-of-Patients-Had-to-Provide-the-Same-Health-Information-or-Duplicate-Health-Information-at-a-Doctor%E2%80%99s-Office)
18. [Rasmussen P, Paliychuk P, Beauvais T, Ryan J, Chalef D. Zep: a temporal knowledge graph architecture for agent memory. arXiv; 2025.](https://arxiv.org/abs/2501.13956)
19. [Chhikara P, Khant D, Aryan S, Singh T, Yadav D. Mem0: building production-ready AI agents with scalable long-term memory. arXiv; 2025.](https://arxiv.org/abs/2504.19413)
20. [Zep Software. Graphiti: build real-time knowledge graphs for AI agents (Apache-2.0). GitHub; 2026.](https://github.com/getzep/graphiti)
21. [Tomar GS, Duque T, Täckström O, Uszkoreit J, Das D. Neural paraphrase identification of questions with noisy pretraining. Workshop on Subword and Character Level Models in NLP; 2017.](https://arxiv.org/abs/1704.04565)
22. [Theron D. Contextualizing the limits of model and evaluation dataset curation on semantic similarity classification tasks. arXiv; 2023.](https://arxiv.org/abs/2311.04927)
23. [Hoogeveen D, Verspoor KM, Baldwin T. CQADupStack: a benchmark data set for community question-answering research. Australasian Document Computing Symposium (ADCS); 2015.](https://eltimster.github.io/www/pubs/adcs2015.pdf)
24. [Nakov P, Màrquez L, Moschitti A, Magdy W, Mubarak H, Freihat AA, et al. SemEval-2016 Task 3: community question answering. SemEval; 2016.](https://arxiv.org/abs/1912.01972)
25. [Nakov P, Hoogeveen D, Màrquez L, Moschitti A, Mubarak H, Baldwin T, et al. SemEval-2017 Task 3: community question answering. SemEval; 2017.](https://arxiv.org/abs/1912.00730)
26. [Ben Abacha A, Demner-Fushman D. NLM_NIH at SemEval-2017 Task 3: from question entailment to question similarity for community question answering. SemEval; 2017.](https://www.lhncbc.nlm.nih.gov/LHC-publications/PDF/pub9538.pdf)
27. [Lei T, Joshi H, Barzilay R, Jaakkola T, Tymoshenko K, Moschitti A, et al. Semi-supervised question retrieval with gated convolutions. NAACL; 2016.](https://arxiv.org/abs/1512.05726)
28. [Reimers N, Gurevych I. Sentence-BERT: sentence embeddings using Siamese BERT-networks. EMNLP-IJCNLP; 2019.](https://aclanthology.org/D19-1410)
29. [Sentence Transformers documentation. Retrieve and re-rank. sbert.net; 2025.](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)
30. [Sentence Transformers documentation. Paraphrase mining. sbert.net; 2025.](https://sbert.net/examples/sentence_transformer/applications/paraphrase-mining/README.html)
31. [Aarsen T. reranker-distilroberta-base-quora-duplicates (model card with evaluation). Hugging Face; 2024.](https://huggingface.co/tomaarsen/reranker-distilroberta-base-quora-duplicates)
32. [Rajpurkar P, Jia R, Liang P. Know what you don't know: unanswerable questions for SQuAD. ACL; 2018.](https://arxiv.org/abs/1806.03822)
33. [Wen B, Yao J, Feng S, Xu C, Tsvetkov Y, Howe B, et al. Know your limits: a survey of abstention in large language models. Transactions of the ACL; 2025.](https://aclanthology.org/2025.tacl-1.26)
34. [Zheng L, Chiang WL, Sheng Y, Zhuang S, Wu Z, Zhuang Y, et al. Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. NeurIPS Datasets and Benchmarks; 2023.](https://arxiv.org/abs/2306.05685)
35. [Hugging Face, UKP Lab. sentence-transformers (Apache-2.0). GitHub; 2026.](https://github.com/huggingface/sentence-transformers)
36. [Lù XH. bm25s: fast lexical search in Python (MIT). GitHub; 2026.](https://github.com/xhluca/bm25s)
37. [Garcia A. sqlite-vec: a vector search SQLite extension. GitHub; 2026.](https://github.com/asg017/sqlite-vec)
38. [MinishLab. model2vec: fast state-of-the-art static embeddings (MIT). GitHub; 2026.](https://github.com/MinishLab/model2vec)
39. [Lütke T. qmd: on-device search engine for Markdown notes, docs and transcripts (MIT). GitHub; 2026.](https://github.com/tobi/qmd)
40. [Sentence Transformers. all-MiniLM-L6-v2 (model card). Hugging Face; 2021.](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
41. [BAAI. bge-small-en-v1.5 (model card). Hugging Face; 2023.](https://huggingface.co/BAAI/bge-small-en-v1.5)
42. [Sentence Transformers. cross-encoder/ms-marco-MiniLM-L6-v2 (model card). Hugging Face; 2021.](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2)
43. [Dhuliawala S, Komeili M, Xu J, Raileanu R, Li X, Celikyilmaz A, et al. Chain-of-verification reduces hallucination in large language models. Findings of ACL; 2024.](https://arxiv.org/abs/2309.11495)
44. [Chen T, Wang H, Chen S, Yu W, Ma K, Zhao X, et al. Dense X retrieval: what retrieval granularity should we use? EMNLP; 2024.](https://arxiv.org/abs/2312.06648)
45. [Roberts C. Information structure in discourse: towards an integrated formal theory of pragmatics. Semantics and Pragmatics; 2012 (1996).](https://semprag.org/index.php/sp/article/view/sp.5.6)
46. [Zhang MJQ, Knox WB, Choi E. Modeling future conversation turns to teach LLMs to ask clarifying questions. ICLR; 2025.](https://arxiv.org/abs/2410.13788)
47. [European Commission. Once-only principle system: a breakthrough for the EU's digital single market. European Commission news; 2020.](https://commission.europa.eu/news-and-media/news/once-only-principle-system-breakthrough-eus-digital-single-market-2020-11-05_en)
48. [Krimmer R, Prentza A, Mamrot S, editors. The once-only principle: the TOOP project. Lecture Notes in Computer Science 12621. Springer; 2021.](https://link.springer.com/content/pdf/10.1007/978-3-030-79851-2.pdf)
49. [Sumers TR, Yao S, Narasimhan K, Griffiths TL. Cognitive architectures for language agents. Transactions on Machine Learning Research; 2024.](https://arxiv.org/abs/2309.02427)
50. [Park JS, O'Brien JC, Cai CJ, Morris MR, Liang P, Bernstein MS. Generative agents: interactive simulacra of human behavior. UIST; 2023.](https://arxiv.org/abs/2304.03442)
51. [Packer C, Wooders S, Lin K, Fang V, Patil SG, Stoica I, Gonzalez JE. MemGPT: towards LLMs as operating systems. arXiv; 2023.](https://arxiv.org/abs/2310.08560)
52. [Letta. Agent memory and architecture (documentation). docs.letta.com; 2026.](https://docs.letta.com/guides/agents/architectures/memgpt)
53. [Xu W, Liang Z, Mei K, Gao H, Tan J, Zhang Y. A-MEM: agentic memory for LLM agents. NeurIPS; 2025.](https://arxiv.org/abs/2502.12110)
54. [LangChain. LangMem conceptual guide: long-term memory. LangMem documentation; 2025.](https://langchain-ai.github.io/langmem/concepts/conceptual_guide/)
55. [Maharana A, Lee DH, Tulyakov S, Bansal M, Barbieri F, Fang Y. Evaluating very long-term conversational memory of LLM agents. ACL; 2024.](https://arxiv.org/abs/2402.17753)
56. [Wu D, Wang H, Yu W, Zhang Y, Chang KW, Yu D. LongMemEval: benchmarking chat assistants on long-term interactive memory. ICLR; 2025.](https://arxiv.org/abs/2410.10813)
57. [Lebo T, Sahoo S, McGuinness D, editors. PROV-O: the PROV ontology. W3C Recommendation; 2013.](https://www.w3.org/TR/prov-o/)
58. [Shrestha L, McKeown K. Detection of question-answer pairs in email conversations. COLING; 2004.](https://aclanthology.org/C04-1128/)
59. [Cong G, Wang L, Lin CY, Song YI, Sun Y. Finding question-answer pairs from online forums. SIGIR; 2008.](https://www.microsoft.com/en-us/research/publication/finding-question-answer-pairs-from-online-forums-2/)
60. [Prasad A, Bui T, Yoon S, Deilamsalehy H, Dernoncourt F, Bansal M. MeetingQA: extractive question-answering on meeting transcripts. ACL; 2023.](https://aclanthology.org/2023.acl-long.837)
61. [Hsueh PY, Moore JD. What decisions have you made?: automatic decision detection in meeting conversations. NAACL-HLT; 2007.](https://aclanthology.org/N07-1004/)
62. [Fernández R, Frampton M, Ehlen P, Purver M, Peters S. Modelling and detecting decisions in multi-party dialogue. SIGdial; 2008.](https://aclanthology.org/W08-0125/)
63. [Bui TH, Frampton M, Dowding J, Peters S. Extracting decisions from multi-party dialogue using directed graphical models and semantic similarity. SIGdial; 2009.](https://aclanthology.org/W09-3934/)
64. [He L, Lewis M, Zettlemoyer L. Question-answer driven semantic role labeling: using natural language to annotate natural language. EMNLP; 2015.](https://aclanthology.org/D15-1076/)
65. [Nogueira R, Yang W, Lin J, Cho K. Document expansion by query prediction. arXiv; 2019.](https://arxiv.org/abs/1904.08375)
66. [Snodgrass RT. Developing time-oriented database applications in SQL. Morgan Kaufmann; 1999.](https://smsf.cs.arizona.edu/~rts/tdbbook.pdf)
67. [Alchourrón CE, Gärdenfors P, Makinson D. On the logic of theory change: partial meet contraction and revision functions. Journal of Symbolic Logic; 1985.](https://doi.org/10.2307/2274239)
68. [Hansson SO. Logic of belief revision. Stanford Encyclopedia of Philosophy; 2020 ed.](https://plato.stanford.edu/archives/sum2020/entries/logic-belief-revision/)
69. [Zhang MJQ, Choi E. SituatedQA: incorporating extra-linguistic contexts into QA. EMNLP; 2021.](https://arxiv.org/abs/2109.06157)
70. [Vu T, Iyyer M, Wang X, Constant N, Wei J, Wei J, et al. FreshLLMs: refreshing large language models with search engine augmentation. Findings of ACL; 2024.](https://arxiv.org/abs/2310.03214)
