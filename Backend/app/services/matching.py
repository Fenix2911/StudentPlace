"""Rank opportunities and students by the skills they have in common."""

from sqlmodel import Session, col, func, select

from app.models import (
    Application,
    Opportunity,
    OpportunityMatch,
    OpportunityPublic,
    OpportunitySkillLink,
    Skill,
    Startup,
    Student,
    StudentMatch,
    StudentPublic,
    StudentSkillLink,
)
from app.services.opportunities import open_opportunities
from app.services.students import visible_students


def shared_skill_names(student: Student, opportunity: Opportunity) -> list[str]:
    student_keys = {skill.key for skill in student.skills}
    shared: list[Skill] = [s for s in opportunity.skills if s.key in student_keys]
    return [skill.name for skill in shared]


def recommend_opportunities(
    session: Session, student: Student, skip: int, limit: int
) -> list[OpportunityMatch]:
    """Best covered first: 2 of 2 needed skills beats 3 of 6."""
    matched = (
        select(OpportunitySkillLink.opportunity_id, func.count().label("count"))
        .join(
            StudentSkillLink,
            col(StudentSkillLink.skill_id) == OpportunitySkillLink.skill_id,
        )
        .where(StudentSkillLink.student_id == student.id)
        .group_by(OpportunitySkillLink.opportunity_id)
        .subquery()
    )
    needed = (
        select(OpportunitySkillLink.opportunity_id, func.count().label("count"))
        .group_by(OpportunitySkillLink.opportunity_id)
        .subquery()
    )
    applied = select(Application.opportunity_id).where(
        Application.student_id == student.id
    )
    opportunities = session.exec(
        open_opportunities()
        .join(matched, matched.c.opportunity_id == Opportunity.id)
        .join(needed, needed.c.opportunity_id == Opportunity.id)
        .where(col(Opportunity.id).not_in(applied))
        .order_by(
            (matched.c.count * 1.0 / needed.c.count).desc(),
            matched.c.count.desc(),
            col(Opportunity.created_at).desc(),
            Opportunity.id,
        )
        .offset(skip)
        .limit(limit)
    ).all()
    return [
        OpportunityMatch(
            opportunity=OpportunityPublic.model_validate(opportunity),
            matched_skills=shared_skill_names(student, opportunity),
        )
        for opportunity in opportunities
    ]


def suggest_students(
    session: Session, startup: Startup, opportunity: Opportunity, skip: int, limit: int
) -> list[StudentMatch]:
    matched = (
        select(StudentSkillLink.student_id, func.count().label("count"))
        .join(
            OpportunitySkillLink,
            col(OpportunitySkillLink.skill_id) == StudentSkillLink.skill_id,
        )
        .where(OpportunitySkillLink.opportunity_id == opportunity.id)
        .group_by(StudentSkillLink.student_id)
        .subquery()
    )
    applicants = select(Application.student_id).where(
        Application.opportunity_id == opportunity.id
    )
    students = session.exec(
        visible_students(startup)
        .join(matched, matched.c.student_id == Student.id)
        .where(col(Student.id).not_in(applicants))
        .order_by(matched.c.count.desc(), Student.last_name, Student.id)
        .offset(skip)
        .limit(limit)
    ).all()
    return [
        StudentMatch(
            student=StudentPublic.model_validate(student),
            matched_skills=shared_skill_names(student, opportunity),
        )
        for student in students
    ]
