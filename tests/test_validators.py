from app.validators import validate


def test_valid():
    assert validate({"object_id": "post1", "author": "Ілля", "text": "Привіт"}) == {}


def test_empty_fields():
    assert set(validate({"object_id": "post1", "author": "", "text": ""})) == {"author", "text"}


def test_text_too_long():
    assert "text" in validate({"object_id": "p", "author": "Ілля", "text": "а" * 1001})


def test_bad_object_id():
    assert "object_id" in validate({"object_id": "x y!", "author": "Ілля", "text": "ок"})
