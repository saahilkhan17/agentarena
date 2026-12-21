import re
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
def validate_user(data):
    errors = {}
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errors["name"] = "name is required"
    email = data.get("email")
    if not isinstance(email, str) or not _EMAIL.match(email):
        errors["email"] = "email is invalid"
    if "age" in data and data["age"] is not None:
        age = data["age"]
        if isinstance(age, bool) or not isinstance(age, int) or not (0 <= age <= 150):
            errors["age"] = "age must be an integer 0-150"
    return errors
