# IELTS content and assessment notes

## Public criteria used

- Writing: Task Achievement (Task 1) / Task Response (Task 2), Coherence and Cohesion, Lexical Resource,
  Grammatical Range and Accuracy.
- Speaking: Fluency and Coherence, Lexical Resource, Grammatical Range and Accuracy, Pronunciation.

These are the four publicly described criterion names. The feedback in this project consists of **original explanatory
text and paraphrases**, not verbatim official descriptors. Sources for RAG guides are labelled as paraphrased and
`verified: false`; the application never invents an official rule.

## Rules and solving methods by question type

`datasets/strategies/question_types.json` is the single source of truth for **how to solve each question type**.
It currently holds 30 entries: 14 Reading types, 10 Listening types, 3 Writing task types (with 15 chart/letter/essay
variants) and 3 Speaking parts. Each entry has a Vietnamese `rule_vi`, ordered `steps_vi`, `traps_vi`, provenance and
`verified: false`. It is exposed through `GET /knowledge/strategies`, attached to questions and graded results, shown
in the four skill pages, and converted into four per-skill RAG guides.

## Consolidated skim / scan / locate / full-sentence method

`datasets/strategies/master_methods.json` adds six cross-skill guides: the 10-second universal
loop, SKIM 60s (map each paragraph), SCAN 20–30s (paraphrase anchors), evidence location labelled
`P#-C#`, full-sentence completion (predict word class, copy verbatim, count words, re-read the
whole sentence), and a quick-reference matrix covering every Reading type plus Listening tasks.
It is served by `GET /knowledge/master-methods`, bundled into the static site, shown in the
Reading/Listening/Knowledge pages, and indexed as six RAG guides. Reading/Listening questions and
graded results also carry a `location` field naming the supporting paragraph/sentence or
transcript line. All entries are internal heuristics with `verified: false`.

These are **original study heuristics**, not official IELTS regulations or examiner descriptors. Where a question type
is not yet exercised in the bundled content (for example Reading Note Completion or Listening Summary Completion),
the method is still available for future exercises. The platform never presents a memorisation script or a guaranteed
score.

## Band estimates

Writing and speaking outputs are half-band **ranges** derived from evidence available in the submitted text
(length, structure, lexical diversity, discourse markers, grammar patterns, filler frequency, speech rate).
They are not examiner judgements. Empty or very short input produces an explicit insufficient-evidence note
instead of a confident band.

## Diagnostic integrity

- Objective items use answer keys and report how many items were answered.
- Text-only tasks are labelled by basis and confidence.
- Listening diagnostic items use transcripts (`audio_status: text_proxy`) and cannot measure decoding of speech.
- Pronunciation receives `estimated_range: null` when no audio analysis was performed.
- Vietnamese explanations are the default for beginner/intermediate learners; English is progressively emphasised.

## Licensing and authenticity

All passages, transcripts, prompts, vocabulary entries, cue cards and mock exams in `datasets/` are original.
No Cambridge IELTS papers or copyrighted test banks are copied. Mock exams are explicitly labelled unofficial
practice simulations. Audio is never fabricated; users must supply their own lawful recordings.

## Pedagogical guardrails

- No completion guarantee for Band 6.0 anywhere in the UI or API.
- Adaptive recommendations prioritise recurring mistakes and overdue vocabulary over mastered material.
- Wrong answers include evidence, paraphrase analysis and a Vietnamese explanation, not just a key.
- Writing feedback teaches revision through issue detection and corrected sentences rather than rewriting the essay.
- Speaking suggested answers are generated only after a response and are marked as practice versions, not scripts to memorise.
