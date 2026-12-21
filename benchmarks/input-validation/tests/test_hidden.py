from app import validate_user
def test_accept_valid_payload():
    assert validate_user({"name": "Ada", "email": "ada@x.dev", "age": 30}) == {}
def test_accept_each_bad_field_reported():
    errors = validate_user({"name": " ", "email": "nope", "age": 999})
    assert set(errors) == {"name", "email", "age"}
def test_missing_name_and_email():
    errors = validate_user({})
    assert "name" in errors and "email" in errors
def test_age_optional():
    assert validate_user({"name": "Ada", "email": "a@b.co"}) == {}
def test_age_string_rejected():
    assert "age" in validate_user({"name": "Ada", "email": "a@b.co", "age": "30"})
def test_negative_age_rejected():
    assert "age" in validate_user({"name": "Ada", "email": "a@b.co", "age": -1})
