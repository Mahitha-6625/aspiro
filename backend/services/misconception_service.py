import json
import re
from datetime import datetime, timezone
import requests

from extensions import db
from models.misconception import MisconceptionDiagnosis
from services.code_sandbox import execute_code, evaluate_code_against_tests
from services.misconception_catalog import (
    PYTHON_MISCONCEPTIONS,
    MISCONCEPTION_BY_KEY,
    UNSURE_FALLBACK,
)
from services.rag_service import _get_gemini_config, _extract_gemini_text, answer_student_question


def utcnow():
    return datetime.now(timezone.utc)


def _normalize_output(text: str) -> str:
    return (text or "").replace("\r\n", "\n").strip()


def _ask_gemini_for_misconception(question_prompt: str, submitted_code: str, test_feedback: dict) -> tuple[str, str, str]:
    """Use Gemini to pick one of the 10 misconception keys or 'unsure'. Returns (key, reason, source)."""
    cfg = _get_gemini_config()
    if not cfg["gemini_key"]:
        return "unsure", "Gemini API key not configured.", "fallback_no_key"

    catalog_lines = "\n".join(
        f"- {item['key']}: {item['title']} — {item['description']}"
        for item in PYTHON_MISCONCEPTIONS
    )
    failed_summary = ""
    if test_feedback and test_feedback.get("results"):
        failed_cases = [r for r in test_feedback["results"] if not r.get("passed")][:2]
        failed_summary = json.dumps(failed_cases)

    prompt = (
        "You are diagnosing a student's failed Python coding submission.\n"
        "Pick the SINGLE most likely misconception key from the list below, or return \"unsure\" if none clearly fits.\n\n"
        f"Misconceptions:\n{catalog_lines}\n- unsure: None of the above clearly explains the bug.\n\n"
        f"Problem Prompt:\n{question_prompt}\n\n"
        f"Student Python Code:\n```python\n{submitted_code}\n```\n\n"
        f"Failed Test Output:\n{failed_summary}\n\n"
        'Respond strictly with valid JSON: {"misconception_key": "<key_or_unsure>", "reason": "<one sentence>"}'
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['gemini_model']}:generateContent?key={cfg['gemini_key']}"
    try:
        resp = requests.post(
            url,
            json={
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.1},
            },
            timeout=25,
        )
        if resp.status_code == 200:
            raw_text = _extract_gemini_text(resp.json())
            match = re.search(r"\{.*\}", raw_text, flags=re.DOTALL)
            if match:
                parsed = json.loads(match.group(0))
                key = str(parsed.get("misconception_key", "unsure")).strip()
                reason = str(parsed.get("reason", "")).strip()
                if key in MISCONCEPTION_BY_KEY or key == "unsure":
                    return key, reason, "gemini"
    except Exception:
        pass

    return "unsure", "Could not confirm misconception automatically via Gemini.", "gemini_fallback"


def diagnose_failed_python_question(
    student_id: int,
    question,
    submitted_code: str,
    test_feedback: dict = None,
    result_id: int = None,
):
    """Create a MisconceptionDiagnosis record for a failed Python coding question."""
    if question.question_type != "coding" or (question.language or "python").strip().lower() != "python":
        return None

    key, reason, source = _ask_gemini_for_misconception(
        question.prompt, submitted_code, test_feedback or {}
    )
    entry = MISCONCEPTION_BY_KEY.get(key) or UNSURE_FALLBACK
    status = "suspected" if key in MISCONCEPTION_BY_KEY else "unsure"

    probe_res = execute_code("python", entry["probe_snippet"])
    true_output = _normalize_output(probe_res.get("stdout", ""))

    retry = entry["retry_problem"]
    evidence = [
        {
            "event": "diagnosed",
            "at": utcnow().isoformat(),
            "detail": reason or f"Initial diagnosis ({status}): {entry['title']}",
            "source": source,
        }
    ]

    diagnosis = MisconceptionDiagnosis(
        student_id=student_id,
        question_id=question.id,
        result_id=result_id,
        topic_id=question.topic_id,
        misconception_key=entry["key"],
        misconception_title=entry["title"],
        misconception_description=entry["description"],
        status=status,
        diagnosis_source=source,
        submitted_code=submitted_code,
        probe_snippet=entry["probe_snippet"],
        misconception_output=entry["misconception_output"],
        expected_output=true_output,
        retry_prompt=retry["prompt"],
        retry_starter_code=retry["starter_code"],
        retry_test_cases=retry["test_cases"],
        evidence=evidence,
    )
    db.session.add(diagnosis)
    db.session.commit()
    return diagnosis


def submit_prediction(diagnosis: MisconceptionDiagnosis, prediction: str) -> dict:
    """Step 2: Run probe snippet in sandbox, verify prediction, and generate RAG explanation."""
    probe_res = execute_code("python", diagnosis.probe_snippet)
    true_output = _normalize_output(probe_res.get("stdout", ""))
    diagnosis.expected_output = true_output
    diagnosis.student_prediction = prediction

    pred_norm = _normalize_output(prediction)
    misc_norm = _normalize_output(diagnosis.misconception_output)
    is_correct_prediction = pred_norm == true_output
    matched_misconception = (not is_correct_prediction) and (pred_norm == misc_norm)
    diagnosis.prediction_matched = matched_misconception

    if matched_misconception:
        diagnosis.status = "confirmed"
        diagnosis.confirmed_at = utcnow()
    elif is_correct_prediction:
        diagnosis.status = "unsure"

    evidence = list(diagnosis.evidence or [])
    evidence.append(
        {
            "event": "prediction_submitted",
            "at": utcnow().isoformat(),
            "student_prediction": pred_norm,
            "true_output": true_output,
            "matched_misconception": matched_misconception,
            "correct_prediction": is_correct_prediction,
        }
    )
    diagnosis.evidence = evidence

    entry = MISCONCEPTION_BY_KEY.get(diagnosis.misconception_key) or UNSURE_FALLBACK
    rag_prompt = (
        f"Explain the Python concept behind '{diagnosis.misconception_title}' "
        f"({diagnosis.misconception_description}). "
        f"Why does this snippet:\n```python\n{diagnosis.probe_snippet}\n```\n"
        f"output `{true_output}` instead of `{pred_norm or misc_norm}`? "
        f"Search query context: {entry['rag_query']}"
    )
    rag_result = answer_student_question(rag_prompt, topic_id=diagnosis.topic_id)
    diagnosis.explanation = rag_result.get("answer", "")
    diagnosis.explanation_sources = rag_result.get("sources", [])

    db.session.commit()
    return {
        "diagnosis": diagnosis.to_dict(),
        "true_output": true_output,
        "confirmed": matched_misconception,
        "correct_prediction": is_correct_prediction,
    }


def submit_retry(diagnosis: MisconceptionDiagnosis, source_code: str) -> dict:
    """Step 3: Evaluate student's retry code in sandbox; mark fixed only if all test cases pass."""
    eval_res = evaluate_code_against_tests(
        "python", source_code, diagnosis.retry_test_cases or []
    )
    diagnosis.retry_submitted_code = source_code

    evidence = list(diagnosis.evidence or [])
    evidence.append(
        {
            "event": "retry_submitted",
            "at": utcnow().isoformat(),
            "passed_count": eval_res["passed_count"],
            "total_count": eval_res["total_count"],
            "all_passed": eval_res["all_passed"],
        }
    )
    diagnosis.evidence = evidence

    if eval_res["all_passed"]:
        diagnosis.status = "fixed"
        diagnosis.fixed_at = utcnow()

    db.session.commit()
    return {
        "diagnosis": diagnosis.to_dict(),
        "test_report": eval_res,
        "fixed": bool(eval_res["all_passed"]),
    }
