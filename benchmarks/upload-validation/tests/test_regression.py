from app import validate_upload


def test_valid_png_upload():
    assert validate_upload("photo.png", 1024) == (True, "")


def test_disallowed_extension():
    ok, reason = validate_upload("malware.exe", 1024)
    assert ok is False
    assert reason
