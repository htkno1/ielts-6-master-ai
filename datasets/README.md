# Dataset provenance and licensing

This file records the origin of the dataset files and what may safely be reused. It does **not** grant rights to third-party material.

## Datasets authored for this project

| Dataset | Files | Provenance | Content notes |
| --- | --- | --- | --- |
| Vocabulary | `vocabulary/vocabulary.json` | Originally written for this project. 72 entries: six words for each of the 12 IELTS topics in `docs/CONTRACT.md`. IPA transcriptions, definitions, Vietnamese meanings, examples, collocations, synonyms/antonyms and learner-mistake notes are newly authored. | No word lists, definitions or example sentences were copied from Cambridge/IELTS publications or commercial vocab books. Standard dictionary facts (spellings, IPA, meanings) are not owned by any single publisher; the surrounding text is original. |
| Grammar | `grammar/grammar.json` | Originally written for this project. 12 entries, one per contract topic, with English and Vietnamese explanations, examples and three auto-gradable exercises each. | Explanations and exercise items are original; they are not taken from past papers or grammar workbooks. |
| Reading | `reading/exercises.json` | Five original passages (urban green spaces, urban rivers, sleep and memory, a community library, battery-metal recycling) written for this project, with questions, glossaries and paraphrase notes authored alongside them. | No Cambridge/IELTS reading passage, question, answer key or artwork is reproduced. Passage word counts are kept within the 250–400 range required by the contract. |
| Listening | `listening/exercises.json`, `listening/ASSETS.md` | Four original transcript-based exercises (Sections 1–4) written for this project. `audio_status` is `"not_available"` and `audio_url` is `null` for every exercise. | No audio is supplied and no audio is pretend-generated. `ASSETS.md` explains how a user can attach their own audio with a licence they actually hold. Text transcripts are not a replacement for real listening practice. |

## Licensing position

- All prose in the four datasets above is original material created for this repository. Treat it as project-local educational content; redistribution rights are governed by the licence of this repository, not by any external publisher.
- IPA symbols, ordinary vocabulary, common grammatical rules and general scientific background are factual material and are not claimed as proprietary.
- No official IELTS/Cambridge past-paper content, no copied textbook passage, and no unlicensed audio is included in these files.
- If you add audio or other external material, record its true source and licence in `listening/ASSETS.md` (via the asset-registration fields) and do not redistribute it unless the licence permits that.

## Other dataset directories

The repository also contains `diagnostic/`, `exams/`, `roadmap/`, `speaking/` and `writing/` directories. They were outside the scope of this dataset-authoring work, so no provenance claim is made for them here. Consult the files in those directories and the repository history before relying on or redistributing their contents.
