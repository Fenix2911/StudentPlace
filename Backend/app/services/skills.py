from collections.abc import Iterable

from sqlmodel import Session, col, select

from app.models import Skill


def get_or_create_skills(session: Session, names: Iterable[str]) -> list[Skill]:
    """Match names to skills case-insensitively, creating the ones that are new."""
    names_by_key: dict[str, str] = {}
    for name in names:
        names_by_key.setdefault(name.lower(), name)
    skills = {
        skill.key: skill
        for skill in session.exec(select(Skill).where(col(Skill.key).in_(names_by_key)))
    }
    for key, name in names_by_key.items():
        if key not in skills:
            skills[key] = Skill(key=key, name=name)
    return list(skills.values())
