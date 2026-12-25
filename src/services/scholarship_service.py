"""Application service for browsing, searching, filtering, and viewing scholarships."""

from __future__ import annotations

from src.database.repository import ScholarshipRepository
from src.models.scholarship import (
    FilterOptions,
    ScholarshipDetail,
    ScholarshipFilter,
    ScholarshipSummary,
)


class ScholarshipService:
    """Orchestrates scholarship catalogue queries without LLM involvement."""

    def __init__(self, repository: ScholarshipRepository) -> None:
        self.repository = repository

    def list_scholarships(self, filters: ScholarshipFilter | None = None) -> list[ScholarshipSummary]:
        return self.repository.list_scholarships(filters)

    def get_scholarship_detail(self, scholarship_id: str) -> ScholarshipDetail:
        return self.repository.get_scholarship_detail(scholarship_id)

    def get_filter_options(self) -> FilterOptions:
        return self.repository.get_filter_options()
