# Redrob Data & AI Challenge — Intelligent Candidate Ranking System

**Participant:** Jaishree Arulselvam  
**Challenge:** Intelligent Candidate Discovery & Ranking  
**Approach:** Multi-signal hybrid scoring (no LLM API calls at ranking time)

---

## What This Builds

A candidate ranking system that scores 100,000 candidates for a Senior AI Engineer role at Redrob AI — using a multi-signal approach that combines:

1. **Skill match score** — JD-required skills matched against candidate skills with proficiency, duration, and endorsement weighting
2. **Experience fit score** — Years of experience vs JD range (5–9 yrs)
3. **Career trajectory score** — Product company history, AI/ML roles, consulting penalty
4. **Behavioral signals score** — 23 Redrob platform signals (recency, response rate, notice period, GitHub activity, etc.)
5. **Honeypot detection** — Automatic flagging of impossible/fake profiles

Final score = `0.40 × skill + 0.25 × career + 0.20 × experience + 0.15 × behavioral`

---

## Setup

```bash
pip install -r requirements.txt
```

Python 3.8+ required. No GPU needed. Runs on CPU only.

---

## Reproduce the Submission

```bash
python rank.py --candidates ./candidates.jsonl --out ./submission.csv
```

Runs in under 3 minutes on a 16GB CPU machine.

**Full options:**
```
--candidates   Path to candidates.jsonl (default: candidates.jsonl)
--out          Output CSV path (default: submission.csv)
--top          Number of top candidates (default: 100)
```

---

## Architecture

```
candidates.jsonl (100K candidates)
        │
        ▼
  [Honeypot Filter]
  - Impossible experience timelines
  - Expert proficiency with 0 months usage
  - Inconsistent career durations
        │
        ▼
  [Multi-Signal Scorer]
  ┌─────────────────────────────────────────┐
  │  Skill Match (40%)                      │
  │  → Required skills from JD              │
  │  → Proficiency weight (expert=1.0)      │
  │  → Duration weight (capped 60 months)   │
  │  → Assessment scores for AI skills      │
  ├─────────────────────────────────────────┤
  │  Career Trajectory (25%)               │
  │  → Product company history bonus       │
  │  → AI/ML role title/description match  │
  │  → Consulting-only career penalty      │
  ├─────────────────────────────────────────┤
  │  Experience Fit (20%)                  │
  │  → Sweet spot: 5–9 years = 1.0        │
  │  → Graduated penalties outside range  │
  ├─────────────────────────────────────────┤
  │  Behavioral Signals (15%)              │
  │  → open_to_work_flag                  │
  │  → last_active_date (recency)         │
  │  → recruiter_response_rate            │
  │  → interview_completion_rate          │
  │  → notice_period_days                 │
  │  → github_activity_score              │
  │  → India location / willing_to_relocate│
  └─────────────────────────────────────────┘
        │
        ▼
  Top 100 ranked CSV with reasoning
```

---

## Key Design Decisions

**Why no LLM API at ranking time?**  
The submission spec requires the ranking step to run in 5 minutes on a 16GB CPU-only machine with no network access. Calling hosted LLMs per candidate is not feasible at 100K scale. Instead, the system uses pre-defined JD-derived feature extraction that runs in O(n) time.

**Why multi-signal instead of pure embedding similarity?**  
A candidate who matches all skill keywords but hasn't logged in for 8 months and has a 5% recruiter response rate is not actually hirable. Behavioral signals are used as a multiplier to surface candidates who are both skilled AND available.

**Honeypot strategy:**  
Rather than special-casing honeypots, the system naturally penalizes impossible profiles (8 years at a company founded 3 years ago, expert in 10 skills with 0 months usage). These score near 0 and never reach top 100.

---

## AI Tools Used

- **Claude (Anthropic)** — used for development assistance, code review, and reasoning string generation logic
- All engineering decisions, weight tuning, and architecture design by the participant

---

## Files

```
rank.py                      # Main ranking script
requirements.txt             # Python dependencies
submission_metadata.yaml     # Submission metadata
README.md                    # This file
jaishree_submission.csv      # Final submission output
```
