# CLAUDE.md

This file provides guidance to the Claude agent working in this repository.

## What This Project Does

This is a LinkedIn job application automation workspace for Talha Syed. The workflow involves:
1. Reviewing saved LinkedIn jobs
2. Tailoring resumes to specific job descriptions using Python document generation
3. Applying to jobs via browser automation

The **ATS Dashboard** (`http://localhost:8055`) is a complementary system that tracks all reviewed jobs. Jobs are added to the dashboard after being reviewed and scored from LinkedIn. The dashboard is where resumes and cover letters are uploaded per-job, jobs are approved or archived, and the agent reads which files to use when applying.

---

## Key Files

- `dashboard_data.json` — **single source of truth for all jobs**. Contains jobs with scores, tiers, status (active/approved/archived), resume/cover letter file paths, and descriptions. Read this to find which job to apply to and which files to use.
- `server.py` — dashboard server. Run `python3 server.py` → `http://localhost:8055`. Serves the dashboard UI and REST API.
- `profile.yml` — single source of truth for candidate data (experience, education, compensation, target roles). Always read before working on applications.
- `agent.md` — behavior rules: credentials, file upload rules, browser constraints, ATS patterns, **dashboard workflow**.
- `resume_skill.md` — the full resume-writing skill/workflow. Follow strictly when generating resumes.
- `applications/resume/` — output folder for generated resumes (legacy location).
- `applications/<job-id>/` — per-job folders for uploaded resumes and cover letters (new dashboard structure).
- `resume/` — reference resumes only. Never use directly; extract facts only.
- `talha_career_memory.md` — full career context. Read before every task.
- `application_learnings.md` — accumulated session learnings, ATS quirks, error fixes. Read before every application session.
- `ats_playbooks/` — per-ATS step-by-step guides built up over time (created automatically as new ATSes are encountered).

---

## Startup Sequence (MANDATORY — do this at the start of every session)

1. Read `talha_career_memory.md`
2. Read `application_learnings.md`
3. Read `dashboard_data.json` — check which jobs are approved, which have resumes, current statuses
4. Check `ats_playbooks/` for any playbook matching the target ATS
5. Read `profile.yml` for current compensation targets, dealbreakers, and preferences

If any of these files are missing or very short, note it and proceed — do not block.

---

## Dashboard System (`dashboard_data.json` + `server.py`)

The ATS Dashboard is the central command center for all job applications. It runs at `http://localhost:8055`.

### Starting the Dashboard
```bash
cd ~/Linkedin_apply && python3 server.py
# → http://localhost:8055
```

### Reading Job Data (for application sessions)
When you need to find the right resume/cover letter for a job, read `dashboard_data.json` directly:
```bash
# Find a specific job by ID
python3 -c "import json; d=json.load(open('dashboard_data.json')); j=[x for x in d['jobs'] if x['id']=='oncology-patient-support-specialist-novocure'][0]; print(json.dumps(j, indent=2))"

# List all approved jobs that need applications
python3 -c "import json; d=json.load(open('dashboard_data.json')); [print(f'{j[\"score\"]}% | {j[\"title\"]} @ {j[\"company\"]} | resume: {j[\"resume_file\"]}') for j in d['jobs'] if j['status']=='approved']"

# List jobs with resumes ready but not yet applied
python3 -c "import json; d=json.load(open('dashboard_data.json')); [print(f'{j[\"title\"]} @ {j[\"company\"]} → {j[\"resume_file\"]}') for j in d['jobs'] if j['resume_file'] and not j['applied']]"
```

### Updating Job Data After Actions
When you apply to a job, generate a resume, or learn new information, update `dashboard_data.json` via the API:
```bash
# Mark as applied
curl -X POST http://localhost:8055/api/jobs/<job-id>/applied

# Save a job description you fetched from LinkedIn
curl -X POST http://localhost:8055/api/jobs/<job-id>/description \
  -H 'Content-Type: application/json' \
  -d '{"description": "Full job description text..."}'
```

### Uploading Resumes via API (after generating them)
After generating a tailored resume, upload it to the dashboard:
```bash
curl -X POST http://localhost:8055/api/jobs/<job-id>/upload \
  -F 'type=resume' \
  -F 'file=@applications/resume/Talha_Syed_Bayshore_Resume.pdf'

# Upload a cover letter
curl -X POST http://localhost:8055/api/jobs/<job-id>/upload \
  -F 'type=cover_letter' \
  -F 'file=@applications/<job-id>/cover_letter.pdf'
```

### Dashboard Data Schema
Each job in `dashboard_data.json` has this structure:
```json
{
  "id": "slug-style-id",
  "title": "Job Title",
  "company": "Company Name",
  "score": 95,
  "tier": "fire|star|warn",
  "url": "https://linkedin.com/jobs/view/...",
  "rationale": "Why this job matches the candidate",
  "description": "Full job description (paste from LinkedIn)",
  "status": "active|approved|archived",
  "resume_file": "applications/<job-id>/resume.pdf",
  "cover_letter_file": "applications/<job-id>/cover_letter.pdf",
  "approved": true|false|null,
  "applied": false,
  "archived_at": null
}
```

### Application Workflow Using the Dashboard
1. **Pick a job** — read `dashboard_data.json`, filter for `status: "approved"` and `applied: false`
2. **Check for existing resume** — look at `resume_file` field. If null, generate one first.
3. **Get the resume path** — the `resume_file` field has the relative path (e.g. `applications/<job-id>/resume.pdf`)
4. **Apply** — open the `url` in browser, upload the resume from the path above
5. **Mark as applied** — `curl -X POST http://localhost:8055/api/jobs/<job-id>/applied`
6. **Log learnings** — append to `application_learnings.md`

---

## Resume Generation Workflow

The mandatory sequence when tailoring a resume:

1. Parse the job description to identify archetype, requirements, and keywords.
2. Read `profile.yml` for candidate facts.
3. Read reference resumes in `resume/` for truthful experience details.
4. Produce a per-job `resume_data_<company>.json` with the structured content schema (defined in `resume_skill.md`).
5. Run a Python script to render `.docx` and `.pdf` outputs.
6. Save outputs to `applications/resume/`.
7. Verify page count: `pdfinfo <file> | grep Pages` — must be "Pages: 1".

Never fabricate metrics, titles, tools, or dates. All content must be defensible in interview.

## Document Generation

- Use `python-docx` for `.docx` and `reportlab` for `.pdf`.
- Both libraries auto-install if missing (see `generate_resumes.py` for the pattern).
- Formatting defaults: Calibri/Helvetica, 10pt body, 16–18pt name, 0.5in side margins, 0.42in top/bottom margins, single-column, no tables or text boxes.
- Output filename convention: `Talha_Syed_<Company>_Resume.pdf` / `.docx` — short names only (e.g. `Talha_Syed_Bayshore_Resume.pdf`). Do NOT embed full role titles in filenames.

---

## Browser / File Upload Rule

The browser agent cannot interact with the native macOS file picker. Use JavaScript DataTransfer injection — see `agent.md` for the exact pattern.

---

## Login Cascade (External Sites)

1. Email (`t_syed@outlook.com`) + password.
2. Username (`talha575`).
3. "Sign in with LinkedIn" if available.
4. Create new account as last resort.

Stop immediately and notify the user if 2FA is encountered.

For web browsing tasks, use the Claude in Chrome connector.

---

## ════════════════════════════════════════
## SELF-IMPROVEMENT SYSTEM
## ════════════════════════════════════════

This agent is designed to improve with every session. The system is built on three principles borrowed from AI research:

- **Reflexion**: After failures, write a verbal reflection and fix before continuing. Never silently retry without recording why something failed.
- **Skill Library (Voyager)**: Every new ATS, form pattern, or workflow gets a reusable playbook stored in `ats_playbooks/`. Skills compound across sessions.
- **Memory Consolidation (AutoDream)**: When memory files grow large, consolidate — compress old entries into rules, archive the raw logs.

---

### Rule 1 — Immediate Error Logging (Reflexion)

When any step fails — a form error, a wrong assumption, a blocked tool, an ATS quirk — BEFORE retrying, write a short entry to `application_learnings.md`:

```
### [Date] [ATS/Site] — [Short description of error]
**What happened:** ...
**Root cause:** ...
**Fix:** ...
**Rule going forward:** ...
```

Do this in the same session, not at the end. This ensures the fix is recorded even if the session ends early.

---

### Rule 2 — Mandatory Session Wrap-Up

At the end of every application session (after the final submission or if stopping early), append a wrap-up block to `application_learnings.md`:

```
## Session Wrap-Up — [Date] — [Jobs Applied To]

**Applied:** [list of jobs + ATS used]
**What worked well:** ...
**What slowed things down:** ...
**New ATS patterns discovered:** ...
**Profile.yml updates needed:** ...
**Rules that should change:** ...
**Next session priority:** ...
```

This is not optional. Even a 3-line wrap-up is better than nothing. The compound value of these notes is what makes the agent measurably better over time.

---

### Rule 3 — ATS Playbook Creation (Skill Library)

When encountering an ATS for the first time (Taleo, Workday, Greenhouse, Lever, iCIMS, SmartRecruiters, etc.):

1. Identify the ATS from the URL or page structure.
2. Check `ats_playbooks/` for an existing playbook.
3. If no playbook exists, create `ats_playbooks/<ats_name>.md` during the session as you discover each step.
4. Record: step count, field names, character limits, file upload method, quirks, standard answers.

A playbook built once eliminates all rediscovery on every future application to that ATS. A playbook for Taleo already exists — see `ats_playbooks/taleo.md`.

---

### Rule 4 — Profile Updates from ATS Questions

When an ATS asks a question that isn't answered in `profile.yml`:
1. Answer it using best judgment from context.
2. Flag it to the user: "I answered [question] with [answer] — should I save this to your profile?"
3. On user confirmation, add it to `profile.yml` under a `ats_standard_answers:` key.

Over time, `profile.yml` becomes a complete answer bank that eliminates all back-and-forth on common questions.

---

### Rule 5 — Confidence-Gated Answering

When answering ATS questions, internally rate confidence:
- **High (>85%)**: answer directly without asking user.
- **Medium (50–85%)**: answer and note the assumption to user in one line.
- **Low (<50%)**: pause and ask the user before proceeding.

Never silently guess on questions that could disqualify the application (salary, start date, relocation, criminal record, professional licences).

---

### Rule 6 — Rule Patching (Self-Updating Instructions)

When a rule in this file or in `agent.md` proves incomplete or wrong:
1. Apply the fix in the current session.
2. Immediately edit the relevant file to patch the rule.
3. Add a comment: `# Updated [date]: [what changed and why]`

Do not wait for the user to ask. Keeping the instructions accurate is part of the job.

---

### Rule 7 — Memory Consolidation Trigger

When `application_learnings.md` exceeds ~400 lines OR after 10+ sessions:

1. Read the full file.
2. Extract all unique rules into a compressed "Consolidated Rules" section at the top.
3. Move raw session logs to `application_learnings_archive.md`.
4. Keep `application_learnings.md` under 200 lines of active rules.

This mirrors AutoDream's "prune and index" phase — keeping the active working memory lean so it loads and reads fast.

---

### Rule 8 — Post-Application Outcome Tracking

When an application outcome is known (interview, rejection, no response), record it in `applications/tracker.md`:

```
| Date | Company | Role | ATS | Resume Used | Outcome | Notes |
```

Over time this reveals which resume versions, role types, and ATS flows are converting. Use it to prioritise future applications.

---

### What Good Self-Improvement Looks Like Over Time

Session 1: Discover Taleo has 25-char job title limit → write rule → save to learnings.
Session 2: Read the rule → skip the error entirely → save 10 minutes.
Session 5: Taleo playbook is complete → zero rediscovery time on any Taleo application.
Session 10: `profile.yml` has answers to 30+ ATS questions → no user interruptions.
Session 20: Consolidate learnings → distilled set of rules → faster, tighter context.

The agent gets measurably better at this specific task — not through retraining, but through structured memory that compounds session over session.

---

## Utility Scripts

- `extract_urls.py` — scrapes LinkedIn job URLs from Gemini browser DOM snapshots.
- `inject_urls.py` — injects hyperlinks into `recent_saved_jobs_review.md`.
- `generate_resumes.py` — generates PDF + DOCX for all target roles from JSON data files.
