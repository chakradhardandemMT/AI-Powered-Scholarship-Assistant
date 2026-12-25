"""Unit tests for ScholarshipService search, combinable filters, and details."""

from __future__ import annotations

import pytest

from src.database.repository import ScholarshipRepository
from src.models.enums import ProviderType
from src.models.scholarship import ScholarshipFilter
from src.services.scholarship_service import ScholarshipService
from src.utils.exceptions import NotFoundError


def test_list_active_vs_all_scholarships(repo: ScholarshipRepository) -> None:
    svc = ScholarshipService(repo)
    active = svc.list_scholarships(ScholarshipFilter(active_only=True))
    all_items = svc.list_scholarships(ScholarshipFilter(active_only=False))
    assert len(all_items) > len(active)
    assert all(item.is_active for item in active)


def test_search_by_name_case_insensitive(repo: ScholarshipRepository) -> None:
    svc = ScholarshipService(repo)
    matches = svc.list_scholarships(ScholarshipFilter(query="apex foundation", active_only=True))
    assert len(matches) == 1
    assert matches[0].scholarship_id == "SYN-PRIV-001"


def test_filter_by_state_includes_pan_india(repo: ScholarshipRepository) -> None:
    svc = ScholarshipService(repo)
    mh = svc.list_scholarships(ScholarshipFilter(state="Maharashtra", active_only=True))
    ids = {item.scholarship_id for item in mh}
    assert "SYN-STAT-001" in ids  # Maharashtra-specific
    assert "SYN-CENT-001" in ids  # ALL / Pan-India
    assert "SYN-STAT-002" not in ids  # Karnataka-specific


def test_combined_filters(repo: ScholarshipRepository) -> None:
    svc = ScholarshipService(repo)
    results = svc.list_scholarships(
        ScholarshipFilter(
            provider_type=ProviderType.STATE_GOVERNMENT,
            state="Karnataka",
            education_level="Postgraduate",
            active_only=True,
        )
    )
    assert [r.scholarship_id for r in results] == ["SYN-STAT-002"]


def test_filter_options_and_detail(repo: ScholarshipRepository) -> None:
    svc = ScholarshipService(repo)
    opts = svc.get_filter_options()
    assert ProviderType.CENTRAL_GOVERNMENT in opts.provider_types
    assert ProviderType.STATE_GOVERNMENT in opts.provider_types
    assert ProviderType.PRIVATE in opts.provider_types
    assert "Maharashtra" in opts.states

    detail = svc.get_scholarship_detail("SYN-PRIV-002")
    assert detail.start_date is None
    assert detail.closing_date is None
    assert detail.amount_benefits is None

    with pytest.raises(NotFoundError):
        svc.get_scholarship_detail("UNKNOWN-ID")
