# Never ask a stakeholder twice: prior art for a question-first memory (research, part 1 of 2)

Date: 2026-12-14. Scope of this part: design rationale capture, ADRs, FAQ mining and KCS, requirements elicitation and traceability, organisational memory, and project registers (RAID, open-issue lists, decision logs). Part 2 covers the remaining themes. Every claim below carries a numbered source; claims I could not verify from a source are marked **unverified**.

## Summary

**The problem has old names.** The failure in view: a stakeholder is asked questions they have already answered. Fifty years of practice have names for the pieces of the cure: the *issue* (a question that needs an answer) of Issue-Based Information Systems [1][2]; the *question* of QOC, which represents "an agreed characterization of the issues raised" rather than the exact words said in a meeting [3]; KCS's rule "search early, search often" and its rule that a search which finds nothing becomes the first draft of a new article [4][5]; Answer Garden's design, where a question goes to a human expert only when the database does not answer it, and the answer is added back so the database grows [6][7]; IEEE 830's "TBD", which must carry why it is unknown, what will resolve it, who is responsible and by when [8]; Volere's "Open Issues", "issues that have been raised and do not yet have a conclusion" [9]; and the meeting *parking lot* [10]. None of these sources organises a whole organisation's knowledge by question across email, chat, annotations and meetings; IBIS (the question is the root node) and Answer Garden (a question-and-answer base grown from real asks) come closest.

**What failed, and why.** Capture failed far more often than representation did. The people who must do the extra recording are rarely the ones who benefit [11]; rationale capture is "the first to be trimmed" when time is scarce [3]; after more than 30 years it is still unclear whether the value of rationale justifies the cost of collecting it [12]. The pattern repeats in every neighbouring field: about half of the GitHub repositories that adopted ADRs hold only one to five of them [13]; at NASA, 23% of program and project managers had submitted a lesson in two years against 43% who had not, with "lack of time" and "intolerance for mistakes" named as barriers [14]; Answer Garden's field database was too thin, and a third of users found the answers too general or too detailed [6]. Retrieval failed too: exact duplicate questions are "very rare", since people ask the same thing in different ways [15], and most lessons-learned repositories were "passive standalone" systems that decision makers had to remember to search [16].

**Why agents change the economics, and what they do not change.** When agents do the capture, the human cost of recording drops to about zero, and the agent that records is also the agent that will later ask, which removes Grudin's split between who works and who benefits [11]. Lookup can be enforced at the one moment that matters, the moment of asking, which is what KCS tries to achieve through discipline [4] and Weber et al. through "active" delivery into decisions [16]. What does not change: extraction is imprecise (LLM-generated design rationale reached a precision of about 0.27 against experts [17]), answers go stale as requirements shift [18], and an answer that fits one asker may not fit another [6]. So every answer must keep its source and its words, and an answer the agent inferred is something to *confirm*, never a reason to ask from scratch.

**Which form fits.** A **question ledger with a status lifecycle**, shaped as "IBIS-lite": question nodes, answer nodes with provenance, a few typed links, and KCS-style states; not full IBIS or QOC, whose argument graphs were costly to keep and of mixed proven value [19][3]. Decisions stay in ADRs; the ledger links to them.

**Top three borrowings.**

1. **The question as a first-class record with one canonical wording and many phrasings**, as IBIS issues [2], QOC's agreed questions [3], Stack Overflow's duplicates kept as signposts [20], and QnAMaker's several questions per answer [21] all do.
2. **The ask gate: search before asking, and a failed search becomes an open question.** This is KCS's "searching is creating" and its Work-in-Progress article, saved before a resolution exists [5][22], applied to every outgoing interview, email or issue comment.
3. **Provenance on every answer and IEEE 830's four fields on every open question**: who said it, where, when and in which words (pre-requirements traceability [23], contribution structures [24]); and for each open question, why it is open, what would resolve it, who owns it and by when [8].

The minimal field set, the statuses and the link types are in section 7.

## 1. Design rationale capture

### What it is, and the terms

Design rationale (DR) is the record of *why* an artefact is as it is: the questions faced, the options considered and the arguments for and against them. The founding notation is **IBIS** (Issue-Based Information System), introduced by Kunz and Rittel in a 1970 Berkeley working paper to support the coordination and planning of political decision processes [1][2]. IBIS has three node types: **issues** (questions that need answers), **positions** (candidate answers, attached only to issues) and **arguments** (pros and cons, attached to positions) [2]. Rittel and Noble later argued that IBIS makes decision-making transparent, in the sense that one can trace back how a decision was made [2]. (The 1970 paper itself is a scanned working paper I could not read in machine form, so its typology of issues is **unverified** here.)

**gIBIS** (Conklin and Begeman, 1988) put IBIS on a networked hypertext tool so that a team could build and browse a typed IBIS network together [25]. The original paper describes nine link types with rules on where each may go: *responds-to* (position to issue, and only there), *supports* and *objects-to* (argument to position), *generalizes* and *specializes* (issue to issue), and *questions* and *is-suggested-by* (an issue raised by any other node) [25]. Later RDF vocabularies of IBIS add a *replaces* relation between nodes of the same type [26]. **itIBIS** was the text version; both were trialled on software development at NCR [27][28]. Conklin's later **dialogue mapping** uses IBIS live in meetings, with the **Compendium** tool [29][2].

The textbook split is between **process-oriented** rationale (IBIS and its descendants, recorded during meetings, keeping the order of deliberation) and **structure-oriented** rationale (design space analysis) [3]. **QOC** (Questions, Options, Criteria; MacLean, Young, Bellotti and Moran, 1991) maps a design space with questions, options that answer them, criteria to compare options, and **assessments** of whether an option supports or challenges a criterion [30]. Two QOC points matter here. It is "not so important that the questions recorded are the actual questions asked during design meetings"; they "represent an agreed characterization of the issues raised" [3]; and QOC is specific to design, while IBIS issues can be about any topic [30]. **DRL** (Decision Representation Language; Lee, 1989; Lee and Lai, 1991) names the same three things *decision problem*, *alternatives* and *goals*, has a formal semantics, and tracks dependencies between decision problems so that a change in one propagates to those that depend on it [31][32][3].

In software architecture the same idea became **architectural design decisions** as first-class entities. Bosch argued that once a number of design decisions are made "the rationale behind the architecture is quickly lost" [33]; Jansen and Bosch named the loss **knowledge vaporization** and proposed treating an architecture as a set of explicit design decisions [34]. Kruchten, Lago and van Vliet's ontology gives decisions a lifecycle (states such as *idea*, *tentative*, *decided*, *approved* and *rejected*) and typed relationships such as *enables*, *subsumes* and *conflicts with* (two decisions mutually exclusive) [35][36]. (Further states, *challenged* and *obsolesced*, appear in secondary copies of Kruchten's 2004 paper that I could not check: **unverified**.) Zimmermann et al. modelled decisions as a graph of **issues**, **alternatives** and **outcomes**, linked by containment, decomposition, *trigger* dependencies and compatibility relations, and used it to build a *reusable* model of issues for one class of systems [37]. That separation, a reusable question apart from the outcome reached in one project, is the most directly transferable idea in this section.

### Key works

Seminal: Kunz and Rittel 1970 [1]; Conklin and Begeman 1988 [25]; MacLean et al. 1991 [30]; Lee and Lai 1991 [32]; Conklin and Burgess Yakemovic 1991 [27]; Buckingham Shum and Hammond 1994 [19]; Shipman and McCall 1997 [38]. Architecture: Bosch 2004 [33]; Jansen and Bosch 2005 [34]; Tang et al. 2006 [39]; Kruchten et al. 2006 [35]; Zimmermann et al. 2009 [37]; the book *Rationale-Based Software Engineering*, which has a section titled "The Rationale Capture Problem" [40]. Recent, automatic: rationale mining from 1.5 million Python development emails [41]; DRMiner, which mines rationale from Jira issue logs with an LLM [42]; LLM-generated rationale for architecture decisions [17].

### Evidence, including against

- **The capture problem.** Grudin's first reason why groupware fails is "the disparity between who does the work and who gets the benefit" [11]. His later chapter on design capture weighs the cost of capture against its benefits; later DR papers quote it as warning that a project which diverts resources to capturing rationale "may reduce its likelihood of surviving or succeeding" (I read the quotation in secondary sources, not the chapter) [43]. Dix et al. note that the overhead of post hoc design space analysis is "the first to be trimmed" when time is scarce [3].
- **Mixed results on use.** Buckingham Shum and Hammond's review of argumentation-based DR found that the evidence for its two central claims (that argumentation is a useful way to express rationale, and that designers can use the notations) was not convincing, while some signs suggested it helps certain kinds of reasoning and that the records can be useful later [19]. Burge, after "more than 30 years" of work, found many rationale systems with little or no empirical evaluation and few studies of what practitioners need, and asked whether the value of rationale justifies the cost of collecting it [12].
- **Practitioners value it but do not record it.** In a survey of 81 architects, practitioners said documenting rationale matters and that they use it to reason about choices, but reported barriers to documenting and using it [39].
- **Field use of IBIS.** Conklin and Burgess Yakemovic report on NCR's use of itIBIS and gIBIS [27][28]. Secondary sources say the record was treated as expendable under deadline pressure and that designers disliked recording options they rejected; I could not read the papers in full, so these two points are **unverified**. Claims that dialogue mapping reduces redundancy in meetings are user reports, not independent results [2].
- **The capture-then-structure alternative.** Shipman and McCall proposed capturing ordinary design communication and structuring it into argumentation incrementally, over time, rather than asking designers to write argumentation in the moment [38]. Shipman and Marshall drew on their own systems to argue that requiring users to formalise is itself harmful ("formality considered harmful"); I could verify only the citation and a secondhand summary of this paper [44].
- **Automation is now feasible but imprecise.** A heuristic Rationale Miner ranked rationale sentences in Python's mailing lists well enough that the top ten ranked results at message level captured 74% and 86% of rationale sentences (two settings) [41]. DRMiner combines an LLM with features of online discussions to mine rationale from issue logs [42]. When five LLMs generated rationale for 100 architecture problems drawn from Stack Overflow and GitHub, precision was 0.267 to 0.278 and recall 0.627 to 0.715 against experts: they found most of what experts wrote but added much that experts did not [17].

### What to borrow for an agent-maintained ledger

- **Node types**: *question* (IBIS issue), *answer* (IBIS position), *argument* (optional, pro/con, only when a stakeholder gave a reason). Keep arguments optional; the evidence says full argument graphs are costly to keep [19][3].
- **The agreed wording**: store the canonical question as an agreed characterisation, as QOC does, and keep the words actually used as separate phrasings [3].
- **Link types**: *answers* (responds-to), *refines* / *generalizes* (specializes / generalizes), *raised-by* (is-suggested-by: a question raised by an answer, a document or an annotation), *supersedes* (replaces) [25][26]; *depends-on* from DRL's dependencies between decision problems [3] and Zimmermann's trigger relation [37]; *conflicts-with* from Kruchten [36].
- **Reusable question, local answer**: separate a reusable question ("Who approves spend above the threshold?") from the answer given in one client or project context, as Zimmermann separates issues from outcomes [37].
- **Capture from communication, structure later**: let the agent extract questions and answers from the messages, annotations and notes that already exist, as Shipman and McCall proposed [38]; never ask a stakeholder to fill in a form.

## 2. Architecture decision records (ADRs)

### What it is, and the terms

An **ADR** is a short text file recording one architecturally significant decision. Nygard's 2011 format has five parts: a **title** (a short noun phrase), **context** ("the forces at play", in value-neutral language), **decision** ("our response to these forces", in active voice), **status** (*proposed* or *accepted*, later *deprecated* or *superseded*) and **consequences** (all of them, not only the positive ones) [45]. A reversed decision is kept and marked superseded. The motivation is the newcomer who otherwise can only "blindly accept" or "blindly change" a past decision [45].

**MADR** (Markdown Architectural Decision Records, version 4.0.0 of 2024-09-17) adds structure: a "Context and Problem Statement", where the author "may want to articulate the problem in form of a question"; considered options; a decision outcome; and optional metadata naming the **decision-makers**, those **consulted** (two-way communication, typically subject-matter experts) and those **informed** (one-way) [46]. Its status values are *proposed*, *rejected*, *accepted*, *deprecated* and *superseded by ADR-NNNN* [46]. **Y-statements**, which Zimmermann presented at SATURN 2012, compress a decision into one sentence: "In the context of …, facing …, we decided for …, to achieve …, accepting that …", with an optional "because" clause for rationale that does not fit the trade-off [47]. (Some versions add "and neglected …" for rejected options; I could not see the template text itself, which is an image: **unverified**.)

**Tooling**: `adr-tools` keeps numbered Markdown records in the repository, and `adr new -s 9 …` creates a record that supersedes record 9 [48]. **Log4brains** publishes ADRs as a static site from a patched MADR template, identifying records by filename slug rather than number [49].

### The question an ADR answers

Nygard's format has no question field: the question is implicit in the *context* (the forces) and the *title* (a noun phrase naming the topic) [45]. MADR invites stating it as a question [46]; the Y-statement's "facing …" clause names the concern the decision addresses [47]; Zimmermann's decision model makes it explicit as an *issue* node with alternatives and an outcome [37]. To extract the question from an existing ADR, the reliable recipe across these templates is: the topic from the title, the concern from the context (or the "facing" clause), and the options from the considered options; phrase it as "Given <forces>, which <topic> should we choose?". This recipe is my synthesis from the templates, not a published method.

### Evidence, including against

- **Adoption is low and often stops early.** A mining study of GitHub found ADR use rising each year but still rare; about half of the repositories with ADRs hold only one to five, which the authors read as "tried but not yet definitively adopted"; where ADRs are used systematically, recording decisions is a team activity of two or more people over a long period; Nygard's template is the most common [13].
- **Incentives are misaligned.** A 2026 study attributes abandonment partly to the author paying the documentation cost up front while future maintainers get the benefit, the same asymmetry Grudin described [50][11].
- **LLMs can draft them.** GPT-class models produced relevant *Decision* sections from a *Context*, below human quality but useful as an aid [51]. Giving the model the last three to five prior ADRs as context beat no context, and the full history added little over a short recent window [50].

### What to borrow

- **Supersede, never delete**: a changed answer gets a new record that supersedes the old, which stays readable [45][48].
- **Status values** for decision-type questions: *proposed*, *accepted*, *rejected*, *deprecated*, *superseded* [46].
- **Consulted / informed**: record whom a question was put to (consulted) and who was told the answer (informed) [46]. "Consulted" is exactly the field an ask gate needs to know it should not consult the same person again.
- **An explicit question line** in every new ADR (MADR's optional suggestion made mandatory), so each ADR is indexable as the answer to a ledger question [46].
- **Scope**: ADRs record decisions; many questions put to stakeholders are facts or preferences ("which system holds the master data?"), which IBIS covers and ADRs do not [30]. The ledger should hold all kinds and link decision-type questions to their ADR.

## 3. FAQ mining, question-answer knowledge bases and KCS

### What it is, and the terms

**FAQ retrieval** answers a new question by finding a stored question that means the same and returning its answer. FAQ Finder treated FAQ files as its knowledge base, retrieved existing answers rather than generating new ones, and found that combining semantic and statistical matching beat either alone [52]. **Question-answer pair extraction** mines pairs from conversations: from email threads, where features of the thread structure improved on lexical similarity alone [53]; from forum threads, as question detection followed by answer detection [54]; and from meetings, where MeetingQA built a dataset of questions participants actually asked, with answers that can span several turns and speakers (best model F1 57.3 against 84.6 for humans) [55], and MeeQA built about 48,000 question-answer pairs from 422 meeting transcripts [56]. **Community question answering (CQA)** includes **question-question similarity**: SemEval-2016 Task 3, subtask B, reranks previously asked questions for a new one, on the premise that the answers to a similar question should also answer the new one [57]. **Duplicate question detection** on Stack Overflow found exact duplicates very rare and many duplicates asked in different ways [15].

Industry products took the same path. Microsoft's QnAMaker extracted question-answer pairs from semi-structured documents (FAQ pages, manuals) by layout analysis into an "intent tree", allowed several questions per answer (averages of 1.0 to 12.5 per QA pair across the reported bots), and suggested new alternate questions by active learning, with an acceptance-to-rejection ratio of 0.31 for those suggestions [21]. Google's Agent Assist takes an "FAQ pair" per row of a two-column file [58]. A 2024 contact-centre system built its FAQ from about 30,000 call transcripts: an LLM extracts candidate customer questions, a critic drops greetings and verification turns, embeddings and k-means group them, and an LLM consolidates each cluster into one representative question with its frequency; in live calls it first matches the conversation against the FAQ and falls back to retrieval-augmented generation only when no FAQ fits [59].

**Stack Overflow's duplicate policy** is a working answer to "same question, different words": a question closed as a duplicate is usually kept, marked "[duplicate]" and linked to the original, as "a signpost", so that people who phrase the question differently still find the answer [20]. Spolsky's 2011 post asked the community to build "a library of canonical questions and answers" and close exact duplicates against them, while welcoming variants that differ in wording or circumstances [60].

**KCS** (Knowledge-Centered Service, formerly Knowledge-Centered Support; Consortium for Service Innovation, development since 1992, v6 in 2016) treats knowledge as "the by-product of interaction" [61][62]. Its Solve Loop has four practices: **Capture** (techniques: capture knowledge in the moment, capture the requestor's context, *searching is creating*), **Structure** (a simple template; complete thoughts, not complete sentences), **Reuse** (*search early, search often*; seek to understand what we collectively know; linking) and **Improve** (*reuse is review*; flag it or fix it; licence to modify) [61]. The searching rules are the core of the "never twice" problem: "we seek to understand before we seek to solve"; searching early, in the requestor's own words, avoids re-solving what is already solved; the search words are "candidate content" for a new or improved article [4]; and when nothing is found, the search becomes "the beginning of a new KCS article", saved as **Work in Progress** "even if we don't yet have a resolution" [5]. KCS article confidence states are **Work in Progress** (no resolution yet; visible so colleagues see the issue is being worked and avoid duplicate effort), **Not Validated** (resolution present, confidence low), **Validated** (complete, reusable, trusted; can be shown to a wider audience) and **Archived** (no value; hidden from search but still reachable from linked incidents and restorable) [22].

### Evidence, including against

- **Matching works only with phrasing variety.** Duplicates are rarely exact [15], which is why both Stack Overflow and QnAMaker keep several phrasings per answer [20][21].
- **Extraction from conversations is still hard.** On real meeting questions the best extractive model reached F1 57.3 against 84.6 for people [55].
- **FAQ-first works in production, measured loosely.** The contact-centre system reported avoiding 7,391 retrieval calls over about 4,000 calls in two days, but its quality evaluation is qualitative only [59].
- **KCS evidence is mostly self-reported.** Member companies report large benefits, but the summaries I found give no independent metrics, and the Wikipedia article is flagged for promotional tone and unsourced claims [62]. Independent evidence of KCS's effect is **unverified** here.

### What to borrow

- **Canonical question plus phrasings**, each phrasing with its source; never merge two questions by deleting one, only by linking a duplicate to its canonical record [20][21].
- **Searching is creating**: an agent's failed lookup creates the open question record, in the stakeholder's words, before anyone is asked [5].
- **Confidence states**: Work in Progress / Not Validated / Validated / Archived map onto open / answered-unconfirmed / confirmed / retired [22].
- **Reuse is review**: each time an answer is reused (by the gate or in a draft), record the reuse and let the agent flag it if it no longer fits; heavily reused answers earn confirmation first [61].
- **Frequency**: keep a count of how often a question came up, as the contact-centre pipeline does [59]; frequent questions belong in a client-facing FAQ.
- **Two-step matching at the gate**: match against the ledger first, generate or ask only on a miss [59][7].

## 4. Requirements elicitation and traceability

### What it is, and the terms

**Elicitation** is drawing requirements out of stakeholders; interviews are its main technique [63]. **Requirements traceability** is the ability to follow a requirement's life. Gotel and Finkelstein split it into **pre-RS traceability** (the requirement's life before it enters the requirements specification: where it came from, who said it) and **post-RS traceability** (what happens to it afterwards), and found from studies with over 100 practitioners that most problems blamed on poor traceability come from inadequate pre-RS traceability [23]. Their **contribution structures** add a personnel dimension: modelling the network of people behind each requirements artefact, so a requirement can be traced to who contributed it ("personnel-based" traceability) [24].

Standards keep open items explicit. IEEE 830-1998 says an SRS containing "TBD" is not complete, but a TBD is sometimes necessary and must then come with "a description of the conditions causing the TBD (e.g., why an answer is not known)" and "a description of what must be done to eliminate the TBD, who is responsible for its elimination, and by when it must be eliminated" [8]. IEEE 830 is superseded by ISO/IEC/IEEE 29148 [64], whose text I did not check. The Volere template (edition 13) has section 18, **Open Issues**: "issues that have been raised and do not yet have a conclusion", whose motivation is "to bring uncertainty out in the open and provide objective input to risk analysis" [9]. Volere also has a **Waiting Room** (section 26) for requirements deferred beyond the next release, "to ensure that good ideas are not lost", and says its per-requirement shell "can, and should, be automated" [9].

### Evidence, including against

- **Re-asking is a recognised interview mistake.** In a study of 110 students in 28 groups, reviewers wrote that analysts "are not listening … and they sometime ask the same question twice", and criticised questions asked "out of context" when goals and criteria "have already been discussed"; 19 of 28 groups did not summarise their findings back to the customer, which the authors call a best practice [63]. The resulting list has 34 mistakes in 7 themes, and in a second cohort students did not improve across three interviews [63].
- **Answers move.** Practitioners at 12 companies named requirements instability (shifting needs or priorities) a predominant challenge [18], so a recorded answer has a shelf life.
- **Burden reduces later cooperation, with mixed evidence.** Several surveys in one academic year can suppress response to later ones [65]; in long surveys, an extra hour raised the chance that a respondent skipped a question by 10 to 64% [66]. I found no study measuring "stakeholder fatigue" in requirements engineering itself: **unverified** for this field.
- **LLMs can write interview scripts.** Prompt-chained GPT agents generate elicitation interview scripts for training [67]; nothing I found checks a generated script against what the stakeholder already said.

### What to borrow

- **Pre-RS provenance on every answer**: who said it, in which source, when, with the verbatim words and a pointer [23][24].
- **IEEE 830's four fields on every open question**: why it is open, what would resolve it, who is responsible, by when [8].
- **Open Issues as a view**: Volere's section is the ledger's "open" filter for one engagement [9]; the Waiting Room is a *deferred* status [9].
- **Summarise-and-confirm instead of re-ask**: where the ledger holds an answer the agent inferred (from an annotation, say) rather than one the stakeholder stated, the interview should say "we understood X; is that right?", the summary step Bano et al. found most groups skipped [63].
- **Per-stakeholder ask history**: the gate needs to know who was asked what and when, which is contribution structure applied to questions [24].

## 5. Organisational memory and knowledge management

### What it is, and the terms

**Organisational memory** (Walsh and Ungson, 1991) is the framework of where an organisation keeps what it knows: five retention "bins", namely individuals, culture, transformations, structures and ecology [68][69]. **Transactive memory** (Wegner, 1986) is a group's shared "directory" of *who knows what*, built through encoding, storage and retrieval as members exchange information [70]; a later paper adds that directory entries can be *negotiated*, so that a person who accepts responsibility for a domain becomes its known repository [71]. **SECI** (Nonaka, 1994; Nonaka and Takeuchi) describes knowledge creation as conversion between tacit and explicit knowledge through socialisation, externalisation, combination and internalisation [72][73]; Gourlay argued that the evidence for the four modes can be explained more simply and that the model treats knowledge as something managers create [74].

**Answer Garden** (Ackerman and Malone, 1990) is the closest historical precedent for this design [75]. Users browse a branching network of diagnostic questions; if the answer is not there, the question goes by email, anonymously, to a human expert; if the question is common, the expert adds the question and answer to the database, so the database grows as people need it [6]. Answer Garden 2 added an escalation agent: a question goes first to the local work group's chat, then to a bulletin board, then to found experts, help desks or outside consultants, on the reasoning that staying local is cheaper and brings the right context [7].

### Evidence, including against

- **Answer Garden's field study** (35 users, 194 sessions): users wanted an accurate answer fast and did not care who gave it; most negative reactions (83%) came from slow or missing answers; quickly learning that the database had no answer was seen as positive; the database (about 98 nodes) was too small; about a third of users found answers too general or too detailed; some users hesitated to "bother" busy experts; experts wrote long formal answers partly to protect their standing [6]. The author named problematic assumptions: that experts and askers are separate groups, that information fits small static chunks, and that short-term results predict long-term ones [6]. A journal version reports the same study with usage data and lessons for later systems [76]. Answer Garden 2's benefits were argued, not measured: "proof must await field studies" [7].
- **Groupware does not create sharing on its own.** In a consulting firm adopting Lotus Notes, Orlikowski found that where the culture is competitive and individualistic, with few incentives or norms for sharing expertise, groupware is unlikely to produce collaboration [77].
- **Lessons-learned systems.** Software for disseminating lessons "has been shown not to effectively promote knowledge sharing" [78]; most lessons-learned repositories were "passive standalone systems" that decision makers had to search, not integrated into decision-making [16]. At NASA, 23% of managers had submitted a lesson in the past two years and 43% had not; managers found the system hard to sift and named lack of time and a perceived intolerance for mistakes as barriers [14].
- **Internal Q&A products.** The evidence I found for Stack Overflow for Teams is vendor-commissioned (a Forrester study of four customers reporting 191% ROI) and customer stories [79]; independent evidence is **unverified**.

### What to borrow

- **Answer from the base, route only on a miss, add the answer back**: Answer Garden's loop is the ask gate plus write-back [6].
- **Escalate locally first**: before asking a stakeholder, check the team's own records, then colleagues, then the stakeholder; the stakeholder is the most expensive person to ask [7].
- **A transactive directory**: an *addressee* field (who can answer this kind of question), negotiated and kept, so questions go to the right person and not to everyone [70][71].
- **Externalisation by the agent**: the agent turns tacit replies (a comment in a document margin, a line in a call note) into explicit records; the SECI vocabulary is useful, the model's empirical claims are contested [72][74].
- **Active, not passive**: the ledger must sit in the path of the act of asking, or it will be the next unread repository [16][14].

## 6. Open-question registers, RAID logs and decision logs

### What it is, and the terms

A **RAID log** tracks Risks, Assumptions (or Actions), Issues and Dependencies (or Decisions) in one register; suggested fields are an ID, a description, the category, the date identified, an owner, a priority, a status (open, in progress, closed) and an action plan; for decisions, record what was decided, who decided and why [80]. **PRINCE2** keeps an **issue register** whose columns "might include issue ID, issue type, date raised, raised by, description, current status and closure date" [81], with issue types *request for change*, *off-specification* and *problem/concern* (a catch-all for anything else the project manager must resolve or escalate) [82]. The **PMBOK Guide** lists an **assumption log** and an **issue log** among project documents, and PMI's book of forms adds a **decision log** [83]; PMI's own guidance is that a log holds only a few key pieces of information per item, such as number, title and status [84]. In the sources I consulted, neither PRINCE2 nor PMBOK defines a *question log* as such; open questions fall under issues, assumptions or problem/concern (**unverified** beyond those sources). The **parking lot** is the facilitation device for off-agenda questions: write it down visibly and come back to it [10].

### Evidence, including against

- **Registers decay without an owner and a date.** Nielsen Norman Group warns that a parking lot becomes "a graveyard" if items are never revisited, which feels dismissive to the person who raised them; it recommends dedicated time, an owner and a timeline for each item ("who does what, when") and putting the items into the meeting notes [10]. A newspaper column makes the same point: parked items are often forgotten, which makes the technique look like a sham [85].
- **Logs are only as current as their last update**; the RAID guidance asks for regular review, closing resolved items and escalating others [80]. I found no empirical study of RAID-log effectiveness: **unverified**.

### What to borrow

- **Fields**: id, type, date raised, raised by, owner, status, closure date and resolution [81][80].
- **Assumption as a status**: an answer the team is *assuming* without confirmation is an assumption-log entry; in the ledger it is the *inferred* state, to be confirmed [83].
- **Who, what, when on every open item**, or it becomes a graveyard [10].
- **Decision entries carry what, who and why** [80]; in the ledger, a decision-type question links to its ADR.

## 7. Synthesis

### 7.1 Which form fits

| Form | What it gives | Why not as the whole answer |
|---|---|---|
| Full IBIS / gIBIS argument graph | Questions as roots, typed links, traceable reasoning [25] | Arguments are costly to maintain; evidence of use is mixed [19][3] |
| QOC design space | Agreed questions, criteria [30] | Design-specific; post hoc cost [3] |
| One ADR per question | Status, supersession, consulted/informed [45][46] | Decisions only; adoption stalls [13] |
| KCS article base | Search-first discipline, WIP articles, confidence states [22] | Built for support incidents; relies on human discipline |
| RAID / issue register | Owner, date, status [81] | Lists, not linked to sources or to each other |
| **Question ledger, IBIS-lite** | Question and answer nodes with provenance, a few typed links, KCS-style states, IEEE 830 fields | The recommendation |

The ledger takes IBIS's core (question → answer), KCS's process (search first, a failed search becomes a WIP record, reuse is review), ADRs' supersession and consulted/informed fields, IEEE 830's TBD fields for open questions, and Answer Garden's loop (answer from the base, route only on a miss, write the answer back).

### 7.2 What failed, and what changes when agents capture

| Historical failure | Cause in the sources | What agents change | What remains |
|---|---|---|---|
| Rationale and ADRs not recorded | Who works is not who benefits [11][50]; cut under time pressure [3] | Capture costs people nothing; the recording agent is the later asker | The consultant's time to confirm what was captured |
| Thin coverage | Experts must author answers [6][7] | Backfill from existing emails, issues, annotations and notes [41][42][59] | Extraction precision (about 0.27 for generated rationale) [17]; meetings remain hard [55] |
| Repositories not consulted | Passive, standalone systems [16]; hard to sift [14] | Lookup enforced at the moment of asking (a gate on outgoing questions) | False matches across differently phrased questions [15] |
| Answers that do not fit | Too general or too detailed for the asker [6] | Keep the source and verbatim words; the agent adapts | Context still needed; inferred answers need confirming [63] |
| Stale answers | Requirements instability [18] | Dates, supersession and a "reuse is review" flag [45][61] | Someone must notice the world changed |
| Culture and incentives | Competitive cultures do not share [77] | Agents have no status to protect | The people who answer still do |
| Forced formalisation | Formality imposed on users [44] | Agents formalise; people speak as they do | Over-structuring by agents (noise) |

### 7.3 Minimal field set

Question record:

| Field | Meaning | Source of the idea |
|---|---|---|
| `id` | Stable identifier | [81] |
| `question` | Canonical wording, one answerable sentence | [3][30] |
| `phrasings[]` | Words as actually asked, each with source and date | [20][21][4] |
| `kind` | fact / preference / decision / assumption | [30][83] |
| `scope` | Engagement, project or venture; topic tags | [37] |
| `addressee` | Who can answer (person or role) | [70][24] |
| `status` | See 7.4 | [22][46] |
| `raised_by`, `raised_at`, `raised_in` | Who raised it, when, in which source | [81][23] |
| `asked[]` | Each time it was put to someone: whom, when, through which channel (MADR's *consulted*) | [46] |
| `why_open`, `resolves_when`, `owner`, `due` | IEEE 830's TBD fields | [8] |
| `links[]` | Typed links, see 7.5 | [25][36] |

Answer record (one question may have several, over time or per context):

| Field | Meaning | Source of the idea |
|---|---|---|
| `text` | The answer in the ledger's words | [25] |
| `verbatim`, `source_ref` | The stakeholder's exact words and a pointer to the email, annotation, note or issue | [23][24] |
| `answered_by`, `answered_at` | Who said it, when | [24] |
| `basis` | stated (the person said it) / inferred (the agent derived it) | [63][17] |
| `valid_for` | Context in which it holds (engagement, period) | [37][18] |
| `reuse_count`, `last_reused` | Reuse is review | [61] |

### 7.4 Status lifecycle

`open` (KCS Work in Progress: recorded, not yet put to anyone) → `asked` (put to an addressee; do not ask again, chase instead) → `answered` (a stakeholder stated it; KCS Validated) or `inferred` (the agent derived it from a source; KCS Not Validated, PMBOK assumption: confirm, never re-ask) → `superseded` (a newer answer replaces it, kept readable) or `reopened` (challenged by new information) → `retired` (no longer relevant; KCS Archived, hidden from the gate but reachable). Plus `deferred` (parking lot, Volere Waiting Room) for questions parked on purpose. Sources: [22][46][45][9][10][83]; the composition is mine.

### 7.5 Link types

`answers` (answer → question; IBIS responds-to), `duplicate-of` (phrasing or question → canonical; Stack Overflow), `refines` / `generalizes` (IBIS specializes / generalizes), `raised-by` (question → the answer, document or annotation that prompted it; IBIS is-suggested-by), `depends-on` (DRL dependencies, Zimmermann's trigger), `conflicts-with` (Kruchten), `supersedes` (Nygard, IBIS replaces), `decided-in` (question → ADR), `traces-to` (answer → the requirement, issue or deliverable it fed; post-RS traceability). Sources: [25][26][20][3][37][36][45][23].

### 7.6 Where to enforce it

- **The ask gate** (the KCS search, made mandatory): before an interview, email, issue comment or annotation reply with questions leaves, each question is matched against the ledger. Already `answered`: drop it, or turn it into a summarise-and-confirm line if it matters. `inferred`: confirm, do not ask open. `asked` recently: chase, do not re-ask. No match: create an `open` record, then ask [5][63][6].
- **Write-back on every reply**: when an answer arrives in any channel, the agent records it with provenance and links [6][23].
- **Backfill**: run extraction over the existing knowledge base, ADRs, issues, meeting notes, messages, annotations and interview write-ups, to seed the ledger; mark every extracted answer `inferred` until checked [41][42][17].
- **The measure**: the share of outgoing questions that the gate found already answered or already asked, that is, the repeat-ask rate.

### 7.7 Open points for part 2

- Matching quality: how to decide that two differently worded questions are the same at a cost an agent can afford, and how to show the stakeholder-facing cost of a false match (questions wrongly suppressed) [15][57].
- Privacy and provenance: answers from one client's records must not answer another client's question; `scope` must be enforced by the gate.
- **Unverified items in this part**: Kunz and Rittel's issue typology; NCR field findings beyond citation; Kruchten's *challenged* and *obsolesced* states; the "and neglected" clause of Y-statements; ISO/IEC/IEEE 29148's wording; independent evidence for KCS and for Stack Overflow for Teams; any study of stakeholder fatigue specific to requirements engineering.

## REFERENCES

1. [Kunz W, Rittel HWJ. Issues as elements of information systems. Working Paper No. 131, Institute of Urban and Regional Development, University of California, Berkeley; 1970.](https://escholarship.org/uc/item/5cj786v8)
2. [Wikipedia contributors. Issue-based information system. Wikipedia; accessed 2026.](https://en.wikipedia.org/wiki/Issue-based_information_system)
3. [Dix A, Finlay J, Abowd GD, Beale R. Human-Computer Interaction, 3rd ed., chapter 6.5: Design rationale. Pearson; 2004.](https://www.pearson.com/en-us/subject-catalog/p/human-computer-interaction/P200000003330)
4. [Consortium for Service Innovation. KCS v6 Practices Guide, technique 3.1: Search early, search often. library.serviceinnovation.org; 2016.](https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030/030/030/010)
5. [Consortium for Service Innovation. KCS v6 Practices Guide, technique 1.3: Searching is creating. library.serviceinnovation.org; 2016.](https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030/030/010/030)
6. [Ackerman MS. Augmenting the organizational memory: a field study of Answer Garden. Proceedings of CSCW '94, ACM, 243-252; 1994.](https://web.eecs.umich.edu/~ackerm/pub/94b12/cscw94.html)
7. [Ackerman MS, McDonald DW. Answer Garden 2: merging organizational memory with collaborative help. Proceedings of CSCW '96, ACM; 1996.](https://web.eecs.umich.edu/~ackerm/pub/96b22/cscw96.ag2.html)
8. [IEEE. IEEE Std 830-1998, IEEE Recommended Practice for Software Requirements Specifications, section 4.3.3.1: Use of TBDs. IEEE; 1998.](https://doi.org/10.1109/IEEESTD.1998.88286)
9. [Robertson J, Robertson S. Volere Requirements Specification Template, edition 13. Atlantic Systems Guild; 2007.](https://www.volere.org/templates/volere-requirements-specification-template/)
10. [Nielsen Norman Group. Parking lots: a facilitation technique. nngroup.com; accessed 2026.](https://www.nngroup.com/articles/parking-lots/)
11. [Grudin J. Why CSCW applications fail: problems in the design and evaluation of organizational interfaces. Proceedings of CSCW '88, ACM, 85-93; 1988.](https://doi.org/10.1145/62266.62273)
12. [Burge JE. Design rationale: researching under uncertainty. AI EDAM 22(4):311-324; 2008.](https://www.cambridge.org/core/journals/ai-edam/article/abs/design-rationale-researching-under-uncertainty/CA05C6AE6DDD832D828B28590ACAE23D)
13. [Buchgeher G, et al. Using architecture decision records in open source projects: an MSR study on GitHub. IEEE Access 11:63725-63740; 2023.](https://doaj.org/article/f838f2a538ea48e7a3b15ce99befe612)
14. [US General Accounting Office. NASA: better mechanisms needed for sharing lessons learned. GAO-02-195; 2002.](https://www.govinfo.gov/content/pkg/GAOREPORTS-GAO-02-195/html/GAOREPORTS-GAO-02-195.htm)
15. [Ahasanuzzaman M, Asaduzzaman M, Roy CK, Schneider KA. Mining duplicate questions in Stack Overflow. Proceedings of MSR 2016, ACM, 402-412; 2016.](https://clones.usask.ca/pubfiles/articles/AhasanuzzamanDuplicateMSR2016.pdf)
16. [Weber R, Aha DW, Branting LK, Lucas JR, Becerra-Fernandez I. Active case-based reasoning for lessons delivery systems. Proceedings of FLAIRS-2000, AAAI; 2000.](https://cdn.aaai.org/FLAIRS/2000/FLAIRS00-033.pdf)
17. [Zhou X, Li R, Liang P, Zhang B, Shahin M, Li Z, Yang C. Using LLMs in generating design rationale for software architecture decisions. arXiv:2504.20781; 2025.](https://arxiv.org/abs/2504.20781)
18. [Palomares C, Franch X, Quer C, Chatzipetrou P, Lopez L, Gorschek T. The state-of-practice in requirements elicitation: an extended interview study at 12 companies. Requirements Engineering Journal (arXiv:2102.11556); 2021.](https://arxiv.org/abs/2102.11556)
19. [Buckingham Shum S, Hammond N. Argumentation-based design rationale: what use at what cost? International Journal of Human-Computer Studies 40(4):603-652; 1994.](https://dblp1.uni-trier.de/rec/journals/ijmms/ShumH94.html)
20. [Stack Overflow. Duplicate questions (help center, Stack Overflow for Teams). stackoverflowteams.com; accessed 2026.](https://stackoverflowteams.com/help/duplicates)
21. [Agrawal P, Menon T, Kamel A, et al. QnAMaker: data to bot in 2 minutes. Companion Proceedings of The Web Conference 2020; 2020.](https://arxiv.org/abs/2003.08553)
22. [Consortium for Service Innovation. KCS v6 Practices Guide, technique 5.2: KCS article state. library.serviceinnovation.org; 2016.](https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030/040/010/030)
23. [Gotel OCZ, Finkelstein ACW. An analysis of the requirements traceability problem. Proceedings of the 1st International Conference on Requirements Engineering, IEEE, 94-101; 1994.](https://discovery.ucl.ac.uk/749/)
24. [Gotel OCZ, Finkelstein ACW. Contribution structures. Proceedings of the 2nd IEEE International Symposium on Requirements Engineering (RE'95); 1995.](https://discovery.ucl.ac.uk/id/eprint/747/1/2.0_contrib.pdf)
25. [Conklin J, Begeman ML. gIBIS: a hypertext tool for exploratory policy discussion. ACM Transactions on Information Systems 6(4):303-331; 1988.](https://doi.org/10.1145/58566.59297)
26. [Taylor D. IBIS (bis) vocabulary, an RDF vocabulary for Issue-Based Information Systems. privatealpha.com ontology archive; 2020.](https://vocab.methodandstructure.com/ibis)
27. [Conklin EJ, Burgess Yakemovic KC. A process-oriented approach to design rationale. Human-Computer Interaction 6(3-4):357-391; 1991.](https://researchr.org/publication/ConklinY91/bibtex)
28. [Burgess Yakemovic KC, Conklin EJ. Report on a development project use of an issue-based information system. Proceedings of CSCW '90, ACM, 105-118; 1990.](https://bibtex.github.io/CSCW-1990-YakemovicC.html)
29. [Conklin J. Dialogue Mapping: Building Shared Understanding of Wicked Problems, chapter 1. Wiley; 2005.](https://www.wiley.com/en-us/Dialogue+Mapping%3A+Building+Shared+Understanding+of+Wicked+Problems-p-9780470017685)
30. [MacLean A, Young RM, Bellotti VME, Moran TP. Questions, options, and criteria: elements of design space analysis. Human-Computer Interaction 6(3-4):201-250; 1991.](https://www.taylorfrancis.com/chapters/edit/10.1201/9781003064053-4/questions-options-criteria-elements-design-space-analysis-allan-maclean-richard-young-victoria-bellotti-thomas-moran)
31. [Lee J. Decision Representation Language (DRL) and its support environment. MIT AI Lab Working Paper 325; 1989.](https://dspace.mit.edu/handle/1721.1/41499)
32. [Lee J, Lai KY. What's in design rationale? Human-Computer Interaction 6(3-4):251-280; 1991.](https://dblp.uni-trier.de/rec/journals/hhci/LeeL91.html)
33. [Bosch J. Software architecture: the next step. Proceedings of EWSA 2004, LNCS 3047, Springer; 2004.](https://www.springerprofessional.de/software-architecture-the-next-step/14188018)
34. [Jansen A, Bosch J. Software architecture as a set of architectural design decisions. Proceedings of WICSA 2005, IEEE, 109-120; 2005.](https://doi.org/10.1109/WICSA.2005.61)
35. [Kruchten P, Lago P, van Vliet H. Building up and reasoning about architectural knowledge. Proceedings of QoSA 2006, LNCS 4214, Springer, 43-58; 2006.](https://doi.org/10.1007/11921998_8)
36. [Szlenk M. Formal semantics of architectural decision models. arXiv:1807.02798; 2018.](https://arxiv.org/abs/1807.02798)
37. [Zimmermann O, Koehler J, Leymann F, Polley R, Schuster N. Managing architectural decision models with dependency relations, integrity constraints, and production rules. Journal of Systems and Software 82(8):1249-1267; 2009.](https://doi.org/10.1016/j.jss.2009.01.039)
38. [Shipman FM III, McCall RJ. Integrating different perspectives on design rationale: supporting the emergence of design rationale from design communication. AI EDAM 11(2):141-154; 1997.](https://www.cambridge.org/core/product/F025C0DDD3C116475771226A571DDF02)
39. [Tang A, Babar MA, Gorton I, Han J. A survey of architecture design rationale. Journal of Systems and Software 79(12):1792-1804; 2006.](https://researchr.org/publication/TangBGH06)
40. [Burge JE, Carroll JM, McCall R, Mistrik I. Rationale-Based Software Engineering. Springer; 2008.](https://link.springer.com/10.1007/978-3-540-77583-6)
41. [Sharma PN, Savarimuthu BTR, Stanger N. Extracting rationale for open source software development decisions: a study of Python email archives. Proceedings of ICSE 2021, IEEE, 1008-1019; 2021.](https://arxiv.org/abs/2102.05232)
42. [Zhao J, Yang Z, Zhang L, Lian X, Yang D. A novel approach for automated design information mining from issue logs. arXiv:2405.19623; 2024.](https://arxiv.org/abs/2405.19623)
43. [Grudin J. Evaluating opportunities for design capture. In: Moran TP, Carroll JM, editors. Design Rationale: Concepts, Techniques, and Use. Lawrence Erlbaum; 1996. p. 453 ff.](https://jonathangrudin.com/publication/evaluating-opportunities-for-design-capture/)
44. [Shipman FM III, Marshall CC. Formality considered harmful: experiences, emerging themes, and directions on the use of formal representations in interactive systems. Computer Supported Cooperative Work 8(4):333-352; 1999.](https://researchr.org/publication/ShipmanM99)
45. [Nygard M. Documenting architecture decisions. Cognitect blog; 2011.](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)
46. [ADR GitHub organization. MADR: Markdown Architectural Decision Records, version 4.0.0. adr.github.io; 2024.](https://adr.github.io/madr/)
47. [Zimmermann O. Architectural decision record, Y-form (Y-statement template). Design Practice Repository; accessed 2026.](https://socadk.github.io/design-practice-repository/artifact-templates/DPR-ArchitecturalDecisionRecordYForm)
48. [Pryce N. adr-tools: command-line tools for working with Architecture Decision Records. GitHub; accessed 2026.](https://github.com/npryce/adr-tools)
49. [Vaillant T. Log4brains: docs-as-code knowledge base for architecture decision records. GitHub; accessed 2026.](https://github.com/thomvaill/log4brains/)
50. [Gupta A, Dhar R, Vaidhyanathan K, Feitosa D. Context matters: evaluating context strategies for automated ADR generation using LLMs. arXiv:2604.03826 (EASE 2026); 2026.](https://arxiv.org/html/2604.03826)
51. [Dhar R, Vaidhyanathan K, Varma V. Can LLMs generate architectural design decisions? An exploratory empirical study. arXiv:2403.01709; 2024.](https://arxiv.org/abs/2403.01709)
52. [Burke RD, Hammond KJ, Kulyukin VA, Lytinen SL, Tomuro N, Schoenberg S. Question answering from frequently asked question files: experiences with the FAQ Finder system. AI Magazine 18(2):57-66; 1997.](https://aitopics.org/doc/journals:19621A43)
53. [Shrestha L, McKeown K. Detection of question-answer pairs in email conversations. Proceedings of COLING 2004, 889-895; 2004.](https://aclanthology.org/C04-1128/)
54. [Cong G, Wang L, Lin CY, Song YI, Sun Y. Finding question-answer pairs from online forums. Proceedings of SIGIR 2008, ACM, 467-474; 2008.](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/07/sigir2008-gao-msra.pdf)
55. [Prasad A, Bui T, Yoon S, Deilamsalehy H, Dernoncourt F, Bansal M. MeetingQA: extractive question-answering on meeting transcripts. Proceedings of ACL 2023; 2023.](https://aclanthology.org/2023.acl-long.837)
56. [Apel R, Braude T, Kantor A, Kolman E. MeeQA: natural questions in meeting transcripts. arXiv:2305.08502; 2023.](https://arxiv.org/abs/2305.08502)
57. [Nakov P, Marquez L, Moschitti A, Magdy W, Mubarak H, Freihat AA, Glass J, Randeree B. SemEval-2016 Task 3: community question answering. Proceedings of SemEval-2016, 525-545; 2016.](https://arxiv.org/abs/1912.01972)
58. [Google Cloud. FAQ assist (Agent Assist documentation). docs.cloud.google.com; accessed 2026.](https://docs.cloud.google.com/agent-assist/docs/faq)
59. [Agrawal G, Gummuluri S, Spera C. Beyond-RAG: question identification and answer generation in real-time conversations. arXiv:2410.10136; 2024.](https://arxiv.org/abs/2410.10136)
60. [Spolsky J. The Wikipedia of long tail programming questions. Stack Overflow blog; 2011.](https://stackoverflow.blog/2011/01/05/the-wikipedia-of-long-tail-programming-questions/)
61. [Consortium for Service Innovation. KCS v6 Practices Guide, section 2: the KCS practices. library.serviceinnovation.org; 2016.](https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030)
62. [Wikipedia contributors. Knowledge-centered support. Wikipedia; accessed 2026.](https://en.wikipedia.org/wiki/Knowledge-centered_support)
63. [Bano M, Zowghi D, Ferrari A, Spoletini P, Donati B. Teaching requirements elicitation interviews: an empirical study of learning from mistakes. Requirements Engineering 24(3):259-289; 2019.](https://par.nsf.gov/servlets/purl/10105611)
64. [IEEE Standards Association. IEEE 830-1998 (superseded by ISO/IEC/IEEE 29148). standards.ieee.org; accessed 2026.](https://standards.ieee.org/standard/830-1998.html)
65. [Porter SR, Whitcomb ME, Weitzer WH. Multiple surveys of students and survey fatigue. New Directions for Institutional Research 2004(121):63-73.](https://doi.org/10.1002/ir.101)
66. [Jeong D, et al. Exhaustive or exhausting? Evidence on respondent fatigue in long surveys. NBER Working Paper 30439; 2022.](https://www.nber.org/papers/w30439)
67. [Gorer B, Aydemir FB. GPT-powered elicitation interview script generator for requirements engineering training. arXiv:2406.11439 (RE 2024 RE@Next!); 2024.](https://arxiv.org/abs/2406.11439v1)
68. [Walsh JP, Ungson GR. Organizational memory. Academy of Management Review 16(1):57-91; 1991. (Record via the citation-context study below.)](https://researchcommons.waikato.ac.nz/entities/publication/8cdc24c9-9612-4789-ad75-c69921c0bd05)
69. [Anderson MH, Sun PYT. What have scholars retrieved from Walsh and Ungson (1991)? A citation context study. Management Learning; 2010.](https://journals.sagepub.com/doi/10.1177/1350507609341091)
70. [Wegner DM. Transactive memory: a contemporary analysis of the group mind. In: Mullen B, Goethals GR, editors. Theories of Group Behavior. Springer; 1986. p. 185-208.](https://dtg.sites.fas.harvard.edu/DANWEGNER/wjh/tm.htm)
71. [Wegner DM, Erber R, Raymond P. Transactive memory in close relationships. Journal of Personality and Social Psychology; 1991.](https://scholar.harvard.edu/sites/scholar.harvard.edu/files/dwegner/files/wegnererberraymond1991.pdf)
72. [Nonaka I. A dynamic theory of organizational knowledge creation. Organization Science 5(1):14-37; 1994.](https://ideas.repec.org/a/inm/ororsc/v5y1994i1p14-37.html)
73. [Wikipedia contributors. SECI model of knowledge dimensions. Wikipedia; accessed 2026.](https://www.wikipedia.org/wiki/SECI_model_of_knowledge_dimensions)
74. [Gourlay S. Conceptualizing knowledge creation: a critique of Nonaka's theory. Journal of Management Studies 43(7):1415-1436; 2006.](https://ideas.repec.org/a/bla/jomstd/v43y2006i7p1415-1436.html)
75. [Ackerman MS, Malone TW. Answer Garden: a tool for growing organizational memory. Proceedings of the ACM Conference on Office Information Systems (COCS), 31-39; 1990.](https://dblp.uni-trier.de/rec/conf/cocs/AckermanM90.html)
76. [Ackerman MS. Augmenting organizational memory: a field study of Answer Garden. ACM Transactions on Information Systems 16(3):203-224; 1998.](https://doi.org/10.1145/290159.290160)
77. [Orlikowski WJ. Learning from Notes: organizational issues in groupware implementation. Proceedings of CSCW '92, ACM, 362-369; 1992.](https://doi.org/10.1145/143457.143549)
78. [Weber R, Aha DW, Becerra-Fernandez I. Intelligent lessons learned systems. Expert Systems with Applications 20(1):17-34; 2001.](https://dblp.dagstuhl.de/rec/journals/eswa/WeberAB01.html)
79. [Stack Overflow. Forrester Consulting TEI study: five ways Stack Overflow for Teams delivered 191% ROI (vendor-commissioned). Stack Overflow blog; 2022.](https://stackoverflow.blog/2022/09/13/forrester-consulting-tei-study-five-ways-stack-overflow-for-teams-delivered-191-roi/)
80. [Asana. RAID log: track risks, assumptions, issues and decisions. asana.com; accessed 2026.](https://asana.com/resources/raid-log)
81. [PRINCE2 Wiki. Issue register (management product). prince2.wiki; accessed 2026.](https://prince2.wiki/management-products/issue-register/)
82. [PRINCE2 Wiki. Change theme: types of issues. prince2.wiki; accessed 2026.](https://prince2.wiki/theme/change)
83. [Author not verified. A Project Manager's Book of Forms, chapter 4: Logs and registers. Wiley; 2023.](https://www.oreilly.com/library/view/a-project-managers/9781119864509/c04.xhtml)
84. [Project Management Institute. Risks, issues, changes: forms and logs. PMI learning library; accessed 2026.](https://www.pmi.org/learning/library/risks-issues-changes-forms-logs-1078)
85. [The Globe and Mail. Don't forget the meeting items you put in the parking lot. theglobeandmail.com; accessed 2026.](https://www.theglobeandmail.com/report-on-business/careers/management/dont-forget-the-meeting-items-you-put-in-the-parking-lot/article5168705/)
