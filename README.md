# Brand Kit Template
Starting template for our client brand kits. Markdown files for use with LLMs and other tools.

### What each file does

| File | Purpose | When the tools use it |
|---|---|---|
| `strategy/positioning.md` | The full positioning argument — framework chosen per client market maturity (e.g. April Dunford's five-component positioning, or Geoffrey Moore's Crossing the Chasm), always ending in the same framework-agnostic Synthesis sections — canonical for all strategy | Positioning, messaging-architecture, website, and campaign-strategy work — **not** loaded for everyday copy |
| `strategy/message-house.md` | Messaging architecture: roof, pillars, language bank — derived from the positioning | Strategy and messaging work, campaign planning — **not** loaded for everyday copy |
| `brand/brand-context.md` | Positioning distilled, audiences, competitors, products, durable guardrails | Understanding who the brand is and who it speaks to |
| `brand/brand-voice.md` | Tone, vocabulary, writing rules, example pairs | Writing any copy or content |
| `brand/brand-visual.md` | Pointer to the canonical visual source, production palette/type, document & deck conventions, visual decisions log | Generating branded documents, decks, reports, HTML |
| `brand/live-holds.md` | Time-bound holds: embargoes, hold-until-announced items, changes awaiting client confirmation — each with scope, lift condition, review-by date | Checked before finalising content; entries are removed when they lift |
| `brand/retired-language.md` | Phrases that were once canonical and are now superseded — enforced by CI | Never quoted in content; CI fails the build if a listed phrase reappears |
| `brand/news-watch.yml` | Optional. Settings for the client news roundup: institutions, competitors, topics, sources, recipients, cadence | Read by the roundup tooling only. Not a voice source, so editing it never restamps the rules file or the voice-guardian pack |
| `brand/CHANGELOG.md` | Kit version history plus the ledger of Fathom calls already mined | Reviewed on GitHub; read by brand-sync for call dedupe — never loaded into content chats |
| `project-instructions.md` | Standing instructions for any assistant using the kit: which files to load for each task (drafting, review, visual, strategy) and which never to load, the review protocol, connector routing, and which files to sync to a tool without repo access. Written to be the same in every kit: it names no client and records no file state | Pasted into a Claude Project's instructions, a Cowork preamble or another tool's instructions field |
| `reference/evidence.md` | Register of every claim, statistic, and citation — approved wording, source, vintage, status | Cited whenever content uses a claim or statistic |
| `reference/approved-copy-samples.md` | Full-length examples of approved client copy | Calibrating voice, rhythm, and structure when writing content |
| `reference/eval-cases.md` | The kit's regression answer key: labelled pass/fail snippets, one per rule the kit enforces | Scored on every voice-guardian pack regeneration and by brand-checking tooling — never loaded for everyday copy |
| `reference/fixed-briefs.md` | The short writing briefs used to test what the kit produces, the same ones every run. No rules or facts | Read by the fixed-briefs scoring run only; never loaded for everyday copy |

### Strategy layer vs operational layer

The kit has two tiers, and precedence between them is explicit:

- **`strategy/`** is the source argument. `positioning.md` is canonical for all strategic
  content; `message-house.md` derives from it (pillars map 1:1 to its Synthesis core claims).
  These files load only for strategy-shaped work — positioning, messaging, website,
  campaign planning.
- **`brand/`** is the operational distillation, loaded for everyday content work.
  `brand-context.md`'s "Brand Positioning" and "Key Messages" sections summarise the positioning and must never contradict it.
  If they disagree, the strategy file wins and the brand file gets a reconciliation pass.

Keeping the tiers separate keeps everyday contexts lean: a LinkedIn post loads the
distillation, not the 300-line argument behind it.

### Durable vs temporary rules

`brand-context.md` and the `strategy/` files hold the durable view of the brand — they
should change slowly. Anything with an expiry (an embargo, a hold-until-announced win, a
change awaiting client confirmation) goes in `brand/live-holds.md` instead, and is deleted
when its lift condition is met. Change history goes in `brand/CHANGELOG.md`, never in the
brand or strategy files themselves — history in the content files gets loaded into every
project chat and crowds out the content.

### Governance: how changes happen

- **Git is the version machinery.** Content files stay pure "what is true now". Change
  history lives in `brand/CHANGELOG.md`; the narrative rationale for a change lives in
  the pull request description. No embedded changelog headers.
- **Client sign-off maps to PRs.** Maintainer-remit edits (word-level fixes, factual
  corrections) commit directly with a CHANGELOG entry. Anything touching client-approved
  strategic content goes through a PR — and if it needs client confirmation, the open PR
  *is* the hold: it stays open until the client confirms. (Alternatively, merge with a
  scoped entry in `brand/live-holds.md` whose lift condition is the client's confirmation.)
- **Claims live in one place.** Every claim about the client has a row in
  `reference/evidence.md`, alongside the vetted research its arguments rest on;
  external research cited fresh for one piece needs a named source in the copy,
  not a row. Correct it there once, then reconcile the documents that cite
  it — never fork a claim's wording across files.
- **Superseded copy is machine-checked.** When a hero, claim, or vocabulary ruling is
  replaced, the dead phrase goes into `brand/retired-language.md` the same day. CI
  (`.github/workflows/retired-language-check.yml`) greps the kit on every push and PR
  and fails the build if a retired phrase reappears. A client-facing reference
  document that lists retired phrases on purpose (a "what we no longer say" page
  in a lite brand guide, say) opts out with one line in its leading metadata
  comment, with the reason after the `#`:

  ```markdown
  # Quick Brand Guide

  <!--
    last_updated: YYYY-MM-DD
    retired_language_check: exempt   # lists retired phrases so readers can spot them
  -->
  ```

  The marker must sit in the first `<!-- -->` block, before any body text. Use it
  instead of editing the workflow's exemption list, so the workflow stays
  identical to the template. The core files (`brand/brand-context.md`,
  `brand-voice.md`, `brand-visual.md`, `live-holds.md`, the `strategy/` files,
  `project-instructions.md`, `reference/evidence.md` and
  `approved-copy-samples.md`) can't opt out: the check fails if one carries the marker.
- **Generated deliverables are build products.** The markdown is the source of truth;
  branded .docx/PDF versions are regenerated from it, never edited directly.
- **The voice-guardian pack is a build product too.** An optional
  `reference/voice-guardian-pack.md` — a single file compiling the kit's voice
  rules, audiences, competitors, vocabulary, examples, approved copy, and usable claims for the assistant that reviews copy
  against the brand — is generated by the voice-guardian-pack skill, stamped with
  the source versions and the source commit it was built from, and never edited directly.
  Two workflows guard it, and kits without a pack skip both:
  `.github/workflows/pack-freshness-check.yml` fails any PR that changes a
  voice-relevant file without regenerating the pack, and
  `.github/workflows/pack-stale-on-main.yml` covers the gap the PR gate cannot see — a
  merge that lands voice-source changes without the pack (the gate only runs on PRs)
  opens a `pack-stale` issue on the kit, and the issue closes itself on the push that
  brings the pack current. The pack is exempt from the retired-language grep (it must
  quote retired phrases verbatim to enforce them). The last mile depends on the
  deployment: a mirror the assistant platform owns (for us, a per-client doc in our
  project management system, ClickUp, read by one brand-guardian agent that serves
  every client; users can change that system as required) is overwritten with an
  exact copy on a schedule and verified after each write, while a hand-uploaded GPT
  knowledge file — or a copy the client keeps themselves — stays a human step. Either way the pack's stamp is how you verify
  a deployed copy is current. The full method — pack anatomy, the
  filter, and generation discipline — is documented in
  [`docs/voice-guardian-pack.md`](docs/voice-guardian-pack.md).
- **The rules file is a build product too.** An optional `brand/rules.yml` lists
  the kit's mechanical rules (banned and retired terms, vocabulary pairs, holds,
  claim wording, roster, spelling regime, palette) as exact values, each with a
  `source` pointer back to the section it came from, so tools that gate copy
  load YAML instead of guessing at prose. It is regenerated in the same PR as
  any change to its source files and never edited directly; rules no script can
  test are listed under `judgement_only` so coverage stays visible.
  `.github/workflows/rules-file-check.yml` fails any push or PR where the file
  is off-schema, stale against its sources, carries a pointer that doesn't
  resolve, or carries a literal its source section doesn't contain; kits
  without the file skip it. Schema:
  [`docs/rules.schema.json`](docs/rules.schema.json); method:
  [`docs/rules-file.md`](docs/rules-file.md).
- **This public repo is guarded against confidential references.** This template is
  deliberately public, so a CI check (`.github/workflows/client-leakage-guard.yml` —
  this repository only, never client kits) greps every tracked file for a confidential
  term list held outside the repo and fails the build on a hit, reporting the file but
  never the term. Improvements backported from client kits are the known leak path;
  the guard makes that a build failure instead of an after-the-fact scrub.
- **Hold expiry is machine-watched.** Every hold in `brand/live-holds.md` carries a
  review-by date, and holds are expected to expire and be removed — so a scheduled
  workflow (`.github/workflows/holds-expiry-check.yml`) scans the file daily and
  maintains a single tracking issue listing any holds past review-by, for the account
  team to renew or lift. The issue closes itself once every date is current. An expired
  date never means a hold has lifted — the workflow surfaces it; a human confirms.
- **File freshness is machine-watched too.** Every core kit file declares a
  `review_cadence:` in its metadata block. Time-based values (`quarterly`, `monthly`,
  `annual`, `<N>d`) are date-checked daily by a second job in the same
  `holds-expiry-check.yml` workflow; event-driven values (`per-sync` — the file is
  refreshed by the sync loop; `per-rebrand`) and `exempt` (live-holds, whose per-hold
  review-by dates are watched separately) document the freshness contract without a
  date check. The clock reads `last_reviewed:` when present, falling back to
  `last_updated:` — so a review that concludes "still accurate, no changes" is recorded
  honestly by setting `last_reviewed`, never by faking a content change. Files past
  their cadence land in a single self-closing tracking issue, mirrored to the account
  team's ClickUp list like the holds issue. This turns owned review cadences from a
  calendar promise into a mechanism — stale calibration sources (an aging
  `approved-copy-samples.md` is the canonical case) get flagged where the team works.
- **The kit's structure is machine-checked.** Cross-references between kit files
  rot silently as holds are added and deleted, so a lint workflow
  (`.github/workflows/kit-lint.yml`) fails any push or PR that breaks the kit's
  referential integrity: every `brand/live-holds.md` → "Name" pointer must
  prefix-match a real hold heading (quotes normalised, so a heading's status
  suffix can change without breaking pointers — but deleting a hold without
  cleaning up its pointers fails the build); every hold must carry Scope, Lift
  condition, a real and plausible Review-by date, and Source; core files must
  carry real `last_updated` (and version) metadata plus a `review_cadence` from
  the freshness vocabulary (and a real `last_reviewed`, when present); and the
  evidence register must use its declared status vocabulary; and every eval case
  in `reference/eval-cases.md` must be complete (Expected/Tests/Tier/Snippet/Why/
  Source, with `pass | fail` and `deterministic | judgement` vocabularies) — its
  Tests pointers ride the same pointer checks as everything else, so a case
  pointing at a lifted hold or renamed section fails the build until the case is
  updated with the rule. A design-system link in `brand/brand-visual.md` § "Visual source" must sit in a row labelled exactly "Design system (working token set)", one row, holding a claude.ai artifact link or a bracketed placeholder, because that label is how brand-sync finds it. `project-instructions.md` must carry no note on the state of a kit file ("currently empty", "not yet built") and no leftover template placeholder outside its HTML comments: assistants trust that file as written, so a state note outlives the change that fills the file and the assistant skips a file that now holds rules. History and build products
  (`brand/CHANGELOG.md`, the voice-guardian pack) are exempt from the pointer
  check. On this template, placeholder values downgrade to warnings.
- **Version headers settle themselves after a sync.** The brand-sync skills never bump
  `version:` or `last_updated:` on their branches — each recommendation is a droppable
  commit, so a file's next version is only known once review decides what merges. When a
  PR from a `brand-sync*` branch merges, `.github/workflows/sync-version-reconcile.yml`
  bumps the minor version of each file the merge actually changed (a file whose commit
  was dropped keeps its version), sets `last_updated` to the merge date, and rewrites the
  new `brand/CHANGELOG.md` entry's `(proposed …)` heading to record the merge and the
  real bumps — committed straight to main in seconds, so a voice-guardian pack
  regeneration triggered by the same merge always builds from the settled headers. A
  push made with the workflow token starts no other workflow, so on a kit that carries
  `export/export.yml` it then dispatches `client-export.yml` on main itself, and the
  settled headers are exported rather than waiting for the next merge. It
  is idempotent and can be re-run by hand for a given PR; on this template it has
  nothing to act on.
- **Kits enrolled in salween-mcp export a client bundle.** salween-mcp gives a
  client's approved users their brand kit inside their own AI tools. A kit is
  enrolled when it carries `export/export.yml`, which says what is served and maps
  each hold to its title in the client edition of the voice-guardian pack.
  `.github/workflows/client-export.yml` runs `export/export_bundles.py` on every PR
  and push: it builds the bundles, fails on any leak (call links, email
  references, internal file and tool names, personal names, named competitors,
  placeholders, retired phrases), and on main publishes once the repository
  variables are set. Without `export/export.yml` the workflow skips every step and
  passes, so the template and kits that are not enrolled carry it harmlessly.
  Enrolment is a decision, never a repair: the settings file is the kit's own.
- **Account-team issues mirror into ClickUp — opt-in by label.** Most kit issues are
  ops-facing and stay in GitHub, but holds past review-by are the account team's to
  triage, and account teams live in ClickUp, not GitHub notifications. So
  `.github/workflows/clickup-issue-sync.yml` mirrors issues carrying the `clickup`
  label onto the kit's ClickUp list: opening a labelled issue creates a task (assigned
  to the account manager), editing the issue updates the task, closing the issue
  closes the task. Nobody closes anything by hand in two places; the repo stays the
  source of truth. The holds-expiry check labels its tracking issue automatically;
  add the label by hand to mirror anything else. Opt-in means a future check can
  never spam the account team's list by default — and the label gates task creation
  only, so once mirrored, an issue follows through to close even if the label is
  removed. Per-kit wiring (which list, who to assign) lives in
  `.github/clickup-sync.yml`, shipped empty here so the sync self-skips until a kit
  configures it; the API token is a per-repo Actions secret, never a committed file.

- **Kit structure syncs from this template.** This repo is the canonical base schema:
  every client kit carries the same file inventory and the same CI workflows, and a
  structural improvement born in one kit lands here first, then rolls out — kits are
  never patched from each other. Each kit's README carries a schema stamp recording the
  template commit its structure was last synced to:

  ```
  <!--
    kit_schema_version:  2026-09-12   # date of the template commit this kit's structure matches
    template_commit:     0a1b2c3      # that commit's short sha
  -->
  ```

  An internal sync skill diffs a kit against this template — file inventory, workflow
  content, metadata conventions — and opens a draft PR bringing it up to date, never
  touching the kit's content; the stamp tells that diff where to start. Two exclusions
  are part of the schema contract: `docs/` is showcase material for this repository, not
  kit schema, and `client-leakage-guard.yml` is this repository only — a client kit
  legitimately contains its own client's name. The template carries no live stamp values
  of its own; it *is* the schema.

- **Sections are referenced by name, never by number.** The numbers on
  `brand-context.md`'s headings are display sugar — they help a reader scan, and
  nothing may depend on them. Every cross-reference in a kit quotes the section
  *name* instead (`brand-context.md § "Sensitive Topics & Guardrails"`), because a
  kit that inserts a client-specific section shifts every number below it and would
  otherwise break every pointer at once.

  That makes the **names** load-bearing, so they are part of the schema: a kit uses
  this template's heading text verbatim for the sections it has. A near-miss — an
  ampersand where the template writes one, or the reverse — is invisible to a reader
  and fatal to any tool that looks a section up by name, and it will not be caught by
  a kit's own referential-integrity check, because a kit whose pointers match its own
  divergent headings is internally consistent.

  Kits **may** add sections this template does not carry — a client in the middle of
  a rebrand, a client with an approved data-source register. Add them at the tail
  where possible, keep the template's sections in their template order, and nothing
  positional breaks.

  **One deliberate exception: the generated voice-guardian pack.** The rule above is
  for the hand-written kit files, where a kit can insert its own sections. The pack
  is generated to one fixed layout of ten sections, `## 0. About this file` to
  `## 9. Escalate to the account team when…`, so its numbers never shift, and its own
  text has always cross-referenced by number ("§7 is the complete list"). Its reader
  is an agent outside the repo, which no referential-integrity check here can
  protect, so the pack's contract is stricter, not looser: all ten `## N. Heading`
  lines, number and text, verbatim and in order, checked before the pack is
  published.

### Connectors

`project-instructions.md` § "Live data sources" tells an assistant which connector
to use for performance and research data. These are the connectors we use:

| Connector | Used for |
|---|---|
| Databox | Google Analytics (GA4), Google Ads, Google Search Console and most social media metrics. The primary source |
| Planable | Post-level social data from the last 90 days, alongside Databox or to validate its social metrics |
| DataForSEO | SEO and AEO analysis: rankings, search volume, SERPs, LLM mentions, Lighthouse |
| Apify | Scraping competitor or unmanaged social accounts and posts |
| Exa | Deep website and web research |

Users can change the entries as required: add, remove or replace connectors in
that section to match the tools their team has. The routing guides tool choice
only. Where a skill names its own data source, the skill's steps win.

### File structure

```
brand-kit-template/
├── strategy/
│   ├── positioning.md
│   └── message-house.md
├── brand/
│   ├── brand-context.md
│   ├── brand-visual.md
│   ├── brand-voice.md
│   ├── live-holds.md
│   ├── news-watch.yml
│   ├── retired-language.md
│   └── CHANGELOG.md
├── reference/
│   ├── evidence.md
│   ├── approved-copy-samples.md
│   ├── eval-cases.md
│   └── fixed-briefs.md
├── .github/
│   ├── clickup-sync.yml   (per-kit ClickUp wiring — empty in the template)
│   └── workflows/
│       ├── retired-language-check.yml
│       ├── kit-lint.yml
│       ├── client-leakage-guard.yml   (this repo only — not part of the kit schema)
│       ├── holds-expiry-check.yml
│       ├── pack-freshness-check.yml
│       ├── pack-stale-on-main.yml
│       ├── clickup-issue-sync.yml
│       ├── sync-version-reconcile.yml
│       ├── rules-file-check.yml
│       └── instruction-pattern-check.yml
├── docs/
│   ├── voice-guardian-pack.md
│   ├── rules-file.md
│   └── rules.schema.json
├── project-instructions.md
├── README.md
└── LICENSE
```

---
