from bson import ObjectId


def serialize_doc(document: dict | None) -> dict | None:
    if not document:
        return None
    serialized = {**document}
    if "_id" in serialized:
        serialized["id"] = str(serialized.pop("_id"))
    return serialized


def serialize_docs(documents: list[dict]) -> list[dict]:
    return [doc for doc in (serialize_doc(item) for item in documents) if doc is not None]


def to_object_id(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise ValueError("Invalid ObjectId")
    return ObjectId(value)
