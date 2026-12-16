/**
 * Typed schema for Team Black Swan's modular Milestone 4 Final Report.
 *
 * Each team member edits ONLY their own file in `docs/report_m4/members/<name>.ts`
 * and commits screenshots to `docs/report_m4/assets/<name>/` to avoid binary .docx
 * merge conflicts. Run `node docs/report_m4/build.ts --pdf` to compile both the
 * official-template .docx and an exported .pdf.
 */

export type ContentBlock =
  | { kind: "subheading"; text: string }
  | { kind: "paragraph"; text: string; bold?: boolean }
  | { kind: "code"; text: string; fontSize?: number }
  | { kind: "codeFile"; path: string; fontSize?: number }
  | { kind: "image"; path: string; caption: string; widthInches?: number }
  | { kind: "todo"; owner: string; issue: number; text: string };

export interface NormalizationFdRow {
  relation: string;
  candidateKeys: string;
  functionalDependencies: string;
}

export interface NormalFormRow {
  relation: string;
  normalForm: string;
  justification: string;
}

export interface ChallengeRow {
  challenge: string;
  solution: string;
  result: string;
}

export interface DataPopulationRow {
  table: string;
  sourceMethod: string;
  actualRows: string;
  notes: string;
}

export interface ContributionRow {
  memberAndId: string;
  github: string;
  tablesAndFrs: string;
  implementedWork: string;
}

export interface MemberReportModule {
  id: "gaffar" | "ravan" | "denils" | "abdullokhon" | "raimbek";
  displayName: string;
  github: string;
  issueNumber: number;

  /** Section 2.1 Project Overview (owned by Team Leader Gaffar) */
  projectOverview?: ContentBlock[];

  /** Section 3.1 & 3.2 Normalization rows for this member's assigned tables */
  normalizationFds: NormalizationFdRow[];
  normalForms: NormalFormRow[];

  /** Section 4.2 CRUD Implementation & Evidence blocks for this member's tables */
  crudEvidence: ContentBlock[];

  /** Section 4.4 Complex Query Implementation & Evidence blocks for this member's CQ */
  complexQueryEvidence: ContentBlock[];

  /** Section 5.5 Authentication & Authorization (owned by Ravan) */
  authAndRbac?: ContentBlock[];

  /** Section 6.2 Final Data Population intro/output + table rows (owned by Gaffar) */
  dataPopulationIntro?: ContentBlock[];
  dataPopulationRows?: DataPopulationRow[];

  /** Section 6.3 Technical Challenges & Solutions contributed by this member */
  challenges: ChallengeRow[];

  /** Section 7 Individual Contribution row */
  contribution: ContributionRow;
}

export interface SharedReportData {
  headerTeamName: string;
  subtitle: string;
  submissionLine: string;
  teamInfoRows: [string, string][];
  chenDiagram: {
    intro: string;
    imagePath: string;
    widthInches: number;
    caption: string;
  };
  crowsFootDiagram: {
    intro: string;
    imagePath: string;
    widthInches: number;
    caption: string;
  };
  erMappingIntro: string;
  erMappingRows: [string, string, string][];
  schemaEvidenceBlocks: ContentBlock[];
  changesIntro: string;
  changesRows: [string, string, string, string][];
  normalizationFdIntro: string;
  normalFormIntro: string;
  normalizationProcessBlocks: ContentBlock[];
  crudTableIntro: string;
  crudTableRows: [string, string, string, string, string][];
  crudEvidenceIntro: string;
  complexQueriesIntro: string;
  complexQueriesRows: [string, string, string, string][];
  stackAndStructureBlocks: ContentBlock[];
  dbConnectivityBlocks: ContentBlock[];
  routesIntro: string;
  routesRows: [string, string, string, string][];
  webUiFlowBlocks: ContentBlock[];
  setupBlocks: ContentBlock[];
  challengesIntro: string;
  contributionsIntro: string;
  /** Set to true by Team Leader Gaffar only after all TODOs are cleared before Ninova upload */
  checklistTicked: boolean;
}
