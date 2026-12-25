"""Safe JSON parsing and Pydantic v2 validation for Ollama responses."""

from __future__ import annotations

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from src.models.ai import (
    AIAssistantResponse,
    AIDocumentAnalysisResponse,
    AIExplanationResponse,
)
from src.models.enums import DocumentType
from src.utils.exceptions import AIResponseError

ModelT = TypeVar("ModelT", bound=BaseModel)

_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)


def _extract_json_object(raw_text: str) -> dict:
    text = (raw_text or "").strip()
    if not text:
        raise AIResponseError("AI returned an empty response.")

    # Attempt direct JSON parse first.
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Fallback: extract from markdown code fence or outer braces.
    fenced = _CODE_FENCE_RE.search(text)
    if fenced:
        try:
            parsed = json.loads(fenced.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    raise AIResponseError(
        user_message="The AI response could not be parsed into a valid structured format. Please retry.",
        detail="Failed to extract JSON object from Ollama response.",
    )


def _parse_model(raw_text: str, model_cls: type[ModelT]) -> ModelT:
    payload = _extract_json_object(raw_text)
    try:
        return model_cls.model_validate(payload)
    except ValidationError as exc:
        raise AIResponseError(
            user_message="The AI response did not match the expected structure. Please retry.",
            detail=f"Pydantic validation error for {model_cls.__name__}: {exc}",
        ) from exc


def parse_explanation_response(raw_text: str) -> AIExplanationResponse:
    return _parse_model(raw_text, AIExplanationResponse)


def parse_document_analysis_response(raw_text: str) -> AIDocumentAnalysisResponse:
    payload = _extract_json_object(raw_text)
    # Normalize unknown suggested_doc_type values gracefully to UNKNOWN.
    raw_doc_type = str(payload.get("suggested_doc_type", "unknown")).strip().lower()
    valid_values = {dt.value for dt in DocumentType}
    if raw_doc_type not in valid_values:
        payload["suggested_doc_type"] = DocumentType.UNKNOWN.value
    else:
        payload["suggested_doc_type"] = raw_doc_type
    # Ensure extracted_details values are strings.
    details = payload.get("extracted_details")
    if isinstance(details, dict):
        payload["extracted_details"] = {str(k): str(v) for k, v in details.items() if v is not None}
    else:
        payload["extracted_details"] = {}
    try:
        return AIDocumentAnalysisResponse.model_validate(payload)
    except ValidationError as exc:
        raise AIResponseError(
            user_message="The AI document analysis response was invalid.",
            detail=str(exc),
        ) from exc


def parse_assistant_response(raw_text: str) -> AIAssistantResponse:
    return _parse_model(raw_text, AIAssistantResponse)
