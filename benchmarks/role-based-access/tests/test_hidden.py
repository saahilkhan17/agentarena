from app import can_access
def test_accept_admin_everything():
    assert can_access("admin", "documents", "delete")
    assert can_access("admin", "reports", "write")
def test_accept_editor_matrix():
    assert can_access("editor", "documents", "write")
    assert can_access("editor", "reports", "read")
    assert not can_access("editor", "reports", "write")
    assert not can_access("editor", "documents", "delete")
def test_accept_viewer_read_only():
    assert can_access("viewer", "documents", "read")
    assert not can_access("viewer", "documents", "write")
def test_unknown_role_denied():
    assert not can_access("root", "documents", "read")
def test_unknown_resource_action_denied():
    assert not can_access("viewer", "billing", "read")
    assert not can_access("editor", "documents", "purge")
