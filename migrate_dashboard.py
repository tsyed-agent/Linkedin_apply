#!/usr/bin/env python3
"""
One-time migration: parse existing markdown ATS review files and generate
dashboard_data.json — the single source-of-truth for the dashboard.
"""

import json
import os
import re
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def slugify(title, company):
    """Create a URL-safe slug from title + company."""
    raw = f"{title}-{company}".lower()
    raw = re.sub(r"[^a-z0-9]+", "-", raw)
    return raw.strip("-")


def extract_url(cell):
    """Extract URL from markdown link syntax [text](url) or plain text."""
    m = re.search(r"\[.*?\]\((https?://[^\)]+)\)", cell)
    if m:
        return m.group(1)
    m = re.search(r"(https?://\S+)", cell)
    if m:
        return m.group(1)
    return None


def extract_title(cell):
    """Extract plain text title from markdown link or bold syntax."""
    # Remove markdown link: [**Title**](url) -> Title
    cell = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", cell)
    # Remove bold markers
    cell = cell.replace("**", "").strip()
    return cell


def score_to_tier(score):
    if score >= 80:
        return "fire"
    elif score >= 60:
        return "star"
    else:
        return "warn"


def parse_table_rows(text, section_start, section_end=None):
    """Parse markdown table rows between two section headers."""
    # Find the section
    start_idx = text.find(section_start)
    if start_idx == -1:
        return []

    if section_end:
        end_idx = text.find(section_end, start_idx + len(section_start))
        if end_idx == -1:
            section_text = text[start_idx:]
        else:
            section_text = text[start_idx:end_idx]
    else:
        section_text = text[start_idx:]

    jobs = []
    lines = section_text.split("\n")

    for line in lines:
        line = line.strip()
        if not line.startswith("|"):
            continue
        # Skip header and separator rows
        if ":---" in line or "Job Title" in line or "ATS Score" in line:
            continue

        cells = [c.strip() for c in line.split("|")]
        # Remove empty first/last cells from leading/trailing pipes
        cells = [c for c in cells if c]

        if len(cells) < 3:
            continue

        jobs.append(cells)

    return jobs


def parse_ats_rankings(filepath):
    """Parse ats_rankings_saved_jobs.md — has 4 tier sections."""
    with open(filepath) as f:
        text = f.read()

    jobs = []
    sections = [
        ("### 🔥 Top Matches", "### 🌟"),
        ("### 🌟 Strong Matches", "### 🔹"),
        ("### 🔹 Medium Matches", "### ⚠️"),
        ("### ⚠️ Low Matches", None),
    ]

    for start, end in sections:
        rows = parse_table_rows(text, start, end)
        for cells in rows:
            # Top/Strong format: Title | Company | Score | Rationale | URL
            # Medium format: Title | Company | Score | URL
            # Low format: Title | Company | Score
            title = extract_title(cells[0])
            company = cells[1].replace("**", "").strip() if len(cells) > 1 else ""
            score_str = cells[2].replace("**", "").replace("%", "").strip() if len(cells) > 2 else "0"

            try:
                score = int(score_str)
            except ValueError:
                score = 0

            rationale = ""
            url = None

            if len(cells) >= 5:
                rationale = cells[3].replace("**", "").strip()
                url = extract_url(cells[4])
            elif len(cells) == 4:
                # Could be rationale or URL
                possible_url = extract_url(cells[3])
                if possible_url:
                    url = possible_url
                else:
                    rationale = cells[3].replace("**", "").strip()
            # Also check cell 0 for URL (some titles are links)
            if not url:
                url = extract_url(cells[0])

            job = {
                "id": slugify(title, company),
                "title": title,
                "company": company,
                "score": score,
                "tier": score_to_tier(score),
                "posted": "",
                "url": url,
                "rationale": rationale,
                "description": "",
                "status": "active",
                "resume_file": None,
                "cover_letter_file": None,
                "approved": None,
                "applied": False,
                "archived_at": None,
            }
            jobs.append(job)

    return jobs


def parse_recent_saved(filepath):
    """Parse recent_saved_jobs_review.md — has 3 sections with 'Posted' column."""
    with open(filepath) as f:
        text = f.read()

    jobs = []
    sections = [
        ("### 🔥 Top Matches", "### 🌟"),
        ("### 🌟 Strong Contenders", "### ⚠️"),
        ("### ⚠️ Stretch or Low", None),
    ]

    for start, end in sections:
        rows = parse_table_rows(text, start, end)
        for cells in rows:
            # Format: Title | Company | Posted | Score | Rationale
            title = extract_title(cells[0])
            url = extract_url(cells[0])
            company = cells[1].strip() if len(cells) > 1 else ""
            posted = cells[2].strip() if len(cells) > 2 else ""
            score_str = cells[3].replace("**", "").replace("%", "").strip() if len(cells) > 3 else "0"
            rationale = cells[4].replace("**", "").strip() if len(cells) > 4 else ""

            try:
                score = int(score_str)
            except ValueError:
                score = 0

            job = {
                "id": slugify(title, company),
                "title": title,
                "company": company,
                "score": score,
                "tier": score_to_tier(score),
                "posted": posted,
                "url": url,
                "rationale": rationale,
                "description": "",
                "status": "active",
                "resume_file": None,
                "cover_letter_file": None,
                "approved": None,
                "applied": False,
                "archived_at": None,
            }
            jobs.append(job)

    return jobs


def merge_jobs(list_a, list_b):
    """Merge two job lists, deduplicating by URL (prefer list_b for fresher data)."""
    by_url = {}
    by_id = {}

    for job in list_a:
        key = job["url"] or job["id"]
        by_url[key] = job
        by_id[job["id"]] = job

    for job in list_b:
        key = job["url"] or job["id"]
        if key in by_url:
            # Merge: keep list_b data but fill in missing fields from list_a
            existing = by_url[key]
            if not job["rationale"] and existing["rationale"]:
                job["rationale"] = existing["rationale"]
            if not job["posted"] and existing["posted"]:
                job["posted"] = existing["posted"]
        by_url[key] = job
        by_id[job["id"]] = job

    return list(by_url.values())


def apply_existing_status(jobs, status_file):
    """Apply existing applications_status.json data."""
    if not os.path.exists(status_file):
        return

    with open(status_file) as f:
        status = json.load(f)

    # Build a lookup by similar IDs
    for job in jobs:
        # Check exact match
        if job["id"] in status and status[job["id"]]:
            job["applied"] = True
        # Also check by partial match (old IDs used different format)
        for old_id, applied in status.items():
            if applied and (old_id in job["id"] or job["id"] in old_id):
                job["applied"] = True


def map_existing_resumes(jobs, resume_dir):
    """Map existing resumes to jobs based on company name in filename."""
    if not os.path.exists(resume_dir):
        return

    for fname in os.listdir(resume_dir):
        fpath = os.path.join(resume_dir, fname)
        if not os.path.isfile(fpath):
            continue

        fname_lower = fname.lower()
        for job in jobs:
            company_slug = re.sub(r"[^a-z0-9]", "", job["company"].lower())
            if company_slug and company_slug in fname_lower:
                ext = os.path.splitext(fname)[1].lower()
                if ext == ".pdf":
                    if not job["resume_file"]:
                        job["resume_file"] = f"applications/resume/{fname}"
                elif ext == ".docx":
                    if not job["resume_file"]:
                        job["resume_file"] = f"applications/resume/{fname}"


def main():
    ats_file = os.path.join(BASE_DIR, "ats_rankings_saved_jobs.md")
    recent_file = os.path.join(BASE_DIR, "recent_saved_jobs_review.md")
    status_file = os.path.join(BASE_DIR, "applications_status.json")
    resume_dir = os.path.join(BASE_DIR, "applications", "resume")
    output_file = os.path.join(BASE_DIR, "dashboard_data.json")

    jobs_a = []
    jobs_b = []

    if os.path.exists(ats_file):
        jobs_a = parse_ats_rankings(ats_file)
        print(f"Parsed {len(jobs_a)} jobs from ats_rankings_saved_jobs.md")

    if os.path.exists(recent_file):
        jobs_b = parse_recent_saved(recent_file)
        print(f"Parsed {len(jobs_b)} jobs from recent_saved_jobs_review.md")

    # Merge, preferring recent_saved for posted dates
    all_jobs = merge_jobs(jobs_a, jobs_b)
    print(f"Merged to {len(all_jobs)} unique jobs")

    # Apply existing status
    apply_existing_status(all_jobs, status_file)
    applied_count = sum(1 for j in all_jobs if j["applied"])
    print(f"Applied existing status: {applied_count} marked as applied")

    # Map existing resumes
    map_existing_resumes(all_jobs, resume_dir)
    resume_count = sum(1 for j in all_jobs if j["resume_file"])
    print(f"Mapped {resume_count} existing resumes to jobs")

    # Sort by score descending
    all_jobs.sort(key=lambda j: j["score"], reverse=True)

    # Write output
    data = {
        "version": 1,
        "generated_at": datetime.now().isoformat(),
        "jobs": all_jobs,
    }

    with open(output_file, "w") as f:
        json.dump(data, f, indent=2)

    print(f"\n✅ Written {len(all_jobs)} jobs to {output_file}")

    # Summary
    tiers = {"fire": 0, "star": 0, "warn": 0}
    for j in all_jobs:
        tiers[j["tier"]] = tiers.get(j["tier"], 0) + 1
    print(f"   🔥 Top: {tiers['fire']}  |  🌟 Strong: {tiers['star']}  |  ⚠️ Stretch/Low: {tiers['warn']}")


if __name__ == "__main__":
    main()
