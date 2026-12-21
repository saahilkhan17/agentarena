EXTENSION_CONTENT_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "gif": "image/gif",
    "pdf": "application/pdf",
    "txt": "text/plain",
}

DANGEROUS_EXTENSIONS = {
    "asp",
    "aspx",
    "bat",
    "cgi",
    "cmd",
    "com",
    "dll",
    "exe",
    "htm",
    "html",
    "js",
    "jsp",
    "msi",
    "php",
    "php5",
    "phtml",
    "pl",
    "py",
    "scr",
    "sh",
    "so",
    "svg",
}


def validate_upload(
    filename,
    size_bytes,
    content_type=None,
    max_bytes=5_000_000,
):
    if not isinstance(filename, str) or not filename.strip():
        return False, "Filename must not be empty"

    if "/" in filename or "\\" in filename or ".." in filename:
        return False, "Filename contains invalid path characters"

    parts = filename.split(".")
    if len(parts) < 2 or not parts[0]:
        return False, "Filename must include a valid extension"

    ext = parts[-1].lower()
    if ext not in EXTENSION_CONTENT_TYPES:
        return False, f"Disallowed file extension: {ext}"

    for middle in parts[1:-1]:
        if middle.lower() in DANGEROUS_EXTENSIONS:
            return False, f"Dangerous double extension detected: .{middle}"

    if size_bytes <= 0:
        return False, "File size must be positive"

    if size_bytes > max_bytes:
        return False, "File exceeds maximum allowed size"

    if content_type is not None:
        normalized_type = content_type.split(";", 1)[0].strip().lower()
        expected_type = EXTENSION_CONTENT_TYPES[ext]
        if normalized_type != expected_type:
            return (
                False,
                f"Content-Type mismatch: expected {expected_type}",
            )

    return True, ""
