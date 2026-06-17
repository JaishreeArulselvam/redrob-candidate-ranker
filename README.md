# Redrob Data & AI Challenge — Intelligent Candidate Ranking System

**Participant:** Jaishree Arulselvam  
**Challenge:** Intelligent Candidate Discovery & Ranking  
**GitHub:** https://github.com/JaishreeArulselvam/redrob-candidate-ranker

---

## What This Does

Ranks 100,000 candidates for a Senior AI Engineer role using multi-signal hybrid scoring. No LLM API calls at ranking time. Runs in ~2 minutes on CPU only.

---

## Quick Start (Run It Yourself)

### Step 1 — Install Python
Make sure Python 3.8+ is installed. Check with:
```
python --version
```

### Step 2 — Install dependencies
```
pip install -r requirements.txt
```

### Step 3 — Get the dataset
Download the dataset zip from Redrob and extract it. You need the file `candidates.jsonl`.

### Step 4 — Run the ranker
```
python rank.py --candidates ./candidates.jsonl --out ./submission.csv
```

### Step 5 — See your output
Open `submission.csv` — it contains top 100 ranked candidates with score and reasoning.

---

## What You'll See in the Output

```
candidate_id, rank, score, reasoning
CAND_0086022, 1, 0.7524, "5.3 yrs exp as Senior Applied Scientist..."
CAND_0049538, 2, 0.7397, "5.8 yrs exp as Applied ML Engineer..."
...
```

---

## How It Works

Final Score = `0.40 × skill_match + 0.25 × career_trajectory + 0.20 × experience_fit + 0.15 × behavioral_signals`

**Skill Match (40%)**
- Matches JD-required skills (embeddings, vector DB, RAG, NLP, Python etc.)
- Weights proficiency level (expert=1.0, beginner=0.3)
- Considers duration of skill usage and endorsements

**Career Trajectory (25%)**
- Rewards product company history
- Detects AI/ML roles from titles and descriptions
- Penalizes consulting-only careers

**Experience Fit (20%)**
- Sweet spot: 5–9 years = full score
- Graduated penalties outside range

**Behavioral Signals (15%)**
- 23 Redrob platform signals used
- Key signals: open_to_work_flag, last_active_date, recruiter_response_rate, notice_period_days, github_activity_score, interview_completion_rate

**Honeypot Detection**
- Automatically flags impossible profiles (e.g. 8 years at a company founded 3 years ago)
- Honeypots score near 0 and never reach top 100

---

## Dataset Used

All data is from the official Redrob hackathon bundle:
- `candidates.jsonl` — 100,000 candidate profiles
- `job_description.docx` — Senior AI Engineer JD
- `redrob_signals_doc.docx` — 23 behavioral signal definitions

No external or synthetic data was used.

---

## Files

```
rank.py                    # Main ranking script
requirements.txt           # Python dependencies  
submission_metadata.yaml   # Submission metadata
jaishree_submission.csv    # Final ranked output (top 100)
README.md                  # This file
```

---

## Runtime

~2 minutes for 100,000 candidates on CPU-only machine. No GPU required. No internet connection needed during ranking.
