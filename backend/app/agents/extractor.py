from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from difflib import SequenceMatcher
from typing import Any

from pydantic import BaseModel, Field

from app.config import get_settings
from app.models.task import TaskStatus

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "the",
    "a",
    "an",
    "and",
    "or",
    "to",
    "for",
    "of",
    "in",
    "on",
    "with",
    "is",
    "are",
    "was",
    "were",
    "we",
    "i",
    "it",
    "this",
    "that",
    "now",
    "today",
    "update",
    "status",
}


class ExtractedProposal(BaseModel):
    task_id: str | None = None
    task_code: str = ""
    task_title: str
    speaker: str
    evidence_quote: str
    proposed_status: TaskStatus
    proposed_progress: int = Field(ge=0, le=100)
    blocker_note: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    match_score: float = Field(ge=0.0, le=1.0)


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 1 and w not in _STOPWORDS}


def _parse_utterances(raw_text: str) -> list[tuple[str, str]]:
    utterances: list[tuple[str, str]] = []
    current_speaker = "Team Member"
    current_lines: list[str] = []

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = re.match(r"^([A-Za-z][A-Za-z0-9 ._-]{1,35}):\s*(.+)$", line)
        if match:
            if current_lines:
                utterances.append((current_speaker, " ".join(current_lines).strip()))
            current_speaker = match.group(1).strip()
            current_lines = [match.group(2).strip()]
        else:
            current_lines.append(line)

    if current_lines:
        utterances.append((current_speaker, " ".join(current_lines).strip()))
    return utterances


def _score_task_match(speaker: str, utterance: str, task: dict[str, Any]) -> float:
    utterance_lower = utterance.lower()
    code = str(task.get("code", "")).strip()
    if code and re.search(rf"\b{re.escape(code.lower())}\b", utterance_lower):
        return 1.0

    title = str(task.get("title", ""))
    desc = str(task.get("description", ""))
    assignee = str(task.get("assignee_name", "")).lower()

    u_tokens = _tokenize(utterance)
    t_tokens = _tokenize(f"{title} {desc}")
    overlap = len(u_tokens & t_tokens) / max(1, len(_tokenize(title)))
    seq_ratio = SequenceMatcher(None, utterance_lower, title.lower()).ratio()
    score = min(0.95, (overlap * 0.72) + (seq_ratio * 0.38))

    if assignee and (speaker.lower() in assignee or assignee in speaker.lower()):
        score = min(0.98, score + 0.18)

    return round(score, 3)


def _infer_status_and_progress(
    utterance: str,
    current_status: TaskStatus,
    current_progress: int,
) -> tuple[TaskStatus, int, str | None]:
    lower = utterance.lower()
    blocker_note: str | None = None

    blocker_match = re.search(
        r"(?:blocked by|waiting on|stuck on|pending)\s+([^.;\n]+)",
        utterance,
        flags=re.IGNORECASE,
    )
    if blocker_match:
        blocker_note = blocker_match.group(0).strip()

    pct_match = re.search(r"(\d{1,3})\s*%", lower)
    explicit_pct = max(0, min(100, int(pct_match.group(1)))) if pct_match else None

    if any(k in lower for k in ("completed", "finished", "done", "deployed", "merged", "closed", "resolved", "100%")):
        status = TaskStatus.DONE
        progress = 100 if explicit_pct is None else explicit_pct
    elif blocker_match or any(k in lower for k in ("blocked", "blocker", "stuck", "cannot proceed")):
        status = TaskStatus.BLOCKED
        progress = explicit_pct if explicit_pct is not None else max(current_progress, 40)
    elif any(k in lower for k in ("working on", "in progress", "started", "testing", "configuring", "implementing", "continuing", "progress")):
        status = TaskStatus.IN_PROGRESS
        progress = explicit_pct if explicit_pct is not None else max(current_progress, 60)
    elif any(k in lower for k in ("not started", "backlog", "queued", "next week")):
        status = TaskStatus.TODO
        progress = explicit_pct if explicit_pct is not None else 0
    else:
        status = current_status
        progress = explicit_pct if explicit_pct is not None else current_progress

    return status, progress, blocker_note


def extract_heuristic(raw_text: str, tasks: list[dict[str, Any]]) -> list[ExtractedProposal]:
    if not tasks or not raw_text.strip():
        return []

    proposals: list[ExtractedProposal] = []
    utterances = _parse_utterances(raw_text)

    for speaker, utterance in utterances:
        best_task: dict[str, Any] | None = None
        best_score = 0.0
        for task in tasks:
            score = _score_task_match(speaker, utterance, task)
            if score > best_score:
                best_score = score
                best_task = task

        if best_task is None or best_score < 0.35:
            continue

        cur_status = TaskStatus(best_task.get("status", TaskStatus.TODO.value))
        cur_progress = int(best_task.get("actual_progress", 0))
        proposed_status, proposed_progress, blocker_note = _infer_status_and_progress(
            utterance, cur_status, cur_progress
        )

        signal_boost = 0.12 if (proposed_status != cur_status or proposed_progress != cur_progress or blocker_note) else 0.0
        confidence = round(min(0.98, max(0.45, best_score * 0.85 + signal_boost)), 2)

        proposals.append(
            ExtractedProposal(
                task_id=str(best_task["id"]),
                task_code=str(best_task.get("code", "")),
                task_title=str(best_task["title"]),
                speaker=speaker,
                evidence_quote=utterance[:320],
                proposed_status=proposed_status,
                proposed_progress=proposed_progress,
                blocker_note=blocker_note,
                confidence=confidence,
                match_score=round(best_score, 2),
            )
        )

    return proposals


def _extract_via_llm(raw_text: str, tasks: list[dict[str, Any]]) -> list[ExtractedProposal] | None:
    settings = get_settings()
    if not settings.llm_api_url or not settings.llm_api_key:
        return None

    task_catalog = [
        {
            "id": str(t["id"]),
            "code": t.get("code", ""),
            "title": t["title"],
            "assignee_name": t.get("assignee_name", ""),
            "status": t.get("status", "todo"),
            "actual_progress": t.get("actual_progress", 0),
        }
        for t in tasks
    ]
    prompt = (
        "Extract task status updates from this standup transcript. "
        "Return ONLY valid JSON: {\"proposals\": [{\"task_id\": str, \"task_code\": str, "
        "\"task_title\": str, \"speaker\": str, \"evidence_quote\": str, "
        "\"proposed_status\": \"todo|in_progress|blocked|done\", "
        "\"proposed_progress\": int, \"blocker_note\": str|null, "
        "\"confidence\": float, \"match_score\": float}]}.\n"
        f"Tasks: {json.dumps(task_catalog)}\n"
        f"Transcript:\n{raw_text}"
    )
    payload = json.dumps(
        {
            "model": settings.llm_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        settings.llm_api_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.llm_api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return [ExtractedProposal.model_validate(item) for item in parsed.get("proposals", [])]
    except (urllib.error.URLError, KeyError, ValueError, TypeError) as exc:
        logger.warning("LLM extraction failed (%s); falling back to heuristic extractor.", exc)
        return None


def extract_standup_updates(raw_text: str, tasks: list[dict[str, Any]]) -> tuple[str, list[ExtractedProposal]]:
    llm_result = _extract_via_llm(raw_text, tasks)
    if llm_result is not None:
        return "llm", llm_result
    return "heuristic", extract_heuristic(raw_text, tasks)
