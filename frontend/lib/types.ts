export type AnyRecord = Record<string, unknown>;

export type Skill =
  | "listening"
  | "reading"
  | "writing"
  | "speaking"
  | "grammar"
  | "vocabulary"
  | "fluency"
  | "pronunciation";

export interface User {
  id: string | number;
  email: string;
  full_name?: string | null;
  native_language?: string | null;
  created_at?: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type?: string;
  user: User;
  [key: string]: unknown;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name?: string;
  native_language?: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface BandEstimate {
  estimated_range?: number[] | [number, number];
  confidence?: string;
  band_range?: number[];
  rationale?: string;
  [key: string]: unknown;
}

export interface DashboardData {
  user?: User | null;
  target_band?: number | null;
  estimated_band?: number | null;
  verified_band?: number | null;
  streak_days?: number | null;
  hours_learned?: number | null;
  vocabulary_count?: number | null;
  grammar_mastered?: number | null;
  mistakes_open?: number | null;
  target_progress?: number | null;
  [key: string]: unknown;
}

export interface WeeklyData {
  days?: unknown[];
  history?: unknown[];
  data?: unknown[];
  series?: unknown[];
  learning_hours?: number | null;
  total_hours?: number | null;
  [key: string]: unknown;
}

export interface DiagnosticItem {
  id: string;
  skill?: string;
  type?: string;
  prompt?: string;
  options?: unknown;
  audio_status?: string | null;
  note?: string;
  [key: string]: unknown;
}

export interface DiagnosticSection {
  key?: string;
  title?: string;
  description?: string;
  items: DiagnosticItem[];
  [key: string]: unknown;
}

export interface DiagnosticQuestions {
  disclaimer?: string;
  sections: DiagnosticSection[];
  [key: string]: unknown;
}

export interface DiagnosticProfile {
  profile_id?: string | number;
  estimates?: Record<string, BandEstimate>;
  strengths?: unknown[];
  weaknesses?: unknown[];
  error_patterns?: unknown[];
  priorities?: unknown[];
  schedule?: unknown;
  disclaimer?: string;
  [key: string]: unknown;
}

export interface RoadmapLesson {
  id: string;
  title?: string;
  description?: string;
  skills?: string[];
  [key: string]: unknown;
}

export interface RoadmapExercise {
  id: string;
  title?: string;
  type?: string;
  [key: string]: unknown;
}

export interface RoadmapStage {
  stage?: number | string;
  title?: string;
  objectives?: string[];
  lessons?: RoadmapLesson[];
  exercises?: RoadmapExercise[];
  assessment_criteria?: string[];
  completion_requirements?: string[];
  estimated_hours?: number;
  [key: string]: unknown;
}

export interface Recommendation {
  skill?: string;
  lesson_id?: string;
  exercise_id?: string;
  difficulty?: string;
  reasons?: unknown[];
  vocabulary?: unknown[];
  grammar_revision?: unknown[];
  daily_targets?: unknown;
  [key: string]: unknown;
}

export interface ExerciseSummary {
  id: string;
  title?: string;
  section?: number | string;
  question_type?: string;
  format?: string;
  level?: string;
  audio_status?: string | null;
  audio_url?: string | null;
  transcript_available?: boolean;
  [key: string]: unknown;
}

export interface Question {
  id: string;
  type?: string;
  prompt?: string;
  question?: string;
  options?: unknown;
  answer?: unknown;
  explanation_vi?: string;
  explanation?: string;
  evidence?: string;
  paraphrase?: string;
  keywords?: string[];
  distractors?: string[];
  spelling_notes?: string[];
  [key: string]: unknown;
}

export interface ExerciseDetail extends ExerciseSummary {
  passage?: string;
  transcript?: string;
  instructions_vi?: string;
  questions: Question[];
  vocabulary?: Array<{ term?: string; meaning_vi?: string; definition_en?: string; [key: string]: unknown }>;
  paraphrase_analysis?: Array<{ original?: string; paraphrase?: string; notes_vi?: string; [key: string]: unknown }>;
  [key: string]: unknown;
}

export interface EvidenceLocation {
  paragraph?: number;
  sentence?: number;
  line?: number;
  text?: string;
  label_vi?: string;
  label_en?: string;
}

export interface PerQuestionResult {
  item_id?: string;
  question_id?: string;
  id?: string;
  correct?: boolean;
  given?: unknown;
  answer?: unknown;
  explanation_vi?: string;
  explanation?: string;
  keywords?: string[];
  distractors?: string[];
  spelling_notes?: string[];
  location?: EvidenceLocation;
  [key: string]: unknown;
}

export interface ExerciseResult {
  score?: number;
  total?: number;
  correct?: number;
  per_question?: PerQuestionResult[];
  mistakes?: unknown[];
  evidence?: unknown[];
  vocabulary?: unknown[];
  paraphrase_analysis?: unknown[];
  audio_status?: string | null;
  [key: string]: unknown;
}

export interface WritingPrompt {
  id: string;
  task_type?: string;
  format?: string;
  title?: string;
  prompt?: string;
  data_description?: string;
  min_words?: number;
  instructions_vi?: string;
  [key: string]: unknown;
}

export interface WritingResult {
  submission_id?: string | number;
  criteria?: Record<string, BandEstimate>;
  estimated_band_range?: number[];
  strengths?: unknown[];
  issues?: Array<{ type?: string; severity?: string; original?: string; suggestion?: string; explanation_vi?: string; [key: string]: unknown }>;
  corrected_sentences?: Array<{ original?: string; corrected?: string; reason_vi?: string; [key: string]: unknown }>;
  paragraph_analysis?: unknown;
  exercise?: unknown;
  disclaimer?: string;
  provider?: string;
  [key: string]: unknown;
}

export interface SpeakingQuestion {
  id: string;
  part?: number;
  topic?: string;
  question?: string;
  followups?: string[];
  vocabulary_hints?: string[];
  [key: string]: unknown;
}

export interface CueCard {
  id: string;
  topic?: string;
  prompt?: string;
  bullet_points?: string[];
  preparation_seconds?: number;
  speaking_seconds?: number;
  [key: string]: unknown;
}

export interface SpeakingResult {
  session_id?: string | number;
  transcript?: string;
  stt_status?: string;
  metrics?: Record<string, unknown> | unknown[];
  bands?: Record<string, BandEstimate>;
  feedback?: unknown;
  improved_answer?: string;
  vocabulary_suggestions?: unknown[];
  grammar_corrections?: unknown[];
  note_on_pronunciation?: string;
  disclaimer?: string;
  provider?: string;
  [key: string]: unknown;
}

export interface VocabularyItem {
  id: string;
  word?: string;
  ipa?: string;
  part_of_speech?: string;
  vietnamese_meaning?: string;
  english_definition?: string;
  example_sentence?: string;
  collocations?: string[];
  synonyms?: string[];
  antonyms?: string[];
  common_mistakes?: string[];
  ielts_topic?: string;
  difficulty_level?: string;
  [key: string]: unknown;
}

export interface ReviewResult {
  interval_days?: number;
  repetitions?: number;
  due_at?: string;
  [key: string]: unknown;
}

export interface GrammarExercise {
  id: string;
  type?: string;
  prompt?: string;
  options?: unknown;
  answer?: unknown;
  explanation_vi?: string;
  [key: string]: unknown;
}

export interface GrammarTopic {
  id: string;
  title?: string;
  topic?: string;
  explanation_en?: string;
  explanation_vi?: string;
  examples?: string[];
  exercises?: GrammarExercise[];
  difficulty_level?: string;
  [key: string]: unknown;
}

export interface GrammarResult {
  score?: number;
  total?: number;
  explanations?: unknown[];
  [key: string]: unknown;
}

export interface Mistake {
  id: string;
  category?: string;
  resolved?: boolean;
  skill?: string;
  prompt?: string;
  given_answer?: string;
  correct_answer?: string;
  explanation?: string;
  created_at?: string;
  [key: string]: unknown;
}

export interface ExamSectionInfo {
  name?: string;
  question_ids?: string[];
  source_exercise_ids?: string[];
  [key: string]: unknown;
}

export interface Exam {
  id: string;
  title?: string;
  format?: string;
  duration_minutes?: number;
  sections?: ExamSectionInfo[];
  notes_vi?: string;
  [key: string]: unknown;
}

export interface ExamSession {
  id?: string | number;
  exam_id?: string;
  ends_at?: string;
  started_at?: string;
  answers?: Record<string, unknown>;
  questions?: Question[];
  status?: string;
  [key: string]: unknown;
}

export interface ExamAnalysis {
  score?: number;
  total?: number;
  band?: number;
  analysis?: unknown;
  [key: string]: unknown;
}

export interface KnowledgeDocument {
  id: string | number;
  title?: string;
  source?: string;
  content?: string;
  metadata?: unknown;
  created_at?: string;
  [key: string]: unknown;
}

export interface KnowledgeSearchResult {
  text?: string;
  score?: number;
  metadata?: unknown;
  source?: string;
  title?: string;
  chunk_index?: number;
  document_id?: string | number;
  [key: string]: unknown;
}
