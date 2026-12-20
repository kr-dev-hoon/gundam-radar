import re


def note_of(name: str):
    """상품명 속 '[12월입고예정]', '[8월입고완료]' 같은 입고 태그를 뽑는다."""
    m = re.search(r"\[([^\]]*(?:입고|발매|재판)[^\]]*)\]", name or "")
    return m.group(1) if m else None


def status_from_note(note, default="available"):
    if not note:
        return default
    if "예정" in note:
        return "reserve"
    return default
