# Milestone 4 Modular Final Report (TypeScript → Official `.docx` + `.pdf`)

To avoid binary `.docx` merge conflicts across all 5 team members—and keep each member's report contributions clearly visible in GitHub commit history—the Milestone 4 Final Report is authored in **per-member TypeScript modules** and compiled directly into the official Milestone 4 template (`template.docx`).

## Who Edits What (Zero Merge Conflicts!)

| Member | Edit ONLY This File | Put Your Screenshots Here | Issue |
| :--- | :--- | :--- | :-: |
| **Gaffar Dulkadir** *(Leader)* | `docs/report_m4/members/gaffar.ts` | `docs/report_m4/assets/gaffar/` | #49 |
| **Ravan Seyfullayev** | `docs/report_m4/members/ravan.ts` | `docs/report_m4/assets/ravan/` | #50 |
| **Denils Mahmuti** | `docs/report_m4/members/denils.ts` | `docs/report_m4/assets/denils/` | #51 |
| **Abdullokhon Valikhonov** | `docs/report_m4/members/abdullokhon.ts` *(complete)* | `docs/report_m4/assets/abdullokhon/` | #52 |
| **Raimbek Erik** | `docs/report_m4/members/raimbek.ts` | `docs/report_m4/assets/raimbek/` | #53 |

*(Shared architecture, ER diagrams, DDL, routes table, and setup live in `docs/report_m4/sections/shared.ts`.)*

## How to Contribute (3 Steps)

1. Drop your PNG screenshots in `docs/report_m4/assets/<your_name>/`.
2. Open `docs/report_m4/members/<your_name>.ts` and replace every `{ kind: "todo", ... }` block with typed blocks (`paragraph`, `code`, `codeFile`, `image`, `subheading` — see `members/abdullokhon.ts` for a complete reference).
3. Validate & build locally (requires Node 22.6+ and `.venv` with `python-docx`; zero `npm install` needed):

```bash
# Check TODO progress & verify all image paths exist (no output files written)
node docs/report_m4/build.ts --check

# Compile official-template .docx
node docs/report_m4/build.ts

# Compile .docx AND export .pdf via LibreOffice
node docs/report_m4/build.ts --pdf
```

> **Tip for PRs:** On your PR, commit **only** your `members/<your_name>.ts` and `assets/<your_name>/*.png` files (do not commit regenerated `.docx`/`.pdf` binaries until the final compilation PR).

## Final Export Before Ninova Submission (`@gaffar-dulkadir`, Dec 22 before 23:59)

Once all 5 member PRs are merged into `main`:
1. Set `checklistTicked: true` in `docs/report_m4/sections/shared.ts`.
2. Run:
   ```bash
   node docs/report_m4/build.ts --pdf --final
   ```
   (`--final` fails automatically if any `todo` block or missing screenshot remains!)
3. Upload the generated `docs/BBF302E_Milestone4_Final_Report.docx` (or `.pdf` if Ninova accepts PDF) and `docs/BBF302E_Milestone4_Presentation.pptx` to Ninova before **December 22, 2026 at 23:59**.
