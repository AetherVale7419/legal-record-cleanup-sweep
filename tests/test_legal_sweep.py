from datetime import datetime, timezone

from legal_sweep import SweepRequest, select_cleanup_candidates


def test_sweep_selects_only_stale_completed_workflows() -> None:
    request = SweepRequest.model_validate(
        {
            "as_of": "2026-08-15T00:00:00Z",
            "retention_days": 90,
            "records": [
                {
                    "record_id": "matter-17",
                    "kind": "matter_intake",
                    "updated_at": "2026-04-01T00:00:00Z",
                    "workflow_complete": True,
                },
                {
                    "record_id": "delivery-8",
                    "kind": "signed_document_delivery",
                    "updated_at": "2026-04-02T00:00:00Z",
                    "workflow_complete": False,
                },
                {
                    "record_id": "deadline-4",
                    "kind": "deadline_follow_up",
                    "updated_at": "2026-08-01T00:00:00Z",
                    "workflow_complete": True,
                },
            ],
        }
    )

    result = select_cleanup_candidates(request)

    assert result.scanned == 3
    assert [item.record_id for item in result.candidates] == ["matter-17"]
    assert result.candidates[0].kind == "matter_intake"
    assert request.as_of == datetime(2026, 8, 15, tzinfo=timezone.utc)
