"""
Redrob Data & AI Challenge — Intelligent Candidate Ranking System
Author: Jaishree Arulselvam
Approach: Multi-signal hybrid scoring
  1. Skill match score (JD-required skills vs candidate skills + proficiency)
  2. Experience fit score (years of experience vs JD requirement)
  3. Career trajectory score (product companies, AI/ML roles, no pure consulting)
  4. Behavioral signals score (activity, availability, engagement)
  5. Honeypot detection (flag impossible profiles)
Final score = weighted combination of above signals
"""

import json
import csv
import argparse
import sys
from datetime import datetime, date
from pathlib import Path

# ─── JD-derived constants ────────────────────────────────────────────────────

# Hard required skills from JD
REQUIRED_SKILLS = {
    "embeddings", "vector database", "vector search", "semantic search",
    "sentence-transformers", "faiss", "pinecone", "weaviate", "qdrant",
    "milvus", "opensearch", "elasticsearch", "retrieval", "ranking",
    "information retrieval", "nlp", "python", "llm", "fine-tuning",
    "rag", "retrieval augmented", "hybrid search", "ndcg", "mrr",
    "a/b testing", "evaluation framework", "reranking", "re-ranking",
    "bm25", "dense retrieval", "sparse retrieval", "transformer",
    "bert", "embeddings-based", "learning to rank"
}

# Nice-to-have skills
BONUS_SKILLS = {
    "lora", "qlora", "peft", "xgboost", "learning to rank",
    "distributed systems", "inference optimization", "hr tech",
    "recruiting", "open source", "pytorch", "tensorflow", "huggingface"
}

# Disqualifying signals from JD
CONSULTING_FIRMS = {
    "tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini",
    "tech mahindra", "hcl", "mphasis", "hexaware"
}

# JD experience range
JD_EXP_MIN = 5.0
JD_EXP_MAX = 9.0

# Preferred locations from JD
PREFERRED_LOCATIONS = {"pune", "noida", "hyderabad", "mumbai", "bangalore",
                       "bengaluru", "delhi", "india"}

TODAY = date(2026, 6, 17)


# ─── Honeypot detection ───────────────────────────────────────────────────────

def is_honeypot(candidate):
    """Detect impossible/fake profiles."""
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", [])
    skills = candidate.get("skills", [])

    yoe = profile.get("years_of_experience", 0) or 0

    # Check: claims experience at company that didn't exist long enough
    for job in career:
        start = job.get("start_date", "")
        duration = job.get("duration_months", 0) or 0
        if start:
            try:
                start_year = int(start[:4])
                # Company founded 3 years ago but candidate has 8 years there
                if duration > 0 and yoe > 0:
                    if duration / 12 > yoe + 2:
                        return True
            except:
                pass

    # Check: expert in 10+ skills with 0 months used
    expert_zero_duration = sum(
        1 for s in skills
        if s.get("proficiency") in ("expert", "advanced")
        and (s.get("duration_months") or 0) == 0
    )
    if expert_zero_duration >= 5:
        return True

    # Check: total claimed experience months >> actual years_of_experience
    total_months = sum(j.get("duration_months", 0) or 0 for j in career)
    if total_months > 0 and yoe > 0:
        if total_months / 12 > yoe * 2.5 and yoe > 3:
            return True

    # Check: negative or impossible years
    if yoe < 0 or yoe > 45:
        return True

    return False


# ─── Scoring functions ────────────────────────────────────────────────────────

def normalize(val, min_val, max_val):
    if max_val == min_val:
        return 0.5
    return max(0.0, min(1.0, (val - min_val) / (max_val - min_val)))


def score_skills(candidate):
    """Score based on skill match to JD requirements."""
    skills = candidate.get("skills", [])
    if not skills:
        return 0.0

    skill_names = set()
    skill_score_map = {}

    for s in skills:
        name = (s.get("name") or "").lower().strip()
        proficiency = s.get("proficiency", "beginner")
        duration = s.get("duration_months") or 0
        endorsements = s.get("endorsements") or 0

        # Proficiency weights
        prof_w = {"expert": 1.0, "advanced": 0.85, "intermediate": 0.6,
                  "beginner": 0.3}.get(proficiency, 0.3)

        # Duration weight (capped at 60 months = 5 years)
        dur_w = min(1.0, duration / 60) if duration > 0 else 0.2

        # Endorsement boost
        end_w = min(1.0, endorsements / 30)

        skill_val = (prof_w * 0.5) + (dur_w * 0.3) + (end_w * 0.2)
        skill_names.add(name)
        skill_score_map[name] = skill_val

    # Match required skills
    required_hit = []
    for req in REQUIRED_SKILLS:
        for skill_name, val in skill_score_map.items():
            if req in skill_name or skill_name in req:
                required_hit.append(val)
                break

    # Match bonus skills
    bonus_hit = []
    for bon in BONUS_SKILLS:
        for skill_name, val in skill_score_map.items():
            if bon in skill_name or skill_name in bon:
                bonus_hit.append(val)
                break

    required_score = (sum(required_hit) / len(REQUIRED_SKILLS)) if REQUIRED_SKILLS else 0
    bonus_score = (sum(bonus_hit) / len(BONUS_SKILLS)) * 0.3 if BONUS_SKILLS else 0

    # Also check assessment scores for relevant skills
    signals = candidate.get("redrob_signals", {})
    assessments = signals.get("skill_assessment_scores", {}) or {}
    ai_assessments = []
    relevant_assessment_keys = ["nlp", "llm", "fine-tuning", "embedding",
                                 "retrieval", "ranking", "python", "ml"]
    for k, v in assessments.items():
        if any(rk in k.lower() for rk in relevant_assessment_keys):
            ai_assessments.append(v / 100.0)

    assessment_bonus = (sum(ai_assessments) / len(ai_assessments)) * 0.2 if ai_assessments else 0

    return min(1.0, required_score + bonus_score + assessment_bonus)


def score_experience(candidate):
    """Score based on experience fit to JD range (5-9 years)."""
    yoe = candidate.get("profile", {}).get("years_of_experience", 0) or 0

    if yoe < 1:
        return 0.0
    elif yoe < JD_EXP_MIN:
        # Under-experienced but not disqualifying below 3
        return normalize(yoe, 1, JD_EXP_MIN) * 0.5
    elif yoe <= JD_EXP_MAX:
        # Sweet spot
        return 1.0
    elif yoe <= 12:
        # Slightly over — still okay
        return 0.85
    elif yoe <= 18:
        return 0.65
    else:
        # Very senior — might be overqualified
        return 0.45


def score_career(candidate):
    """Score based on career trajectory — product companies, AI roles."""
    career = candidate.get("career_history", [])
    profile = candidate.get("profile", {})

    if not career:
        return 0.3

    total_score = 0.0
    total_weight = 0.0

    only_consulting = True
    has_product_company = False
    has_ai_role = False

    for job in career:
        company = (job.get("company") or "").lower()
        title = (job.get("title") or "").lower()
        desc = (job.get("description") or "").lower()
        industry = (job.get("industry") or "").lower()
        duration = job.get("duration_months") or 1
        is_current = job.get("is_current", False)

        job_score = 0.5  # baseline

        # Check if consulting (penalize if only consulting)
        is_consulting = any(cf in company for cf in CONSULTING_FIRMS)
        if not is_consulting:
            only_consulting = False

        # AI/ML role bonus
        ai_role_keywords = ["ml", "machine learning", "ai", "artificial intelligence",
                             "nlp", "data scientist", "research", "embedding", "llm",
                             "ranking", "retrieval", "search engineer"]
        if any(kw in title or kw in desc for kw in ai_role_keywords):
            job_score += 0.3
            has_ai_role = True

        # Product company bonus
        if industry in ("technology", "software", "saas", "ai/ml", "product"):
            job_score += 0.15
            has_product_company = True

        # Current role gets higher weight
        weight = duration * (1.5 if is_current else 1.0)
        total_score += job_score * weight
        total_weight += weight

    career_score = (total_score / total_weight) if total_weight > 0 else 0.3

    # Penalize all-consulting career
    if only_consulting:
        career_score *= 0.5

    # Bonus for product company experience
    if has_product_company:
        career_score = min(1.0, career_score + 0.1)

    if has_ai_role:
        career_score = min(1.0, career_score + 0.1)

    return min(1.0, career_score)


def score_behavioral(candidate):
    """Score based on Redrob behavioral signals — availability & engagement."""
    signals = candidate.get("redrob_signals", {})
    if not signals:
        return 0.3

    score = 0.0
    weights = 0.0

    # 1. Open to work (hard signal)
    otw = signals.get("open_to_work_flag", False)
    score += (1.0 if otw else 0.2) * 2.0
    weights += 2.0

    # 2. Last active date (recency matters)
    last_active = signals.get("last_active_date")
    if last_active:
        try:
            la_date = datetime.strptime(last_active[:10], "%Y-%m-%d").date()
            days_inactive = (TODAY - la_date).days
            if days_inactive <= 7:
                active_score = 1.0
            elif days_inactive <= 30:
                active_score = 0.85
            elif days_inactive <= 90:
                active_score = 0.6
            elif days_inactive <= 180:
                active_score = 0.35
            else:
                active_score = 0.1
            score += active_score * 2.0
            weights += 2.0
        except:
            pass

    # 3. Recruiter response rate
    rrr = signals.get("recruiter_response_rate")
    if rrr is not None:
        score += float(rrr) * 1.5
        weights += 1.5

    # 4. Response time (lower is better, cap at 168h = 1 week)
    art = signals.get("avg_response_time_hours")
    if art is not None:
        rt_score = max(0, 1.0 - (float(art) / 168))
        score += rt_score * 1.0
        weights += 1.0

    # 5. Interview completion rate
    icr = signals.get("interview_completion_rate")
    if icr is not None:
        score += float(icr) * 1.5
        weights += 1.5

    # 6. Notice period (JD prefers < 30 days)
    np_days = signals.get("notice_period_days")
    if np_days is not None:
        if np_days <= 15:
            np_score = 1.0
        elif np_days <= 30:
            np_score = 0.85
        elif np_days <= 60:
            np_score = 0.6
        elif np_days <= 90:
            np_score = 0.4
        else:
            np_score = 0.2
        score += np_score * 1.0
        weights += 1.0

    # 7. Willing to relocate (JD is Pune/Noida)
    wtr = signals.get("willing_to_relocate", False)
    location = (candidate.get("profile", {}).get("location") or "").lower()
    country = (candidate.get("profile", {}).get("country") or "").lower()
    in_india = country == "india" or any(loc in location for loc in PREFERRED_LOCATIONS)

    if in_india:
        score += 1.0 * 1.0
    elif wtr:
        score += 0.7 * 1.0
    else:
        score += 0.2 * 1.0
    weights += 1.0

    # 8. GitHub activity (important for this JD)
    gh = signals.get("github_activity_score")
    if gh is not None and gh >= 0:
        score += normalize(float(gh), 0, 80) * 1.5
        weights += 1.5

    # 9. Saved by recruiters (social proof)
    sbr = signals.get("saved_by_recruiters_30d") or 0
    score += normalize(float(sbr), 0, 20) * 0.5
    weights += 0.5

    # 10. Profile completeness
    pc = signals.get("profile_completeness_score") or 0
    score += normalize(float(pc), 40, 100) * 0.5
    weights += 0.5

    # 11. Verified contact (hireable signal)
    ve = signals.get("verified_email", False)
    vp = signals.get("verified_phone", False)
    score += (0.5 if ve else 0) + (0.5 if vp else 0)
    weights += 1.0

    return score / weights if weights > 0 else 0.3


def score_candidate(candidate):
    """Compute final weighted composite score."""
    if is_honeypot(candidate):
        return 0.0, True

    skill_s = score_skills(candidate)
    exp_s = score_experience(candidate)
    career_s = score_career(candidate)
    behav_s = score_behavioral(candidate)

    # Weights: skills most important, then career, then experience, then behavioral
    final = (
        skill_s   * 0.40 +
        career_s  * 0.25 +
        exp_s     * 0.20 +
        behav_s   * 0.15
    )

    return round(final, 6), False


def build_reasoning(candidate, score):
    """Build honest, specific 1-2 sentence reasoning per JD spec."""
    profile = candidate.get("profile", {})
    signals = candidate.get("redrob_signals", {})
    skills = candidate.get("skills", [])

    yoe = profile.get("years_of_experience", 0) or 0
    title = profile.get("current_title", "")
    company = profile.get("current_company", "")
    location = profile.get("location", "")

    # Top matching skills
    relevant = []
    for s in skills:
        name = (s.get("name") or "").lower()
        if any(req in name or name in req for req in REQUIRED_SKILLS):
            relevant.append(s.get("name"))
    relevant = relevant[:3]

    rrr = signals.get("recruiter_response_rate")
    np_days = signals.get("notice_period_days")
    otw = signals.get("open_to_work_flag", False)
    gh = signals.get("github_activity_score", -1)
    icr = signals.get("interview_completion_rate")

    parts = []

    # Core profile line
    skill_str = ", ".join(relevant) if relevant else "general software skills"
    parts.append(f"{yoe:.1f} yrs exp as {title} at {company}; core match on {skill_str}.")

    # Signals line
    sig_parts = []
    if otw:
        sig_parts.append("actively open to work")
    if rrr is not None and rrr >= 0.6:
        sig_parts.append(f"strong recruiter response rate ({rrr:.0%})")
    if np_days is not None and np_days <= 30:
        sig_parts.append(f"notice {np_days}d")
    if gh is not None and gh >= 40:
        sig_parts.append(f"GitHub active ({gh:.0f})")
    if icr is not None and icr >= 0.7:
        sig_parts.append(f"interview completion {icr:.0%}")
    if location:
        sig_parts.append(f"based in {location}")

    if sig_parts:
        parts.append(" | ".join(sig_parts[:4]) + ".")

    return " ".join(parts)[:300]


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Redrob Candidate Ranker")
    parser.add_argument("--candidates", default="candidates.jsonl",
                        help="Path to candidates.jsonl file")
    parser.add_argument("--out", default="submission.csv",
                        help="Output CSV path")
    parser.add_argument("--top", type=int, default=100,
                        help="Number of top candidates to output")
    args = parser.parse_args()

    print(f"Loading candidates from {args.candidates}...")
    candidates = []
    with open(args.candidates, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                candidates.append(json.loads(line))

    print(f"Loaded {len(candidates):,} candidates. Scoring...")

    scored = []
    honeypots_caught = 0

    for i, c in enumerate(candidates):
        if i % 10000 == 0:
            print(f"  Progress: {i:,} / {len(candidates):,}")
        score, is_hp = score_candidate(c)
        if is_hp:
            honeypots_caught += 1
        scored.append((c, score, is_hp))

    print(f"Scoring complete. Honeypots caught: {honeypots_caught}")

    # Sort by score descending
    scored.sort(key=lambda x: (-x[1], x[0]["candidate_id"]))

    # Take top N (excluding honeypots — they'll naturally be at the bottom)
    top_candidates = [(c, s) for c, s, hp in scored if not hp][:args.top]

    # Ensure exactly 100
    if len(top_candidates) < args.top:
        print(f"Warning: only {len(top_candidates)} non-honeypot candidates found")

    print(f"Writing top {len(top_candidates)} to {args.out}...")

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_ALL)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for rank, (candidate, score) in enumerate(top_candidates, 1):
            cid = candidate["candidate_id"]
            reasoning = build_reasoning(candidate, score)
            writer.writerow([cid, rank, f"{score:.4f}", reasoning])

    print(f"Done! Output: {args.out}")
    print(f"Top 5 candidates:")
    for rank, (c, s) in enumerate(top_candidates[:5], 1):
        print(f"  {rank}. {c['candidate_id']} | score={s:.4f} | {c['profile'].get('current_title')} | {c['profile'].get('years_of_experience')}yrs")


if __name__ == "__main__":
    main()
