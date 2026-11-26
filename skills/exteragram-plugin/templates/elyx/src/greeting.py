from elyx import strings


def build_greeting(name: str) -> str:
    name = (name or "").strip()
    if not name:
        return strings("usage")
    return strings("greeting", name=name)
