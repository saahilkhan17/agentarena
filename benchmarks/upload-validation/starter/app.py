import os

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "pdf", "txt"}


def validate_upload(
    filename,
    size_bytes,
    content_type=None,
    max_bytes=5_000_000,
):
    _, ext = os.path.splitext(filename)
    ext = ext.lstrip(".").lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, "Disallowed file extension"
    return True, ""
