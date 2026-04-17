"""OpenAI-backed reporting assistant generation with a grounded local fallback."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping, Sequence

import httpx

from ..core.config import settings


_REPORTING_ASSISTANT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["answer", "evidence", "suggested_actions", "follow_up_prompts", "disclaimer"],
    "properties": {
        "answer": {"type": "string"},
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["label", "value", "context"],
                "properties": {
                    "label": {"type": "string"},
                    "value": {"type": "string"},
                    "context": {"type": "string"},
                },
            },
        },
        "suggested_actions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["title", "owner", "due_window", "rationale"],
                "properties": {
                    "title": {"type": "string"},
                    "owner": {"type": "string"},
                    "due_window": {"type": "string"},
                    "rationale": {"type": "string"},
                },
            },
        },
        "follow_up_prompts": {"type": "array", "items": {"type": "string"}},
        "disclaimer": {"type": "string"},
    },
}

_SEVERITY_ORDER = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}


@dataclass(slots=True)
class ReportingAssistantGeneration:
    """Normalized assistant output used by the router."""

    answer: str
    evidence: list[dict[str, str]]
    suggested_actions: list[dict[str, str]]
    follow_up_prompts: list[str]
    used_openai: bool
    fallback_reason: str | None = None


def build_reporting_assistant_prompt(context: Mapping[str, Any]) -> tuple[str, str]:
    """Build the developer instructions and user prompt for the OpenAI request."""
    context_json = json.dumps(context, indent=2, ensure_ascii=True, default=str)
    developer_prompt = (
        "You are an internal reporting assistant for a clinical operations dashboard.\n"
        "Use only the provided context. Do not use outside knowledge, inference beyond the records, "
        "or unstated assumptions.\n"
        "If the answer is not directly supported by the context, say that it is unknown from the provided "
        "records and explain what is missing.\n"
        "Keep all evidence, actions, and follow-up prompts grounded in the context.\n"
        "Return only valid JSON that matches the requested schema.\n\n"
        f"CONTEXT:\n{context_json}"
    )
    user_prompt = f"Question: {context.get('question', '').strip()}"
    return developer_prompt, user_prompt


def generate_reporting_assistant_output(context: Mapping[str, Any]) -> ReportingAssistantGeneration:
    """Call OpenAI when configured, otherwise fall back to a local grounded response."""
    api_key = (settings.OPENAI_API_KEY or "").strip()
    if not api_key:
        return _build_local_fallback(context, "OPENAI_API_KEY is not configured.")

    model = settings.OPENAI_ASSISTANT_MODEL.strip() or "gpt-4.1-mini"
    developer_prompt, user_prompt = build_reporting_assistant_prompt(context)
    payload = {
        "model": model,
        "instructions": developer_prompt,
        "input": user_prompt,
        "max_output_tokens": 700,
        "text": {
            "format": {
                "type": "json_schema",
                "name": "reporting_assistant_output",
                "schema": _REPORTING_ASSISTANT_SCHEMA,
                "strict": True,
            }
        },
    }

    try:
        with httpx.Client(
            timeout=httpx.Timeout(settings.OPENAI_TIMEOUT_SECONDS, connect=min(10.0, settings.OPENAI_TIMEOUT_SECONDS))
        ) as client:
            response = client.post(
                "https://api.openai.com/v1/responses",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            text = _extract_response_text(data)
            parsed = json.loads(text)
            return ReportingAssistantGeneration(
                answer=_require_text(parsed, "answer"),
                evidence=_normalize_evidence(parsed.get("evidence", [])),
                suggested_actions=_normalize_actions(parsed.get("suggested_actions", [])),
                follow_up_prompts=_normalize_prompts(parsed.get("follow_up_prompts", [])),
                used_openai=True,
            )
    except Exception as exc:  # noqa: BLE001
        return _build_local_fallback(context, f"OpenAI request failed: {exc.__class__.__name__}.")


def _extract_response_text(data: Mapping[str, Any]) -> str:
    """Pull the generated JSON text out of a Responses API payload."""
    output_text = data.get("output_text")
    if isinstance(output_text, str) and output_text.strip():
        return output_text.strip()

    for item in data.get("output", []):
        if not isinstance(item, Mapping):
            continue
        if item.get("type") == "message":
            for content in item.get("content", []):
                if not isinstance(content, Mapping):
                    continue
                if content.get("type") in {"output_text", "text"} and isinstance(content.get("text"), str):
                    text = content["text"].strip()
                    if text:
                        return text

    raise ValueError("OpenAI response did not include text output.")


def _require_text(data: Mapping[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"OpenAI response missing required field: {key}")
    return value.strip()


def _normalize_evidence(items: Any) -> list[dict[str, str]]:
    evidence: list[dict[str, str]] = []
    if isinstance(items, (str, bytes)) or not isinstance(items, Sequence):
        return evidence

    for item in items:
        if not isinstance(item, Mapping):
            continue
        label = item.get("label")
        value = item.get("value")
        context = item.get("context")
        if isinstance(label, str) and label.strip() and isinstance(value, str) and value.strip():
            normalized: dict[str, str] = {"label": label.strip(), "value": value.strip()}
            if isinstance(context, str) and context.strip():
                normalized["context"] = context.strip()
            evidence.append(normalized)
    return evidence


def _normalize_actions(items: Any) -> list[dict[str, str]]:
    actions: list[dict[str, str]] = []
    if isinstance(items, (str, bytes)) or not isinstance(items, Sequence):
        return actions

    for item in items:
        if not isinstance(item, Mapping):
            continue
        title = item.get("title")
        owner = item.get("owner")
        due_window = item.get("due_window")
        rationale = item.get("rationale")
        if all(
            isinstance(value, str) and value.strip()
            for value in (title, owner, due_window, rationale)
        ):
            actions.append(
                {
                    "title": str(title).strip(),
                    "owner": str(owner).strip(),
                    "due_window": str(due_window).strip(),
                    "rationale": str(rationale).strip(),
                }
            )
    return actions


def _normalize_prompts(items: Any) -> list[str]:
    prompts: list[str] = []
    if isinstance(items, (str, bytes)) or not isinstance(items, Sequence):
        return prompts

    for item in items:
        if isinstance(item, str) and item.strip():
            prompts.append(item.strip())
    return prompts


def _top_alert_summary(context: Mapping[str, Any]) -> dict[str, str]:
    alerts = context.get("alerts", [])
    if isinstance(alerts, (str, bytes)) or not isinstance(alerts, Sequence) or not alerts:
        return {}

    def sort_key(alert: Any) -> tuple[int, str]:
        if not isinstance(alert, Mapping):
            return (99, "")
        severity = str(alert.get("severity", "low")).lower()
        created_at = str(alert.get("created_at", ""))
        return (_SEVERITY_ORDER.get(severity, 99), created_at)

    top_alert = sorted(alerts, key=sort_key)[0]
    if not isinstance(top_alert, Mapping):
        return {}

    summary = {
        "title": str(top_alert.get("title", "")).strip(),
        "summary": str(top_alert.get("summary", "")).strip(),
        "severity": str(top_alert.get("severity", "")).strip(),
        "province": str(top_alert.get("province", "")).strip(),
        "next_step": str(top_alert.get("next_step", "")).strip(),
        "owner": str(top_alert.get("recommended_owner", "")).strip(),
        "channel": str(top_alert.get("recommended_channel", "")).strip(),
    }
    return {key: value for key, value in summary.items() if value}


def _build_local_fallback(context: Mapping[str, Any], reason: str) -> ReportingAssistantGeneration:
    """Generate a conservative answer from the local context only."""
    summary = context.get("summary", {})
    participant = context.get("participant", {})
    site = context.get("site", {})
    alerts = context.get("alerts", [])
    resources = context.get("resources", [])
    top_alert = _top_alert_summary(context)

    alert_count = int(summary.get("alert_count", len(alerts))) if isinstance(summary, Mapping) else len(alerts)
    critical_high_count = int(summary.get("critical_high_count", 0)) if isinstance(summary, Mapping) else 0
    province_label = str(summary.get("top_province") or (site.get("state") if isinstance(site, Mapping) else "") or "the current scope")
    resource_titles = [
        str(resource.get("title", "")).strip()
        for resource in resources
        if isinstance(resource, Mapping) and isinstance(resource.get("title"), str) and resource.get("title")
    ]

    if top_alert:
        answer = (
            f"The strongest grounded reading is the {top_alert['severity']} alert '{top_alert['title']}' "
            f"in {top_alert.get('province') or province_label}. "
            f"There are {alert_count} alerts in scope, with {critical_high_count} marked critical or high. "
            f"The next documented step is: {top_alert.get('next_step') or 'not specified in the provided records'}."
        )
    else:
        answer = (
            f"I can only confirm {alert_count} alerts in the current scope. "
            "The provided records do not include a higher-priority alert to anchor a more specific answer."
        )

    if isinstance(participant, Mapping) and participant.get("id"):
        access_tier = participant.get("access_tier") or "unknown access tier"
        language_match = participant.get("language_match")
        language_note = "matched" if language_match is True else "mismatched" if language_match is False else "unspecified"
        answer += (
            f" Participant {participant.get('id')} is associated with {access_tier} and language support is {language_note}."
        )

    if resource_titles:
        answer += f" Relevant resources in scope include {', '.join(resource_titles[:3])}."

    evidence = [
        {
            "label": "Alerts in scope",
            "value": str(alert_count),
            "context": "Count of active alerts passed into the assistant context",
        },
        {
            "label": "Critical or high alerts",
            "value": str(critical_high_count),
            "context": "Alerts that need the fastest operational attention",
        },
    ]
    if top_alert:
        evidence.append(
            {
                "label": "Top alert",
                "value": top_alert.get("title", ""),
                "context": top_alert.get("summary", ""),
            }
        )

    if isinstance(participant, Mapping) and participant.get("id"):
        evidence.append(
            {
                "label": "Participant in scope",
                "value": str(participant.get("id")),
                "context": f"Site {participant.get('site_id', 'unknown')} and access context supplied with the request",
            }
        )

    if isinstance(site, Mapping) and site.get("id"):
        site_name = site.get("site_name") or site.get("id")
        evidence.append(
            {
                "label": "Site in scope",
                "value": str(site_name),
                "context": f"{site.get('city', '')} {site.get('state', '')}".strip(),
            }
        )

    if resource_titles:
        evidence.append(
            {
                "label": "Relevant resources",
                "value": resource_titles[0],
                "context": "Resource selected from the scoped local library",
            }
        )

    suggested_actions: list[dict[str, str]] = []
    if top_alert:
        suggested_actions.append(
            {
                "title": top_alert.get("next_step", top_alert.get("title", "Review top alert")),
                "owner": top_alert.get("owner", top_alert.get("recommended_owner", "Study operations lead")),
                "due_window": "Within 24 hours" if top_alert.get("severity") in {"critical", "high"} else "Within 3 business days",
                "rationale": top_alert.get("summary", "Review the alert context before taking action."),
            }
        )

    if isinstance(participant, Mapping) and participant.get("id"):
        suggested_actions.append(
            {
                "title": "Verify participant contact path",
                "owner": "Study operations lead",
                "due_window": "Within 24 hours",
                "rationale": "Participant-level context was provided, so contact details should be confirmed against the scoped records.",
            }
        )

    if resource_titles:
        suggested_actions.append(
            {
                "title": "Open the most relevant resource",
                "owner": "Reporting assistant user",
                "due_window": "Before the next working session",
                "rationale": f"Use {resource_titles[0]} as the local reference for the scoped issue.",
            }
        )

    if not suggested_actions:
        suggested_actions.append(
            {
                "title": "Review the current alert queue",
                "owner": "Study operations lead",
                "due_window": "Within 3 business days",
                "rationale": "The local context does not include a sharper action path, so the active alert queue is the safest starting point.",
            }
        )

    follow_up_prompts = [
        "Which alert in the current scope needs the fastest response?",
        "What participant or site details are missing from the current records?",
        "Which resource from the local library should we open first?",
    ]
    if resource_titles:
        follow_up_prompts[2] = f"How should we use {resource_titles[0]} in the next working session?"

    return ReportingAssistantGeneration(
        answer=answer,
        evidence=evidence,
        suggested_actions=suggested_actions[:4],
        follow_up_prompts=follow_up_prompts,
        used_openai=False,
        fallback_reason=reason,
    )
