// Copy the bundled original content into public/data so the static GitHub Pages
// build can run practice exercises without a backend. Never copies secrets or DBs.
import { copyFileSync, mkdirSync, readdirSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const source = resolve(root, "..", "datasets");
const target = join(root, "public", "data");
const files = [
  "reading/exercises.json",
  "listening/exercises.json",
  "writing/prompts.json",
  "speaking/questions.json",
  "speaking/cue_cards.json",
  "vocabulary/vocabulary.json",
  "grammar/grammar.json",
  "diagnostic/questions.json",
  "roadmap/roadmap.json",
  "exams/exams.json",
  "strategies/question_types.json",
  "strategies/master_methods.json",
];

for (const relative of files) {
  const from = join(source, relative);
  if (!statSync(from).isFile()) throw new Error(`Missing dataset: ${from}`);
  const to = join(target, relative);
  mkdirSync(dirname(to), { recursive: true });
  copyFileSync(from, to);
}
console.log(`Copied ${files.length} dataset files to ${target}`);
