import os
import re
import time
from typing import List, Dict
import requests
from dotenv import dotenv_values
from flask import current_app
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from models.curriculum import Course, Topic, Resource


class KnowledgeChunk:
    def __init__(self, source_type: str, title: str, course_title: str, topic_title: str, text: str, topic_id=None, resource_id=None):
        self.source_type = source_type
        self.title = title
        self.course_title = course_title
        self.topic_title = topic_title
        self.text = text
        self.topic_id = topic_id
        self.resource_id = resource_id


def _extract_file_text(file_path: str) -> str:
    if not file_path or not os.path.exists(file_path):
        return ""
    ext = os.path.splitext(file_path)[1].lower()
    if ext in (".txt", ".md", ".py", ".sql", ".js"):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()[:15000]
        except Exception:
            return ""
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            pages = [page.extract_text() or "" for page in reader.pages[:15]]
            return "\n".join(pages)[:15000]
        except Exception:
            return ""
    return ""


def _split_chunks(text: str, max_chars: int = 550) -> List[str]:
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    chunks = []
    buf = ""
    for sent in sentences:
        if len(buf) + len(sent) + 1 <= max_chars:
            buf = f"{buf} {sent}".strip()
        else:
            if buf:
                chunks.append(buf)
            buf = sent[:max_chars]
    if buf:
        chunks.append(buf)
    return chunks


class RAGKnowledgeIndex:
    def __init__(self):
        self.chunks: List[KnowledgeChunk] = []
        self.vectorizer = None
        self.matrix = None

    def rebuild(self) -> int:
        chunks: List[KnowledgeChunk] = []
        courses = Course.query.filter_by(is_published=True).all()

        for course in courses:
            if course.description:
                chunks.append(
                    KnowledgeChunk(
                        source_type="course",
                        title=course.title,
                        course_title=course.title,
                        topic_title="Course Overview",
                        text=f"{course.title} ({course.category}): {course.description}",
                    )
                )
            for topic in course.topics:
                topic_body = f"{topic.title}. {topic.description or ''} {topic.content_markdown or ''}"
                for piece in _split_chunks(topic_body):
                    chunks.append(
                        KnowledgeChunk(
                            source_type="topic",
                            title=topic.title,
                            course_title=course.title,
                            topic_title=topic.title,
                            text=piece,
                            topic_id=topic.id,
                        )
                    )
                for res in topic.resources:
                    combined = res.content_text or ""
                    if res.file_path:
                        combined = f"{combined}\n{_extract_file_text(res.file_path)}".strip()
                    if not combined:
                        combined = f"{res.title} ({res.resource_type}) covering {topic.title}."
                    for piece in _split_chunks(f"{res.title}: {combined}"):
                        chunks.append(
                            KnowledgeChunk(
                                source_type=res.resource_type,
                                title=res.title,
                                course_title=course.title,
                                topic_title=topic.title,
                                text=piece,
                                topic_id=topic.id,
                                resource_id=res.id,
                            )
                        )

        self.chunks = chunks
        if chunks:
            self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self.matrix = self.vectorizer.fit_transform([c.text for c in chunks])
        else:
            self.vectorizer = None
            self.matrix = None
        return len(chunks)

    def retrieve(self, query: str, top_k: int = 4, topic_id: int = None) -> List[Dict]:
        if not self.chunks:
            self.rebuild()
        if not self.chunks or self.vectorizer is None or self.matrix is None:
            return []

        q_vec = self.vectorizer.transform([query])
        sims = cosine_similarity(q_vec, self.matrix).flatten()

        scored = []
        for idx, score in enumerate(sims):
            chunk = self.chunks[idx]
            boosted = float(score)
            if topic_id and chunk.topic_id == topic_id:
                boosted += 0.15
            if boosted > 0.03:
                scored.append((boosted, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        seen_texts = set()
        results = []
        for score, chunk in scored:
            if chunk.text in seen_texts:
                continue
            seen_texts.add(chunk.text)
            results.append(
                {
                    "title": chunk.title,
                    "source_type": chunk.source_type,
                    "course_title": chunk.course_title,
                    "topic_title": chunk.topic_title,
                    "topic_id": chunk.topic_id,
                    "resource_id": chunk.resource_id,
                    "relevance": round(min(score, 1.0), 3),
                    "excerpt": chunk.text,
                }
            )
            if len(results) >= top_k:
                break
        return results


rag_index = RAGKnowledgeIndex()


def _get_gemini_config() -> dict:
    env_file = {}
    if not current_app.config.get("TESTING"):
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
        if os.path.exists(env_path):
            env_file = dotenv_values(env_path)

    gemini_key = (
        env_file.get("GEMINI_API_KEY")
        or current_app.config.get("GEMINI_API_KEY")
        or current_app.config.get("AI_API_KEY")
        or ""
    ).strip()
    gemini_model = (
        env_file.get("GEMINI_MODEL")
        or current_app.config.get("GEMINI_MODEL")
        or current_app.config.get("AI_MODEL")
        or "gemini-4-hydrogen"
    ).strip()
    return {
        "gemini_key": gemini_key,
        "gemini_model": gemini_model,
    }


def get_ai_provider_status() -> dict:
    cfg = _get_gemini_config()
    gemini_ok = bool(cfg["gemini_key"])
    return {
        "active_provider": "gemini" if gemini_ok else "local_rag_fallback",
        "gemini_configured": gemini_ok,
        "gemini_model": cfg["gemini_model"],
    }


def _build_system_and_user_prompt(question: str, context_blocks: List[dict]) -> tuple[str, str]:
    if context_blocks:
        context_text = "\n\n".join(
            f"[Source {i}: {c['course_title']} > {c['topic_title']} — {c['title']} ({c['source_type']})]\n{c['excerpt']}"
            for i, c in enumerate(context_blocks, start=1)
        )
        system_msg = (
            "You are Aspiro's AI Learning Assistant. Explain concepts clearly, accurately, "
            "and pedagogically. Ground your explanation in the retrieved platform study materials "
            "provided below, citing the relevant course/topic titles when helpful."
        )
        user_msg = f"Retrieved Study Materials:\n{context_text}\n\nStudent Question: {question}"
    else:
        system_msg = (
            "You are Aspiro's AI Learning Assistant. No matching study materials were found in "
            "the platform repository yet, so provide a clear, accurate, step-by-step educational "
            "explanation to help the student learn."
        )
        user_msg = question
    return system_msg, user_msg


def _extract_gemini_text(data: dict) -> str:
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = (candidates[0].get("content") or {}).get("parts") or []
    answer_parts = [p.get("text", "") for p in parts if p.get("text") and not p.get("thought")]
    if answer_parts:
        return "\n".join(answer_parts).strip()
    fallback_parts = [p.get("text", "") for p in parts if p.get("text")]
    return "\n".join(fallback_parts).strip()


def _call_gemini(
    question: str, context_blocks: List[dict], history: List[dict], api_key: str, model: str
) -> tuple[str, str]:
    system_msg, user_msg = _build_system_and_user_prompt(question, context_blocks)
    contents = []
    for h in history[-4:]:
        if h.get("role") in ("user", "assistant") and h.get("content"):
            contents.append(
                {
                    "role": "model" if h["role"] == "assistant" else "user",
                    "parts": [{"text": h["content"][:1500]}],
                }
            )
    contents.append({"role": "user", "parts": [{"text": user_msg}]})

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "systemInstruction": {"parts": [{"text": system_msg}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.4},
    }

    last_error = ""
    for attempt in range(2):
        try:
            resp = requests.post(url, json=payload, timeout=45)
            if resp.status_code == 200:
                text = _extract_gemini_text(resp.json())
                if text:
                    return text, ""
                last_error = "Gemini returned an empty response."
                break
            try:
                err_msg = resp.json().get("error", {}).get("message", resp.text[:200])
            except Exception:
                err_msg = resp.text[:200]
            last_error = f"HTTP {resp.status_code}: {err_msg}"
            if resp.status_code in (429, 503) and attempt == 0:
                time.sleep(1.0)
                continue
            break
        except Exception as exc:
            last_error = str(exc)
            if attempt == 0:
                time.sleep(0.5)
                continue
            break

    return "", last_error


def answer_student_question(
    question: str,
    topic_id: int = None,
    history: List[dict] = None,
) -> dict:
    """RAG pipeline: Question -> Retrieve Relevant Learning Content -> Gemini 4 Hydrogen / Grounded Synthesis."""
    retrieved = rag_index.retrieve(question, top_k=4, topic_id=topic_id)
    cfg = _get_gemini_config()
    gemini_error = ""

    if cfg["gemini_key"]:
        llm_answer, gemini_error = _call_gemini(
            question, retrieved, history or [], cfg["gemini_key"], cfg["gemini_model"]
        )
        if llm_answer:
            prefix = "rag" if retrieved else "llm"
            return {
                "answer": llm_answer,
                "sources": retrieved,
                "mode": f"{prefix}_gemini",
                "provider": "gemini",
                "model": cfg["gemini_model"],
            }

    if not retrieved:
        if cfg["gemini_key"]:
            msg = (
                f"Gemini (`{cfg['gemini_model']}`) could not respond right now ({gemini_error}). "
                "Please try again in a moment, or ask your teacher to publish course materials on this topic."
            )
        else:
            msg = (
                "No matching course materials were found yet, and `GEMINI_API_KEY` is not configured. "
                "Add `GEMINI_API_KEY` in `backend/.env` to answer with `gemini-4-hydrogen`, or ask your "
                "teacher to publish course notes and resources on this topic."
            )
        return {
            "answer": msg,
            "sources": [],
            "mode": "rag_fallback",
            "provider": "local",
        }

    # Grounded deterministic synthesis using the retrieved platform excerpts
    primary = retrieved[0]
    supporting = retrieved[1:3]

    lines = [
        f"Based on **{primary['course_title']} — {primary['topic_title']}**:\n",
        primary["excerpt"],
    ]

    if supporting:
        lines.append("\n**Key Supporting Points from Learning Materials:**")
        for item in supporting:
            snippet = item["excerpt"]
            if len(snippet) > 240:
                snippet = snippet[:237].rstrip() + "..."
            lines.append(f"- **{item['title']}** ({item['source_type']}): {snippet}")

    lines.append(
        f"\n**Recommended Next Step:** Review the `{primary['topic_title']}` module resources and try a short practice check or Code Playground exercise to reinforce this concept."
    )

    return {
        "answer": "\n".join(lines),
        "sources": retrieved,
        "mode": "rag_tfidf_grounded",
        "provider": "local",
    }


def get_index_stats() -> dict:
    if not rag_index.chunks:
        rag_index.rebuild()
    return {
        "total_chunks": len(rag_index.chunks),
        "courses_indexed": len({c.course_title for c in rag_index.chunks}),
        "topics_indexed": len({c.topic_id for c in rag_index.chunks if c.topic_id}),
        "resources_indexed": len({c.resource_id for c in rag_index.chunks if c.resource_id}),
    }

