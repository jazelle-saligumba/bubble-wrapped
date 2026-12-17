// Runs automatically before `npm run dev` and `npm run build`.
// Copies ../sample/stats.sample.json into src/generated/ as a typed file, so
// TypeScript checks the sample against the contract. Only that one file is read,
// which keeps the website's bundler away from the rest of the repo.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const source = new URL("../../sample/stats.sample.json", import.meta.url);
const target = new URL("../src/generated/sampleStats.ts", import.meta.url);
const stats = JSON.parse(readFileSync(source, "utf8"));

mkdirSync(new URL(".", target), { recursive: true });
writeFileSync(
  target,
  `// Generated from sample/stats.sample.json. Do not edit.
import type { Stats } from "@/lib/stats";

export const sampleStats: Stats = ${JSON.stringify(stats, null, 2)};
`,
);
