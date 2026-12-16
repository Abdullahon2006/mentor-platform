#!/usr/bin/env node
/**
 * Modular Milestone 4 Report Compiler (Team Black Swan — BBF 302E)
 *
 * Runs natively on Node 22.6+ (no npm install / no node_modules required):
 *   node docs/report_m4/build.ts             # Validate TS modules + build .docx
 *   node docs/report_m4/build.ts --pdf       # Build .docx AND export .pdf via LibreOffice
 *   node docs/report_m4/build.ts --check     # Validate & show per-member TODO status only
 *   node docs/report_m4/build.ts --pdf --final  # Fail if any TODO remains or checklist is unticked
 */

import { existsSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import type { ContentBlock, MemberReportModule } from "./types.ts";
import { sharedReport } from "./sections/shared.ts";
import { gaffar } from "./members/gaffar.ts";
import { ravan } from "./members/ravan.ts";
import { denils } from "./members/denils.ts";
import { abdullokhon } from "./members/abdullokhon.ts";
import { raimbek } from "./members/raimbek.ts";

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, "..", "..");
const DOCS_DIR = resolve(REPO_ROOT, "docs");
const TEMPLATE_PATH = resolve(__dirname, "template.docx");
const OUT_DOCX = resolve(DOCS_DIR, "BBF302E_Milestone4_Final_Report.docx");
const OUT_PDF = resolve(DOCS_DIR, "BBF302E_Milestone4_Final_Report.pdf");

const args = new Set(process.argv.slice(2));
const wantPdf = args.has("--pdf");
const checkOnly = args.has("--check");
const strictFinal = args.has("--final");

// Canonical ordering for normalization, CRUD, complex queries, challenges, and contributions
const membersInOrder: MemberReportModule[] = [
  gaffar,
  denils,
  ravan,
  abdullokhon,
  raimbek,
];

const membersForCrudOrder: MemberReportModule[] = [
  abdullokhon,
  ravan,
  denils,
  gaffar,
  raimbek,
];

const membersForNormOrder: MemberReportModule[] = [
  ravan,       // users, notifications
  denils,      // skills, user_skills
  abdullokhon, // mentorship_goals, mentorship_applications
  gaffar,      // mentorship_relations, mentor_availability
  raimbek,     // meetings, meeting_notes, reviews_and_ratings
];

const missingFiles: string[] = [];
const todoCounts = new Map<string, number>();

function resolveBlocks(blocks: ContentBlock[], sourceLabel: string): ContentBlock[] {
  return blocks.map((b) => {
    if (b.kind === "todo") {
      todoCounts.set(b.owner, (todoCounts.get(b.owner) ?? 0) + 1);
      return b;
    }
    if (b.kind === "image") {
      const abs = resolve(REPO_ROOT, b.path);
      if (!existsSync(abs)) {
        missingFiles.push(`${sourceLabel}: missing image '${b.path}'`);
      }
      return { ...b, path: abs };
    }
    if (b.kind === "codeFile") {
      const abs = resolve(REPO_ROOT, b.path);
      if (!existsSync(abs)) {
        missingFiles.push(`${sourceLabel}: missing codeFile '${b.path}'`);
        return { kind: "code", text: `[MISSING FILE: ${b.path}]`, fontSize: b.fontSize };
      }
      return {
        kind: "code",
        text: readFileSync(abs, "utf-8"),
        fontSize: b.fontSize,
      };
    }
    return b;
  });
}

function checkImagePath(relPath: string, label: string): string {
  const abs = resolve(REPO_ROOT, relPath);
  if (!existsSync(abs)) {
    missingFiles.push(`${label}: missing image '${relPath}'`);
  }
  return abs;
}

function findPython(): string {
  const candidates = [
    resolve(REPO_ROOT, ".venv", "bin", "python"),
    resolve(REPO_ROOT, ".venv", "Scripts", "python.exe"),
    resolve(REPO_ROOT, "venv", "bin", "python"),
    resolve(REPO_ROOT, "venv", "Scripts", "python.exe"),
    "python3",
    "python",
  ];
  for (const cmd of candidates) {
    if (cmd.includes("/") || cmd.includes("\\")) {
      if (existsSync(cmd)) return cmd;
    } else {
      const probe = spawnSync(cmd, ["-c", "import docx"], { stdio: "ignore" });
      if (probe.status === 0) return cmd;
    }
  }
  throw new Error(
    "Could not find a Python interpreter with python-docx installed. Activate .venv or run: pip install python-docx"
  );
}

// Assemble full validated bundle
const bundle = {
  templatePath: TEMPLATE_PATH,
  outputPath: OUT_DOCX,
  headerTeamName: sharedReport.headerTeamName,
  subtitle: sharedReport.subtitle,
  submissionLine: sharedReport.submissionLine,
  teamInfoRows: sharedReport.teamInfoRows,

  projectOverview: resolveBlocks(gaffar.projectOverview ?? [], "gaffar.projectOverview"),

  chenDiagram: {
    ...sharedReport.chenDiagram,
    imagePath: checkImagePath(sharedReport.chenDiagram.imagePath, "shared.chenDiagram"),
  },
  crowsFootDiagram: {
    ...sharedReport.crowsFootDiagram,
    imagePath: checkImagePath(sharedReport.crowsFootDiagram.imagePath, "shared.crowsFootDiagram"),
  },

  erMappingIntro: sharedReport.erMappingIntro,
  erMappingRows: sharedReport.erMappingRows,
  schemaEvidenceBlocks: resolveBlocks(sharedReport.schemaEvidenceBlocks, "shared.schemaEvidenceBlocks"),

  changesIntro: sharedReport.changesIntro,
  changesRows: sharedReport.changesRows,

  normalizationFdIntro: sharedReport.normalizationFdIntro,
  normalizationFdRows: membersForNormOrder.flatMap((m) =>
    m.normalizationFds.map((r) => [r.relation, r.candidateKeys, r.functionalDependencies])
  ),
  normalFormIntro: sharedReport.normalFormIntro,
  normalFormRows: membersForNormOrder.flatMap((m) =>
    m.normalForms.map((r) => [r.relation, r.normalForm, r.justification])
  ),
  normalizationProcessBlocks: resolveBlocks(sharedReport.normalizationProcessBlocks, "shared.normalizationProcess"),

  crudTableIntro: sharedReport.crudTableIntro,
  crudTableRows: sharedReport.crudTableRows,
  crudEvidenceIntro: sharedReport.crudEvidenceIntro,
  crudEvidenceBlocks: membersForCrudOrder.flatMap((m) =>
    resolveBlocks(m.crudEvidence, `${m.id}.crudEvidence`)
  ),

  complexQueriesIntro: sharedReport.complexQueriesIntro,
  complexQueriesRows: sharedReport.complexQueriesRows,
  complexQueryEvidenceBlocks: membersForCrudOrder.flatMap((m) =>
    resolveBlocks(m.complexQueryEvidence, `${m.id}.complexQueryEvidence`)
  ),

  stackAndStructureBlocks: resolveBlocks(sharedReport.stackAndStructureBlocks, "shared.stackAndStructure"),
  dbConnectivityBlocks: resolveBlocks(sharedReport.dbConnectivityBlocks, "shared.dbConnectivity"),
  routesIntro: sharedReport.routesIntro,
  routesRows: sharedReport.routesRows,
  webUiFlowBlocks: resolveBlocks(sharedReport.webUiFlowBlocks, "shared.webUiFlow"),
  authAndRbacBlocks: resolveBlocks(ravan.authAndRbac ?? [], "ravan.authAndRbac"),

  setupBlocks: resolveBlocks(sharedReport.setupBlocks, "shared.setupBlocks"),
  dataPopulationIntroBlocks: resolveBlocks(gaffar.dataPopulationIntro ?? [], "gaffar.dataPopulationIntro"),
  dataPopulationRows: (gaffar.dataPopulationRows ?? []).map((r) => [
    r.table,
    r.sourceMethod,
    r.actualRows,
    r.notes,
  ]),

  challengesIntro: sharedReport.challengesIntro,
  challengesRows: [abdullokhon, raimbek, gaffar, denils, ravan].flatMap((m) =>
    m.challenges.map((c) => [c.challenge, c.solution, c.result])
  ),

  contributionsIntro: sharedReport.contributionsIntro,
  contributionsRows: membersInOrder.map((m) => [
    m.contribution.memberAndId,
    m.contribution.github,
    m.contribution.tablesAndFrs,
    m.contribution.implementedWork,
  ]),

  checklistTicked: sharedReport.checklistTicked,
};

// Print per-member completeness summary
console.log("=== Milestone 4 Modular Report Status ===");
for (const m of membersInOrder) {
  const tag = `@${m.github}`;
  const remaining = todoCounts.get(tag) ?? 0;
  const status = remaining === 0 ? "COMPLETE" : `${remaining} TODO block(s) remaining (#${m.issueNumber})`;
  console.log(`  - ${m.displayName.padEnd(23)} (${tag.padEnd(16)}): ${status}`);
}
const totalTodos = [...todoCounts.values()].reduce((a, b) => a + b, 0);
console.log(`  Total TODO blocks: ${totalTodos} | Checklist ticked: ${sharedReport.checklistTicked}`);

if (missingFiles.length > 0) {
  console.error("\nERROR: Missing referenced files:");
  for (const msg of missingFiles) console.error(`  - ${msg}`);
  process.exit(1);
}

if (strictFinal && (totalTodos > 0 || !sharedReport.checklistTicked)) {
  console.error(
    "\nERROR (--final): Cannot produce final submission while TODO blocks remain or checklistTicked is false."
  );
  process.exit(1);
}

if (checkOnly) {
  console.log("\nCheck passed (no files written because --check was passed).");
  process.exit(0);
}

// Render official-template .docx via render_docx.py
const python = findPython();
const renderScript = resolve(__dirname, "render_docx.py");
const pyRes = spawnSync(python, [renderScript], {
  input: JSON.stringify(bundle),
  encoding: "utf-8",
  maxBuffer: 50 * 1024 * 1024,
});
if (pyRes.stdout) process.stdout.write(pyRes.stdout);
if (pyRes.stderr) process.stderr.write(pyRes.stderr);
if (pyRes.status !== 0) {
  process.exit(pyRes.status ?? 1);
}

// Optional PDF export via LibreOffice
if (wantPdf) {
  const loRes = spawnSync(
    "soffice",
    ["--headless", "--convert-to", "pdf", "--outdir", DOCS_DIR, OUT_DOCX],
    { encoding: "utf-8" }
  );
  if (loRes.stdout) process.stdout.write(loRes.stdout);
  if (loRes.stderr) process.stderr.write(loRes.stderr);
  if (loRes.status !== 0) {
    console.error("ERROR: LibreOffice PDF export failed. Ensure `soffice` is installed.");
    process.exit(loRes.status ?? 1);
  }
  console.log(`EXPORTED PDF: ${OUT_PDF}`);
}
