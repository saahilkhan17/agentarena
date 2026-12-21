from app import validate_user
def test_age_boundary_ok():
    assert validate_user({"name": "A", "email": "a@b.co", "age": 0}) == {}
    assert validate_user({"name": "A", "email": "a@b.co", "age": 150}) == {}
