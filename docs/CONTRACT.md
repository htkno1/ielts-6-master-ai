# Internal build contract (authoritative interfaces)

All paths relative to `ielts-6-master-ai/`.

## REST API (`/api/v1`, JSON, Bearer JWT except auth/health)

- `GET /health`
- `POST /auth/register` `{email,password,full_name?,native_language?}` -> `{access_token,token_type,user}`
- `POST /auth/login` `{email,password}` -> same
- `GET /auth/me` -> `{id,email,full_name,native_language,created_at}`
- `GET /diagnostic/questions` -> `{disclaimer, sections:[{key,title,description,items:[{id,skill,type,prompt,options?,audio_status?}]}]}`
- `POST /diagnostic/submit` `{answers:[{item_id,value}],writing_text?,speaking_transcript?}` -> `{profile_id,estimates:{skill:{"estimated_range":[lo,hi],confidence:"low|medium"}},strengths,weaknesses,error_patterns,priorities,schedule,disclaimer}`
- `GET /diagnostic/latest` -> last profile or null
- `GET /learning/roadmap` -> stages array
- `GET /learning/next` -> `{skill,lesson_id,exercise_id,difficulty,reasons,vocabulary,grammar_revision,daily_targets}`
- `GET /learning/lessons/{id}` -> lesson dict
- `POST /learning/lessons/{id}/complete` `{minutes_spent}` -> `{progress_id,completed_at}`
- `GET /listening/exercises?section=&question_type=` -> list (answers excluded)
- `GET /listening/exercises/{id}` -> detail (answers excluded); includes `audio_status`, `audio_url`, `transcript_available`
- `POST /listening/exercises/{id}/submit` `{mode,answers:{},time_spent_seconds}` -> `{score,total,correct,per_question:[...],mistakes:[...],audio_status}`
- `GET /listening/assets`, `POST /listening/assets` `{exercise_id,file_path,original_source,license}` (409 unless file exists)
- `GET /reading/exercises?format=&question_type=`, `GET /reading/exercises/{id}`, `POST /reading/exercises/{id}/submit` same shape + `evidence`,`vocabulary`,`paraphrase_analysis`
- `GET /vocabulary?topic=&level=&limit=&offset=`, `GET /vocabulary/{id}`, `POST /vocabulary/{id}/review` `{rating:0..5}` -> `{interval_days,repetitions,due_at}`, `GET /vocabulary/review/due`, `GET /vocabulary/topics`
- `GET /grammar/topics`, `GET /grammar/topics/{id}`, `POST /grammar/topics/{id}/submit` `{answers:{}}` -> `{score,total,explanations:[]}`
- `GET /writing/prompts?task_type=&format=`, `POST /writing/submissions` `{prompt_id,task_type,essay_text}` -> `{submission_id,criteria,estimated_band_range,strengths,issues,corrected_sentences,paragraph_analysis,exercise,disclaimer,provider}`, `GET /writing/submissions`
- `GET /speaking/questions?part=`, `GET /speaking/cue-cards`, `POST /speaking/sessions` `{part,question_id,audio_filename?,transcript?}` -> `{session_id,transcript,stt_status,metrics,bands,feedback,improved_answer,vocabulary_suggestions,grammar_corrections,note_on_pronunciation,disclaimer,provider}`, `GET /speaking/sessions`, `POST /speaking/sessions/{id}/followup` -> `{question}`
- `GET /mistakes?category=&resolved=`, `POST /mistakes/{id}/resolve`
- `GET /exams`, `POST /exams/{id}/start` -> session, `GET /exams/sessions/{id}`, `PUT /exams/sessions/{id}/answers` `{answers:{}}`, `POST /exams/sessions/{id}/submit` -> analysis, `GET /exams/history`
- `GET /dashboard`, `GET /dashboard/weekly`
- `POST /knowledge/documents` `{title,source,content,metadata?}`, `GET /knowledge/documents`, `POST /knowledge/search` `{query,top_k?,metadata_filter?}`, `GET /knowledge/context?query=`, `GET /knowledge/strategies?skill=&type=`, `GET /knowledge/master-methods?id=`
- Reading/Listening `questions[]` and graded `per_question[]` include `strategy` (when a type matches) and `location` `{paragraph?,sentence?,line?,text?,label_vi?,label_en?}` (only when text evidence is found)

## Python package interfaces

`ai_engine.llm`: `get_llm_provider(provider="auto", api_key=None, model="gpt-4o-mini") -> LLMProvider`;
`LLMProvider.complete(prompt, system=None, max_tokens=1500) -> str`, `.provider_name`, `.is_available()`.
Mock adapter deterministic and offline; OpenAI adapter uses `httpx` with timeout and raises nothing (returns availability false / graceful error string). No hardcoded keys.

`ai_engine.assessment`: `assess_writing(*, prompt, task_type, essay, provider) -> dict` with keys `criteria` (4 keys: task_achievement/coherence_cohesion/lexical_resource/grammatical_range_accuracy, each `{band_range:[lo,hi],rationale}`), `estimated_band_range`, `strengths`, `issues` (`{type,severity,original,suggestion,explanation_vi}`), `corrected_sentences` (`{original,corrected,reason_vi}`), `paragraph_analysis`, `exercise`, `disclaimer`, `provider`.
`assess_speaking(*, part, question, transcript, filler_counts, words_per_minute, provider) -> dict` with `criteria` (fluency_coherence, lexical_resource, grammatical_range_accuracy, pronunciation), `estimated_band_range`, `feedback`, `improved_answer`, `vocabulary_suggestions`, `grammar_corrections`, `note_on_pronunciation`, `disclaimer`, `provider`.
`analyze_error_patterns(mistakes: list[dict]) -> list[dict]`.

`ai_engine.adaptive`: `recommend_next(*, profile, attempts, mistakes, vocabulary, target_band=6.0) -> dict {skill,lesson_id,exercise_id,difficulty,reasons,vocabulary,grammar_revision,daily_targets}`; `classify_mistake(text, context="") -> str` in {grammar,vocabulary,comprehension,pronunciation,logical,task_misunderstanding,time_management}; `schedule_review(*, current_interval, repetitions, rating) -> {interval_days,repetitions,due_at}`.

`rag`: `chunk_document(content, chunk_size=800, overlap=100) -> list[{text,chunk_index}]`; `embed(text)->list[float]`; `cosine_similarity(a,b)->float`; `search_chunks(chunks,query,top_k=5,metadata_filter=None)->list[dict]` (each result includes `text`,`score`,`metadata`,`source`,`title`,`chunk_index`); `build_context(results)->str`; `format_sources(results)->list[str]`; `seed_documents()->list[{title,source,content,metadata}]` with original/paraphrased material only.

## Dataset JSON schemas

Directory `datasets/`; all files UTF-8 JSON arrays unless noted.

- `vocabulary/vocabulary.json`: `{id,word,ipa,part_of_speech,vietnamese_meaning,english_definition,example_sentence,collocations:[],synonyms:[],antonyms:[],common_mistakes:[],ielts_topic,difficulty_level}`. 12 topics: Education, Technology, Environment, Health, Society, Economy, Work, Transportation, Culture, Science, Government, Media. >=60 entries. ids `vocab_001`...
- `grammar/grammar.json`: `{id,title,topic,explanation_en,explanation_vi,examples:[],exercises:[{id,type,prompt,options?,answer,explanation_vi}],difficulty_level}`. 12 topics (tenses, subject_verb_agreement, articles, prepositions, relative_clauses, conditionals, passive_voice, modal_verbs, complex_sentences, linking_devices, comparatives, sentence_structures). ids `gram_001`...
- `reading/exercises.json`: `{id,title,format:"academic|general",level,passage,questions:[{id,type,prompt,options?,answer,evidence,explanation_vi,paraphrase}],vocabulary:[{term,meaning_vi,definition_en}],paraphrase_analysis:[{original,paraphrase,notes_vi}]}`. Must include question types T/F/NG, Yes/No/NG, Matching Headings, Matching Information, Matching Features, Sentence Completion, Summary Completion, Multiple Choice, Short Answer. ids `read_001`...
- `listening/exercises.json`: `{id,title,section:1..4,level,audio_status:"not_available",audio_url:null,transcript,questions:[{id,type,prompt,options?,answer,explanation_vi,keywords:[],distractors:[],spelling_notes:[]}]}`. Include 4 sections and the 8 required question types. `listening/ASSETS.md` documents how to supply licensed audio.
- `writing/prompts.json`: `{id,task_type:"task1_academic|task1_general|task2",format:"academic|general",title,prompt,data_description?,min_words,instructions_vi}`; cover all Task 1 chart types + formal/semi-formal/informal letters + all 5 Task 2 types. ids `write_001`...
- `speaking/questions.json`: `{id,part:1|2|3,topic,question,followups:[],vocabulary_hints:[]}` >=18 items.
- `speaking/cue_cards.json`: `{id,topic,prompt,bullet_points:[],preparation_seconds:60,speaking_seconds:120}` >=6.
- `diagnostic/questions.json`: `{id,skill,type,prompt,options?,answer?,audio_status?,note?}`; skills listening,reading,writing,speaking,grammar,vocabulary,fluency,pronunciation; listening items use transcript-in-prompt proxy and `audio_status:"text_proxy"` with explicit note. ids `diag_001`...
- `roadmap/roadmap.json`: `{stage,title,objectives:[],lessons:[{id,title,description,skills:[]}],exercises:[{id,title,type}],assessment_criteria:[],completion_requirements:[],estimated_hours}` 4 stages.
- `exams/exams.json`: `{id,title,format,duration_minutes,sections:[{name,question_ids:[],source_exercise_ids:[]}],notes_vi}` original material only.

## Frontend

Next.js App Router + TS + Tailwind. API base from `NEXT_PUBLIC_API_URL` default `http://localhost:8000/api/v1`; token in localStorage. Pages: `/`, `/login`, `/register`, `/dashboard`, `/diagnostic`, `/learning`, `/listening`, `/reading`, `/writing`, `/speaking`, `/vocabulary`, `/grammar`, `/exams`, `/mistakes`, `/progress`, `/knowledge`. Components: `AppShell` nav (responsive), `ThemeToggle`, `LanguageToggle`, `StatCard`, `ScoreBar`, `Sparkline`, `ExerciseCard`, `BilingualText`, `AudioNotice`, `ErrorBoundary`. `lib/i18n.ts` with vi primary and en secondary, `lib/api.ts` typed client, `lib/types.ts`. Must build with `npm run build` given installed deps. No fabricated scores/audio; show estimated-vs-verified labels and disclaimers.
