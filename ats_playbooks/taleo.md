# ATS Playbook: Taleo (Oracle Recruiting)
Built: April 27, 2026 — Bayshore HealthCare application
Applies to: bayshore.taleo.net, and any URL containing `.taleo.net`

---

## Identification

- URL pattern: `*.taleo.net/careersection/...`
- Page title pattern: "Resume Upload", "Personal Information", etc. as you step through
- Login: existing account supported — try email+password first

---

## File Upload

The `file_upload` Chrome tool is BLOCKED on Taleo. Use JavaScript DataTransfer:

```javascript
// Step 1 (bash): get base64
// base64 /path/to/resume.pdf | tr -d '\n'

// Step 2 (JS): inject
const b64 = "<full base64 string>";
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
// Confirm: input.files[0].name should return your filename
```

---

## Clicking Buttons

`form_input` does NOT work for buttons. Always use:
```javascript
const saveBtn = Array.from(document.querySelectorAll('input[type="button"]'))
  .find(b => b.title === 'Save the information provided and continue to the next page');
if (saveBtn) saveBtn.click();
```

---

## Step Map (8-step Bayshore flow — may vary by employer)

| Step | Page Title | What to do |
|------|-----------|------------|
| 1 | Resume Upload | DataTransfer inject PDF, click Save and Continue |
| 2 | Personal Information | Source tracking pre-fills to LinkedIn. Just Save and Continue |
| 3 | File Attachments | Optional. Skip with Save and Continue |
| 4 | General Questions | Radio buttons — see standard answers below |
| 5 | Job Specific Questions | Role-specific radios — check page text |
| 6 | Experience | Fill employer, job title (MAX 25 CHARS), dates, duties, education |
| 7 | eSignature | Type "Talha Syed", Save and Continue (no password needed) |
| 8 | Review and Submit | Verify all, click Submit |

---

## Standard Answers for Taleo Questions

| Question | Answer |
|----------|--------|
| Current employee at this company? | No |
| Previously worked here? | No |
| Work authorization in Canada? | Canadian citizen or Permanent resident |
| Bilingual French/English? | No |
| Willing to travel? | Yes |

---

## Critical Field Limits

| Field | Max Length | Workaround |
|-------|-----------|------------|
| Job Title (Step 6) | 25 characters | Use abbreviations: "PSP Case Manager" (16), "Case Manager" (12) |
| Responsibilities | No hard limit observed | Keep under 500 chars to be safe |

---

## Setting Fields in JSF-bound Forms

If `.value =` reverts after an error/re-render, use the native setter:
```javascript
const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
nativeSetter.call(el, 'new value');
el.dispatchEvent(new Event('input', {bubbles: true}));
el.dispatchEvent(new Event('change', {bubbles: true}));
```

---

## Checking for Errors After Each Step

```javascript
const stepEl = Array.from(document.querySelectorAll('*'))
  .find(el => el.textContent.match(/Step \d+ out of \d+/) && el.children.length === 0);
const errors = Array.from(document.querySelectorAll('[class*="error"]'))
  .map(e => e.textContent.trim()).filter(t => t && t.length > 5 && t.length < 300);
JSON.stringify({ title: document.title, step: stepEl?.textContent, errors: [...new Set(errors)].slice(0,3) });
// If document.title contains "Error -", fix before proceeding
```

---

## When read_page Returns Only Links

The accessibility tree sometimes misses Taleo's dynamic content. Fall back to:
```javascript
document.body.innerText.replace(/\s+/g,' ').substring(0, 2000)
// and
Array.from(document.querySelectorAll('input:not([type="hidden"]), select, textarea'))
  .map(f => ({id: f.id.split('-').slice(-1)[0], type: f.type, value: (f.value||'').substring(0,20)}))
```

---

## Checking Element Visibility

Never assume `display: block` means visible. Always check dimensions:
```javascript
const rect = el.getBoundingClientRect();
const isVisible = rect.width > 0 && rect.height > 0;
```

---

## Session Notes

- April 27, 2026: Successfully completed Bayshore HealthCare 8-step Taleo application.
  Existing Taleo account recognised — no new account creation needed.
  Total steps: 8. Time-consuming parts: file upload (JS injection), Job Title 25-char limit.
