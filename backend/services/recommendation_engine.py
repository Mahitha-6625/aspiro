import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler

from extensions import db
from models.curriculum import Course, Topic, Resource
from models.evaluation import Result
from models.learning import Progress, Recommendation, StudyPath, StudyPathItem
from models.user import StudentProfile


DIFFICULTY_MAP = {"beginner": 1, "intermediate": 2, "advanced": 3}

PREFERENCE_RESOURCE_AFFINITY = {
    "video": ["video", "tutorial", "notes"],
    "reading": ["notes", "pdf", "article", "tutorial"],
    "hands-on": ["coding_exercise", "practice", "tutorial", "notes"],
    "mixed": ["tutorial", "video", "coding_exercise", "notes", "pdf"],
}


def _pick_best_resource(topic: Topic, preference: str):
    if not topic.resources:
        return None
    preferred_order = PREFERENCE_RESOURCE_AFFINITY.get(preference, PREFERENCE_RESOURCE_AFFINITY["mixed"])
    best = None
    best_rank = 999
    for res in topic.resources:
        rank = preferred_order.index(res.resource_type) if res.resource_type in preferred_order else 50
        if rank < best_rank:
            best_rank = rank
            best = res
    return best or topic.resources[0]


def _collect_topic_performance(student_id: int) -> dict:
    """Aggregate per-topic accuracy and failed question counts from student's Results."""
    results = Result.query.filter_by(student_id=student_id).order_by(Result.submitted_at.asc()).all()
    topic_stats = {}

    for res in results:
        breakdown = res.topic_breakdown or {}
        for tid_str, stats in breakdown.items():
            try:
                tid = int(tid_str)
            except (ValueError, TypeError):
                continue
            entry = topic_stats.setdefault(
                tid, {"attempts": 0, "total_pct": 0.0, "latest_pct": 0.0, "failed_questions": 0}
            )
            pct = float(stats.get("percentage", 0.0))
            failed = int(stats.get("failed_count", 0))
            entry["attempts"] += 1
            entry["total_pct"] += pct
            entry["latest_pct"] = pct
            entry["failed_questions"] += failed

    for tid, entry in topic_stats.items():
        entry["avg_pct"] = entry["total_pct"] / max(entry["attempts"], 1)

    return topic_stats


def _compute_interest_similarities(profile: StudentProfile, topics: list) -> dict:
    """Use scikit-learn TF-IDF + cosine similarity to score student interest alignment with each topic."""
    if not topics:
        return {}

    interests_list = profile.interests or []
    query_text = " ".join(interests_list) + " " + (profile.learning_goal or "") + " " + (profile.major or "")
    query_text = query_text.strip()
    if not query_text:
        return {t.id: 0.3 for t in topics}

    corpus = [query_text]
    for t in topics:
        tags = " ".join(t.tags or [])
        course_cat = t.course.category if t.course else ""
        course_title = t.course.title if t.course else ""
        doc = f"{t.title} {t.description} {tags} {course_cat} {course_title}"
        corpus.append(doc)

    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        tfidf = vectorizer.fit_transform(corpus)
        sims = cosine_similarity(tfidf[0:1], tfidf[1:]).flatten()
        return {topics[i].id: float(sims[i]) for i in range(len(topics))}
    except ValueError:
        return {t.id: 0.25 for t in topics}


def _topological_prerequisite_sort(scored_items: list, completed_topic_ids: set) -> list:
    """Ensure prerequisites always appear before dependent topics while preserving priority order."""
    by_id = {item["topic"].id: item for item in scored_items}
    ordered = []
    visited = set()

    def visit(item):
        tid = item["topic"].id
        if tid in visited:
            return
        visited.add(tid)
        for prereq_id in (item["topic"].prerequisite_topic_ids or []):
            if prereq_id in by_id and prereq_id not in completed_topic_ids:
                visit(by_id[prereq_id])
        ordered.append(item)

    for item in sorted(scored_items, key=lambda x: x["priority_score"], reverse=True):
        visit(item)

    return ordered


def generate_study_path(student_id: int) -> dict:
    """
    Core AI Recommendation Engine:
    Analyzes assessment scores, failed questions, topic progress, skills, and interests
    using scikit-learn feature normalization + TF-IDF cosine similarity to generate
    personalized Recommendations and a sequenced StudyPath.
    """
    profile = StudentProfile.query.filter_by(user_id=student_id).first()
    if not profile:
        profile = StudentProfile(user_id=student_id)
        db.session.add(profile)
        db.session.flush()

    topics = (
        Topic.query.join(Course)
        .filter(Course.is_published.is_(True))
        .order_by(Course.id.asc(), Topic.order_index.asc())
        .all()
    )
    if not topics:
        Recommendation.query.filter_by(student_id=student_id).delete()
        existing_path = StudyPath.query.filter_by(student_id=student_id).first()
        if existing_path:
            StudyPathItem.query.filter_by(study_path_id=existing_path.id).delete()
        db.session.commit()
        return {"study_path": None, "recommendations": [], "weak_areas": []}

    progress_rows = Progress.query.filter_by(student_id=student_id).all()
    progress_map = {p.topic_id: p for p in progress_rows}
    completed_ids = {p.topic_id for p in progress_rows if p.status == "completed"}

    topic_perf = _collect_topic_performance(student_id)
    interest_sims = _compute_interest_similarities(profile, topics)
    student_level_num = DIFFICULTY_MAP.get(profile.skill_level or "beginner", 1)
    skills_dict = {k.lower(): float(v) for k, v in (profile.skills or {}).items()}

    raw_features = []
    candidate_records = []
    weak_areas = []

    for topic in topics:
        prog = progress_map.get(topic.id)
        perf = topic_perf.get(topic.id)

        is_completed = prog and prog.status == "completed"
        avg_pct = perf["avg_pct"] if perf else None
        latest_pct = perf["latest_pct"] if perf else None
        failed_q = perf["failed_questions"] if perf else 0

        # Identify weak areas even if topic was previously touched
        is_weak = (latest_pct is not None and latest_pct < 65.0) or failed_q > 0 and (latest_pct or 0) < 75.0
        if is_weak:
            weak_areas.append(
                {
                    "topic_id": topic.id,
                    "topic_title": topic.title,
                    "course_title": topic.course.title if topic.course else "",
                    "accuracy": round(latest_pct or 0.0, 1),
                    "failed_questions": failed_q,
                }
            )

        # Skip topics that are genuinely mastered & completed with strong scores
        if is_completed and not is_weak:
            continue

        # 1. Weakness signal (0..1)
        if latest_pct is not None:
            weakness_signal = max(0.0, (100.0 - latest_pct) / 100.0)
            if failed_q > 0:
                weakness_signal = min(1.0, weakness_signal + 0.12 * min(failed_q, 3))
        else:
            # Check profile skill rating if topic not tested yet
            matched_skill_scores = [
                skills_dict[tag.lower()] for tag in (topic.tags or []) if tag.lower() in skills_dict
            ]
            if matched_skill_scores:
                avg_skill = sum(matched_skill_scores) / len(matched_skill_scores)
                weakness_signal = max(0.15, (100.0 - avg_skill) / 100.0 * 0.7)
            else:
                weakness_signal = 0.45

        # 2. Interest cosine similarity (0..1)
        interest_score = interest_sims.get(topic.id, 0.2)

        # 3. Difficulty fit (0..1)
        topic_level_num = DIFFICULTY_MAP.get(topic.difficulty or "beginner", 1)
        level_gap = abs(topic_level_num - student_level_num)
        difficulty_fit = max(0.2, 1.0 - 0.35 * level_gap)

        # 4. Prerequisite readiness (0 or 1)
        prereqs = topic.prerequisite_topic_ids or []
        prereqs_met = all(pid in completed_ids for pid in prereqs)
        readiness = 1.0 if prereqs_met else 0.35

        raw_features.append([weakness_signal, interest_score, difficulty_fit, readiness])
        candidate_records.append(
            {
                "topic": topic,
                "prog": prog,
                "perf": perf,
                "is_weak": is_weak,
                "weakness_signal": weakness_signal,
                "interest_score": interest_score,
                "prereqs_met": prereqs_met,
            }
        )

    if candidate_records:
        X = np.array(raw_features, dtype=float)
        if len(X) > 1:
            scaler = MinMaxScaler()
            X_norm = scaler.fit_transform(X)
        else:
            X_norm = X

        # Weighted ML priority: weakness (0.45) + readiness (0.25) + interest (0.20) + difficulty fit (0.10)
        weights = np.array([0.45, 0.20, 0.10, 0.25])
        scores = X_norm.dot(weights)

        for idx, rec in enumerate(candidate_records):
            base_score = float(scores[idx])
            if rec["is_weak"]:
                base_score = min(1.0, base_score + 0.25)
            rec["priority_score"] = round(base_score, 4)

            # Determine category and clear human-readable reason
            perf = rec["perf"]
            if rec["is_weak"] and perf:
                rec["category"] = "weak_topic"
                rec["priority_label"] = "critical_gap" if perf["latest_pct"] < 50 else "high"
                rec["reason"] = (
                    f"Prioritized due to {perf['latest_pct']:.0f}% assessment accuracy "
                    f"({perf['failed_questions']} missed question(s)) in {rec['topic'].title}."
                )
            elif rec["weakness_signal"] >= 0.5 and not perf:
                rec["category"] = "skill_gap"
                rec["priority_label"] = "high"
                rec["reason"] = (
                    f"Addresses an identified skill gap aligned with your {profile.skill_level} level."
                )
            elif rec["interest_score"] >= 0.25:
                rec["category"] = "interest_match"
                rec["priority_label"] = "recommended"
                rec["reason"] = (
                    f"Matches your learning interests and goal ({profile.learning_goal or 'core mastery'})."
                )
            else:
                rec["category"] = "next_milestone"
                rec["priority_label"] = "enrichment"
                rec["reason"] = (
                    f"Next sequential milestone in {rec['topic'].course.title if rec['topic'].course else 'curriculum'}."
                )

    ordered_candidates = _topological_prerequisite_sort(candidate_records, completed_ids)

    # Refresh Recommendation table for this student
    Recommendation.query.filter_by(student_id=student_id).delete()
    created_recs = []
    for rec in ordered_candidates[:8]:
        best_res = _pick_best_resource(rec["topic"], profile.learning_preference or "mixed")
        row = Recommendation(
            student_id=student_id,
            topic_id=rec["topic"].id,
            resource_id=best_res.id if best_res else None,
            priority_score=rec["priority_score"],
            category=rec["category"],
            reason=rec["reason"],
        )
        db.session.add(row)
        created_recs.append(row)

    # Upsert StudyPath and rebuild StudyPathItems (preserving completed items at top/status)
    study_path = StudyPath.query.filter_by(student_id=student_id).first()
    if not study_path:
        study_path = StudyPath(student_id=student_id)
        db.session.add(study_path)
        db.session.flush()

    study_path.title = f"Personalized Path: {profile.learning_goal or 'Full-Stack & AI Mastery'}"
    study_path.goal = profile.learning_goal or "Build mastery across weak and target topics"
    if weak_areas:
        weak_names = ", ".join(w["topic_title"] for w in weak_areas[:3])
        study_path.summary = (
            f"AI prioritized {len(weak_areas)} weak area(s) ({weak_names}) ahead of upcoming topics."
        )
    else:
        study_path.summary = (
            "Path optimized for your skill level, learning preference, and topic prerequisites."
        )

    StudyPathItem.query.filter_by(study_path_id=study_path.id).delete()

    step = 1
    # Include completed topics first so student sees full milestone progression
    for topic in topics:
        if topic.id in completed_ids and not any(c["topic"].id == topic.id for c in ordered_candidates):
            db.session.add(
                StudyPathItem(
                    study_path_id=study_path.id,
                    topic_id=topic.id,
                    step_order=step,
                    status="completed",
                    priority_label="completed",
                    priority_score=1.0,
                    reason="Completed with passing mastery.",
                    estimated_minutes=topic.estimated_minutes,
                )
            )
            step += 1

    for rec in ordered_candidates:
        prog = rec["prog"]
        status = "in_progress" if (prog and prog.status == "in_progress") else "pending"
        db.session.add(
            StudyPathItem(
                study_path_id=study_path.id,
                topic_id=rec["topic"].id,
                step_order=step,
                status=status,
                priority_label=rec["priority_label"],
                priority_score=rec["priority_score"],
                reason=rec["reason"],
                estimated_minutes=rec["topic"].estimated_minutes,
            )
        )
        step += 1

    db.session.commit()

    return {
        "study_path": study_path.to_dict(),
        "recommendations": [r.to_dict() for r in created_recs],
        "weak_areas": sorted(weak_areas, key=lambda w: w["accuracy"]),
    }

