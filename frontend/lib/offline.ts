"use client";

/**
 * Static-site practice fallback for GitHub Pages.
 * Uses only the original JSON bundled in public/data. It never invents AI bands,
 * never claims a saved attempt, and clearly labels every result as offline practice.
 */

export const OFFLINE_MODE = process.env.NEXT_PUBLIC_OFFLINE_MODE === "true";
const DATA_BASE = `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/data`;
const cache = new Map<string, Promise<unknown>>();

const NOTE_VI =
  "Chế độ tĩnh/offline: bài được chấm trong trình duyệt từ dữ liệu có sẵn, không lưu vào máy chủ và không phải điểm IELTS chính thức.";

type AnyRecord = Record<string, any>;

function load<T>(name: string): Promise<T> {
  if (!cache.has(name)) {
    cache.set(
      name,
      fetch(`${DATA_BASE}/${name}`, { cache: "force-cache" }).then((response) => {
        if (!response.ok) throw new Error(`Không tải được dữ liệu: ${name}`);
        return response.json();
      }),
    );
  }
  return cache.get(name) as Promise<T>;
}

function norm(value: unknown): string {
  return String(value ?? "").trim().replace(/\s+/g, " ").toLowerCase();
}

function answerOf(value: unknown, options: unknown[]): string {
  if (typeof value === "number" && value >= 0 && value < options.length) return norm(options[value]);
  if (Array.isArray(value)) return value.map(norm).sort().join("|");
  const text = norm(value);
  if (/^[a-z]$/.test(text)) {
    const index = text.charCodeAt(0) - 97;
    if (index >= 0 && index < options.length) return norm(options[index]);
  }
  return text;
}

function typeKey(value: unknown): string {
  return String(value ?? "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

function findStrategy(strategies: AnyRecord[], skill: string, type: unknown): AnyRecord | undefined {
  const key = typeKey(type);
  const matches = (item: AnyRecord) => [item.type, ...(item.aliases ?? [])].some((candidate) => typeKey(candidate) === key);
  return strategies.find((item) => item.skill === skill && matches(item)) ?? strategies.find(matches);
}

function publicStrategy(strategy: AnyRecord | undefined): AnyRecord | null {
  if (!strategy) return null;
  return {
    id: strategy.id,
    name_vi: strategy.name_vi,
    rule_vi: strategy.rule_vi,
    steps_vi: strategy.steps_vi ?? [],
    traps_vi: strategy.traps_vi ?? [],
    variants: strategy.variants ?? [],
  };
}

function locateOffline(container: AnyRecord | undefined, question: AnyRecord, skill: string): AnyRecord | null {
  const source = skill === "reading" ? container?.passage : container?.transcript;
  if (!source || typeof source !== "string") return null;
  const needle = norm(question.evidence ?? (skill === "listening" ? (question.keywords ?? []).join(" ") : ""));
  if (skill === "reading") {
    const paragraphs = source.split(/\n\s*\n/).map((part) => part.trim()).filter(Boolean);
    for (let p = 0; p < paragraphs.length; p += 1) {
      const sentences = paragraphs[p].split(/(?<=[.!?])\s+/).map((part) => part.trim()).filter(Boolean);
      for (let s = 0; s < sentences.length; s += 1) {
        if (needle && norm(sentences[s]).includes(needle)) {
          return {
            paragraph: p + 1,
            sentence: s + 1,
            text: sentences[s].slice(0, 300),
            label_vi: `Đoạn ${p + 1}, câu ${s + 1}`,
          };
        }
      }
    }
    return null;
  }
  const keywords: string[] = ((question.keywords ?? []) as unknown[]).map((word) => norm(word)).filter(Boolean);
  const lines = source.split("\n").map((line) => line.trim()).filter(Boolean);
  for (let i = 0; i < lines.length; i += 1) {
    const lower = norm(lines[i]);
    if ((needle && lower.includes(needle)) || keywords.some((word) => lower.includes(word))) {
      return { line: i + 1, text: lines[i].slice(0, 300), label_vi: `Dòng ${i + 1} trong transcript` };
    }
  }
  return null;
}

function grade(questions: AnyRecord[], answers: AnyRecord, strategies: AnyRecord[], skill: string, container?: AnyRecord) {
  let score = 0;
  const details: AnyRecord[] = [];
  const mistakes: AnyRecord[] = [];
  for (const question of questions ?? []) {
    const given = answers[question.id];
    const location = locateOffline(container, question, skill);
    const correct = given !== undefined && given !== null && norm(question.answer) === answerOf(given, question.options ?? []);
    if (correct) score += 1;
    else {
      mistakes.push({
        question_id: question.id,
        prompt: question.prompt,
        given,
        answer: question.answer,
        explanation: question.explanation_vi ?? question.evidence ?? "",
      });
    }
    details.push({
      id: question.id,
      type: question.type,
      correct,
      given,
      answer: question.answer,
      evidence: question.evidence ?? null,
      explanation: question.explanation_vi ?? question.paraphrase ?? "",
      keywords: question.keywords ?? [],
      distractors: question.distractors ?? [],
      spelling_notes: question.spelling_notes ?? [],
      strategy: publicStrategy(findStrategy(strategies, skill, question.type)),
      location,
    });
  }
  return { score, correct: score, total: questions?.length ?? 0, details, mistakes };
}

function exerciseView(exercise: AnyRecord, skill: string, detail: boolean, strategies: AnyRecord[]): AnyRecord {
  const view: AnyRecord = {
    id: exercise.id,
    title: exercise.title,
    format: exercise.format,
    level: exercise.level,
    section: exercise.section,
    audio_status: "not_available",
    transcript_available: Boolean(exercise.transcript),
    questions: (exercise.questions ?? []).map((question: AnyRecord) => ({
      id: question.id,
      type: question.type,
      prompt: question.prompt,
      options: question.options ?? [],
      strategy: publicStrategy(findStrategy(strategies, skill, question.type)),
      location: locateOffline(exercise, question, skill),
    })),
  };
  if (detail) {
    if (exercise.passage) view.passage = exercise.passage;
    if (exercise.transcript) view.transcript = exercise.transcript;
    if (exercise.vocabulary) view.vocabulary = exercise.vocabulary;
    if (exercise.paraphrase_analysis) view.paraphrase_analysis = exercise.paraphrase_analysis;
  }
  return view;
}

export async function offlineRequest<T>(path: string, method: string, body: any): Promise<T> {
  const clean = path.split("?")[0];
  const strategies = await load<AnyRecord[]>("strategies/question_types.json");

  if (method === "GET") {
    if (clean === "/auth/me") {
      return {
        id: "offline_learner",
        email: "offline@demo.local",
        full_name: "Offline learner",
        native_language: "vi",
      } as T;
    }
    if (clean === "/reading/exercises" || clean.startsWith("/reading/exercises/")) {
      const all = await load<AnyRecord[]>("reading/exercises.json");
      const id = clean.split("/")[3];
      const chosen = id ? all.filter((item) => item.id === id) : all;
      if (id && chosen.length === 0) throw new Error("Bài đọc không tồn tại");
      return (id ? exerciseView(chosen[0], "reading", true, strategies) : chosen.map((item) => exerciseView(item, "reading", false, strategies))) as T;
    }
    if (clean === "/listening/exercises" || clean.startsWith("/listening/exercises/")) {
      const all = await load<AnyRecord[]>("listening/exercises.json");
      const id = clean.split("/")[3];
      const chosen = id ? all.filter((item) => item.id === id) : all;
      if (id && chosen.length === 0) throw new Error("Bài nghe không tồn tại");
      return (id ? exerciseView(chosen[0], "listening", true, strategies) : chosen.map((item) => exerciseView(item, "listening", false, strategies))) as T;
    }
    if (clean === "/vocabulary" || clean.startsWith("/vocabulary/")) {
      const all = await load<AnyRecord[]>("vocabulary/vocabulary.json");
      if (clean === "/vocabulary/topics") return [...new Set(all.map((item) => item.ielts_topic))].sort() as T;
      if (clean === "/vocabulary") return all as T;
      const id = clean.split("/")[2];
      return all.find((item) => item.id === id) as T;
    }
    if (clean === "/grammar/topics" || clean.startsWith("/grammar/topics/")) {
      const all = await load<AnyRecord[]>("grammar/grammar.json");
      const strip = (item: AnyRecord) => ({
        ...item,
        exercises: (item.exercises ?? []).map(({ answer, ...rest }: AnyRecord) => rest),
      });
      const id = clean.split("/")[3];
      return (id ? strip(all.find((item) => item.id === id) ?? {}) : all.map(strip)) as T;
    }
    if (clean === "/writing/prompts") return (await load<AnyRecord[]>("writing/prompts.json")) as T;
    if (clean === "/speaking/questions") return (await load<AnyRecord[]>("speaking/questions.json")) as T;
    if (clean === "/speaking/cue-cards") return (await load<AnyRecord[]>("speaking/cue_cards.json")) as T;
    if (clean === "/knowledge/strategies") {
      return strategies.map((item) => ({ ...item, disclaimer_vi: "Đây là hướng dẫn luyện tập tự biên soạn, không phải quy định chính thức của IELTS." })) as T;
    }
    if (clean === "/knowledge/master-methods") {
      const methods = await load<AnyRecord[]>("strategies/master_methods.json");
      return methods.map((item) => ({ ...item, disclaimer_vi: "Đây là hướng dẫn luyện tập tự biên soạn, không phải quy định chính thức của IELTS." })) as T;
    }
    if (clean === "/diagnostic/questions") {
      const questions = await load<AnyRecord[]>("diagnostic/questions.json");
      const order = ["listening", "reading", "writing", "speaking", "grammar", "vocabulary", "fluency", "pronunciation"];
      const sections = order
        .map((skill) => {
          const items = questions.filter((item) => item.skill === skill);
          if (items.length === 0) return null;
          return {
            key: skill,
            title: skill,
            description: items[0].note ?? "Answer all items you can; leave unknowns blank.",
            items: items.map(({ id, skill: itemSkill, type, prompt, options, audio_status, note }) => ({
              id,
              skill: itemSkill,
              type,
              prompt,
              options,
              audio_status,
              note,
            })),
          };
        })
        .filter(Boolean);
      return { disclaimer: "AI estimate only; not an official IELTS score.", sections } as T;
    }
    if (clean === "/learning/roadmap") return (await load<AnyRecord[]>("roadmap/roadmap.json")) as T;
    if (clean === "/exams") return (await load<AnyRecord[]>("exams/exams.json")) as T;
    throw new Error("Tính năng này cần máy chủ API. Bản tĩnh chỉ hỗ trợ luyện tập offline.");
  }

  const answers = (body?.answers ?? {}) as AnyRecord;
  const match = clean.match(/^\/(reading|listening|grammar)\/(?:exercises|topics)\/([^/]+)\/submit$/);
  if (match) {
    const [, skill, id] = match;
    if (skill === "reading" || skill === "listening") {
      const all = await load<AnyRecord[]>(skill === "reading" ? "reading/exercises.json" : "listening/exercises.json");
      const exercise = all.find((item) => item.id === id);
      if (!exercise) throw new Error("Bài tập không tồn tại");
      const result = grade(exercise.questions ?? [], answers, strategies, skill, exercise);
      return {
        ...result,
        per_question: result.details,
        mistakes: result.mistakes,
        vocabulary: exercise.vocabulary ?? [],
        paraphrase_analysis: exercise.paraphrase_analysis ?? [],
        transcript: skill === "listening" ? exercise.transcript ?? "" : undefined,
        audio_status: "not_available",
        note_vi: NOTE_VI,
      } as T;
    }
    const all = await load<AnyRecord[]>("grammar/grammar.json");
    const topic = all.find((item) => item.id === id);
    if (!topic) throw new Error("Chủ đề ngữ pháp không tồn tại");
    const result = grade(topic.exercises ?? [], answers, strategies, "writing");
    return { ...result, per_question: result.details, note_vi: NOTE_VI } as T;
  }
  if (clean === "/auth/login" || clean === "/auth/register") {
    // Demo session only: no account is created and nothing is stored on a server.
    return {
      access_token: "offline-demo",
      token_type: "bearer",
      user: {
        id: "offline_learner",
        email: String(body?.email ?? "offline@demo.local"),
        full_name: String(body?.full_name ?? "Offline learner"),
        native_language: String(body?.native_language ?? "vi"),
      },
      note_vi: "Chế độ tĩnh: đây là phiên demo, không tạo tài khoản thật và không lưu dữ liệu máy chủ.",
    } as T;
  }
  if (clean === "/diagnostic/submit") {
    return {
      profile_id: null,
      estimates: {},
      overall_estimated_range: null,
      estimated_level: "unknown",
      confidence: "low",
      strengths: [],
      weaknesses: [],
      priorities: [],
      schedule: [],
      disclaimer: "Offline practice only; this is not an official IELTS score or an AI estimate.",
      note_vi: "Bản tĩnh không tính ước tính năng lực; hãy chạy backend để dùng tính năng chẩn đoán.",
    } as T;
  }
  if (clean === "/writing/submissions" || clean.startsWith("/speaking/sessions")) {
    return {
      provider: "offline-unavailable",
      disclaimer: "No AI feedback is generated in the static build; this is not an official IELTS score.",
      estimated_band_range: null,
      criteria: {},
      issues: [],
      corrected_sentences: [],
      note_vi: "Cần máy chủ API để phân tích bài viết/nói. Bản tĩnh chỉ lưu câu trả lời trong phiên hiện tại.",
    } as T;
  }
  throw new Error("Tính năng này cần máy chủ API. Bản tĩnh chỉ hỗ trợ luyện tập offline.");
}
