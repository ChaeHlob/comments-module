import re

OBJECT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def validate_object_id(object_id):
    if not isinstance(object_id, str) or not OBJECT_ID_RE.match(object_id.strip()):
        return None, "object_id має містити 1–64 символи (латиниця, цифри, _, -)"
    return object_id.strip(), None


def validate(data):
    errors = {}
    if not hasattr(data, "get"):
        return {"body": "Некоректні дані"}

    _, oid_err = validate_object_id(data.get("object_id", ""))
    if oid_err:
        errors["object_id"] = oid_err

    author = data.get("author")
    if not isinstance(author, str) or not (1 <= len(author.strip()) <= 50):
        errors["author"] = "Ім'я має містити від 1 до 50 символів"

    text = data.get("text")
    if not isinstance(text, str) or not (1 <= len(text.strip()) <= 1000):
        errors["text"] = "Коментар має містити від 1 до 1000 символів"

    return errors
