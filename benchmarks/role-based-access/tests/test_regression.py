from app import can_access
def test_viewer_reports_read():
    assert can_access("viewer", "reports", "read") is True
