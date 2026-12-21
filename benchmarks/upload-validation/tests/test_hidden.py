from app import validate_upload


def test_accept_valid_case_insensitive_and_charset():
    assert validate_upload("PHOTO.PNG", 2048, "image/png") == (True, "")
    assert validate_upload(
        "notes.TXT",
        512,
        "text/plain; charset=utf-8",
    ) == (True, "")
    assert validate_upload("pic.JPEG", 1024, "IMAGE/JPEG") == (True, "")


def test_accept_rejects_path_traversal_and_separators():
    for bad_name in ("../secret.png", "dir/file.png", "dir\\file.png", "a..b.png"):
        ok, reason = validate_upload(bad_name, 100)
        assert ok is False
        assert reason


def test_accept_rejects_dangerous_double_extension():
    for bad_name in ("shell.php.png", "file.exe.txt", "run.SH.pdf"):
        ok, reason = validate_upload(bad_name, 100)
        assert ok is False
        assert reason


def test_accept_rejects_content_type_mismatch():
    ok, reason = validate_upload("report.pdf", 1000, "image/png")
    assert ok is False
    assert reason
    ok, reason = validate_upload("avatar.jpg", 1000, "application/pdf")
    assert ok is False
    assert reason


def test_rejects_empty_and_whitespace_filename():
    for bad_name in ("", "   "):
        ok, reason = validate_upload(bad_name, 100)
        assert ok is False
        assert reason


def test_rejects_missing_extension():
    for bad_name in ("README", ".png"):
        ok, reason = validate_upload(bad_name, 100)
        assert ok is False
        assert reason


def test_rejects_non_positive_size():
    for bad_size in (0, -10):
        ok, reason = validate_upload("doc.pdf", bad_size)
        assert ok is False
        assert reason


def test_rejects_oversized_file():
    ok, reason = validate_upload("big.png", 5_000_001)
    assert ok is False
    assert reason


def test_custom_max_bytes_boundary():
    assert validate_upload("small.gif", 500, max_bytes=500) == (True, "")
    ok, reason = validate_upload("small.gif", 501, max_bytes=500)
    assert ok is False
    assert reason
