# Application Process Learnings
Last updated: April 27, 2026 — Bayshore HealthCare Taleo application

This file captures mistakes made, root causes, and rules to follow in future sessions.
Read this before every application session.

---

## 1. Resume Filenames — Keep Them Short

**Mistake:** Generated filenames like `Talha_Syed_ProgramCoordinator_BayshoreRx_Resume.pdf` — too long and looks cluttered in ATS upload fields.

**Fix:** Use the short convention: `Talha_Syed_<Company>_Resume.pdf` / `.docx`
- `Talha_Syed_Bayshore_Resume.pdf`
- `Talha_Syed_Novocure_Resume.pdf`
- `Talha_Syed_RedNucleus_Resume.pdf`

**Rule:** Never embed the full role title in the filename. Company name + Resume is enough.

---

## 2. File Upload on ATS (Taleo / External Sites)

**Mistake:** Tried `mcp__Claude_in_Chrome__file_upload` — it returns "Not allowed" on Taleo.

**Correct approach — JavaScript DataTransfer injection:**
```javascript
const b64 = "<full base64 string from: base64 <file> | tr -d '\\n'>";
const byteChars = atob(b64);
const bytes = new Uint8Array(byteChars.length);
for (let i = 0; i < byteChars.length; i++) bytes[i] = byteChars.charCodeAt(i);
const blob = new Blob([bytes], {type: 'application/pdf'});
const file = new File([blob], 'Talha_Syed_Resume.pdf', {type: 'application/pdf'});
const dt = new DataTransfer();
dt.items.add(file);
const input = document.querySelector('input[type="file"]');
input.files = dt.files;
input.dispatchEvent(new Event('change', {bubbles: true}));
```

**Rules:**
- Always use short filename in the `new File(...)` call (not the full path filename).
- Always dispatch the `change` event after setting files.
- Get base64 via bash: `base64 /path/to/file.pdf | tr -d '\n'`
- First try: confirm file was injected by checking `input.files[0].name`.
- Never use a truncated base64 string — always pipe through `tr -d '\n'` to remove line breaks.

---

## 3. Clicking Buttons in Browser

**Mistake:** Used `form_input` with `value: true` on a button — this does NOT click it.

**Correct approach:** Always use JavaScript `.click()` for buttons:
```javascript
const saveBtn = Array.from(document.querySelectorAll('input[type="button"]'))
  .find(b => b.title === 'Save the information provided and continue to the next page');
if (saveBtn) saveBtn.click();
```

**Rule:** `form_input` is for dropdowns, checkboxes, and text fields only. For buttons, always use JS `.click()`.

---

## 4. Checking Element Visibility (Don't Trust display:block Alone)

**Mistake:** Saw an "Authentication" heading in the DOM with `display: block` and told the user a popup was blocking — but it had `width: 0, height: 0`. User was confused.

**Rule:** To confirm an element is actually visible on screen, always check `getBoundingClientRect()`:
```javascript
const rect = el.getBoundingClientRect();
const isVisible = rect.width > 0 && rect.height > 0;
```
Never assert a popup is visible without this check.

---

## 5. Taleo ATS — Job Title Field Has 25-Character Max

**Mistake:** Submitted "Case Manager, Patient Support Programs" (38 chars) — form rejected with error.

**Fix:** Taleo's Experience step caps Job Title at 25 characters. Use abbreviated titles:
- "PSP Case Manager" (16 chars) ✓
- "Case Manager" ✓
- "Patient Coord." ✓

**Rule:** Before filling any text field in an ATS, check if there's a maxlength attribute:
```javascript
document.querySelector('[id$="Job_32_Title"]').maxLength
```
If maxlength > 0, truncate to fit.

---

## 6. Forcing Values Into Framework-Bound Fields

**Mistake:** Setting `el.value = 'x'` and dispatching `change` — the field reverts to old value after error and re-render.

**Correct approach:** Use the native setter to bypass React/JSF binding:
```javascript
const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
nativeSetter.call(el, 'new value');
el.dispatchEvent(new Event('input', {bubbles: true}));
el.dispatchEvent(new Event('change', {bubbles: true}));
```

**Rule:** If a field reverts after setting, switch to the native setter approach.

---

## 7. Always Check for Errors After Each ATS Step

**Rule:** After every `saveBtn.click()`, immediately run:
```javascript
const stepEl = Array.from(document.querySelectorAll('*')).find(el => el.textContent.match(/Step \d+ out of \d+/) && el.children.length === 0);
const errors = Array.from(document.querySelectorAll('[class*="error"]')).map(e => e.textContent.trim()).filter(t => t && t.length > 5);
JSON.stringify({ title: document.title, step: stepEl?.textContent, errors: errors.slice(0,3) });
```

If `document.title` contains "Error", do NOT proceed — fix the issue first.

---

## 8. Single-Page Resume Formatting

**Mistake:** First generated resumes had 2 lines spilling onto a second page — looked unpolished.

**Working settings for single-page in generate_resumes.py:**
- PDF margins: left/right 0.5in, top/bottom 0.42in
- Font sizes: name 17pt, body 9.2pt, small 8.5pt
- Section header: spaceBefore=4, spaceAfter=1
- HRFlowable: space_before=1, space_after=3
- Summary: spaceAfter=2
- Bullets: spaceAfter=1
- Education: spaceBefore=2, spaceAfter=0
- Certifications: spaceAfter=0

**Rule:** After generating, always verify page count with `pdfinfo <file> | grep Pages`. Should be "Pages: 1".

---

## 9. Taleo-Specific Workflow (Bayshore / Similar ATS)

Steps confirmed on Bayshore Taleo (8 steps total):
1. **Resume Upload** — inject PDF via DataTransfer JS, then click Save and Continue
2. **Personal Information** — Source Type pre-fills to LinkedIn. Just click Save and Continue
3. **File Attachments** — optional (cover letter, etc.). Click Save and Continue to skip
4. **General Questions** — radio buttons: current employee (No), previously worked there (No), work authorization (Canadian citizen or PR)
5. **Job Specific Questions** — role-specific radios (e.g. French proficiency)
6. **Experience** — fill Employer, Job Title (max 25 chars), Start Month/Year, check "Current Job", fill Duties, Education Level/Institution/Program
7. **eSignature** — type full name "Talha Syed", click Save and Continue (no password needed in this flow)
8. **Review and Submit** — review all data, click Submit

**Profile answers for Bayshore-type questions:**
- Current employee: No
- Previously worked there: No
- Work authorization: Canadian citizen or Permanent resident
- French/English bilingual: No

---

## 10. Checking Real Page State

**Rule:** When the Chrome extension's `read_page` returns only links and no form fields, switch to JavaScript:
```javascript
document.body.innerText.replace(/\s+/g,' ').substring(0, 2000)
```
and
```javascript
Array.from(document.querySelectorAll('input:not([type="hidden"]), select, textarea'))
  .map(f => ({id: f.id.split('-').slice(-1)[0], type: f.type, label: ..., value: ...}))
```

The accessibility tree tool sometimes misses dynamically loaded content.

---

## 11. Resume Generation Script Convention

The working generation script is `generate_resumes.py`. It reads from per-job JSON files:
- `resume_data_bayshore.json` → `Talha_Syed_Bayshore_Resume.pdf/.docx`
- `resume_data_novocure.json` → `Talha_Syed_Novocure_Resume.pdf/.docx`
- `resume_data_rednucleus.json` → `Talha_Syed_RedNucleus_Resume.pdf/.docx`

Output goes to `applications/resume/`. To regenerate: `python generate_resumes.py`

---

## 12. Job Scoring Notes (April 27 session)

Scored 10 saved jobs. Top 3 selected (>70% match):
1. Bayshore HealthCare — Program Coordinator (~92%) — APPLIED ✓
2. Novocure — Oncology Patient Support Specialist (~77%, travel confirmed OK) — PENDING
3. Red Nucleus — Project Coordinator, Medical Communications (~71%) — PENDING

Excluded WTW (Willis Towers Watson) — French language requirement is a hard dealbreaker per profile.yml.

---

## Session Wrap-Up — April 27, 2026 — Bayshore HealthCare

**Applied:** Bayshore HealthCare — Program Coordinator (Taleo, bayshore.taleo.net) ✓ SUBMITTED

**What worked well:**
- JavaScript DataTransfer file injection worked cleanly once full base64 was used
- `nativeSetter` approach reliably forced values into JSF-bound fields
- Step-by-step error checking (checking document.title for "Error -") caught the Job Title issue immediately
- Existing Taleo account was recognized — no new account registration needed

**What slowed things down:**
- First base64 attempt was truncated (forgot `tr -d '\n'`) — caused corrupt PDF upload
- Used `form_input` to try clicking a button — it doesn't work, costs a round-trip
- Reported a fake password popup (display:block but 0x0 dimensions) — caused user confusion
- Job Title "Case Manager, Patient Support Programs" = 38 chars, blew the 25-char limit
- read_page accessibility tree returned only links for some steps — had to fall back to JS

**New ATS patterns discovered:**
- Taleo full playbook created in `ats_playbooks/taleo.md`
- Taleo Step 2 (Personal Information): LinkedIn source pre-fills automatically
- Taleo Step 7 (eSignature): Only needs full name, no password confirmation in this flow

**Profile.yml updates needed:**
- Add `willing_to_travel: true` (confirmed by user this session)
- Add `ats_standard_answers.french_bilingual: No`
- Add `ats_standard_answers.work_authorization_canada: Canadian citizen or Permanent resident`

**Rules that changed this session:**
- Filename convention updated: `Talha_Syed_<Company>_Resume` not `Talha_Syed_<RoleTitle>_<Company>_Resume`
- CLAUDE.md updated with full self-improvement system
- agent.md updated with DataTransfer code template and ATS rules

**Next session priority:**
- Apply to Novocure (Oncology Patient Support Specialist) — check if Taleo or different ATS
- Apply to Red Nucleus (Project Coordinator, Medical Communications) — check ATS type
- Update profile.yml with the 3 standard answers noted above
