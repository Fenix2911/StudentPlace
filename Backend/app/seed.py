"""Fill an empty database with demo data: `uv run python -m app.seed`.

Never run this on a public site: every demo account has the same known password.
"""

import datetime

from sqlmodel import Session, select

from app import models
from app.core.security import hash_password
from app.db.session import engine
from app.services.skills import get_or_create_skills

PASSWORD = "demo-password"

STARTUPS = [
    {
        "name": "Lumen Labs",
        "email": "team@lumenlabs.io",
        "is_verified": True,
        "tagline": "Smart lighting that pays for itself",
        "description": "We cut the energy use of office buildings with sensors and "
        "a control system that learns how people use each room.",
        "industry": "Energy",
        "location": "Warsaw",
        "website": "https://lumenlabs.example.com",
    },
    {
        "name": "Pantry",
        "email": "hello@pantry.app",
        "is_verified": True,
        "tagline": "Less food in the bin",
        "description": "Pantry helps small grocers sell food before it expires.",
        "industry": "Food",
        "location": "Krakow",
    },
    {
        "name": "Mossworks",
        "email": "crew@mossworks.io",
        "tagline": "Living walls for loud streets",
        "description": "We design moss panels that absorb noise and dust.",
        "industry": "Climate",
        "location": "Gdansk",
    },
]

# (startup, title, type, skills, extra fields)
OPPORTUNITIES = [
    (
        "Lumen Labs",
        "Embedded software intern",
        "internship",
        ["C", "Python", "Electronics"],
        {"location": "Warsaw", "compensation": "35 PLN/h"},
    ),
    (
        "Lumen Labs",
        "Data analyst, part-time",
        "part_time",
        ["Python", "SQL"],
        {"is_remote": True, "compensation": "45 PLN/h"},
    ),
    (
        "Pantry",
        "Frontend developer",
        "part_time",
        ["React", "TypeScript"],
        {"location": "Krakow", "is_remote": True, "compensation": "50 PLN/h"},
    ),
    (
        "Pantry",
        "Thesis project: predicting demand",
        "project",
        ["Python", "Statistics"],
        {"is_remote": True},
    ),
    (
        "Mossworks",
        "Technical co-founder",
        "cofounder",
        ["Biology", "Product design"],
        {"location": "Gdansk", "compensation": "Equity"},
    ),
]

STUDENTS = [
    ("Anna", "Nowak", "Computer Science", ["Python", "SQL", "React"], True),
    ("Piotr", "Lis", "Electronics", ["C", "Electronics"], True),
    ("Ola", "Zielinska", "Biotechnology", ["Biology", "Statistics"], False),
]


def seed(session: Session) -> bool:
    """Add the demo data. Returns False, changing nothing, if it is already there."""
    if session.exec(
        select(models.University).where(models.University.code == "DEMO")
    ).first():
        return False

    university = models.University(
        name="Demo University", code="DEMO", domain="demo.edu"
    )
    session.add(university)
    hashed_password = hash_password(PASSWORD)

    startups = {
        fields["name"]: models.Startup(**fields, hashed_password=hashed_password)
        for fields in STARTUPS
    }
    session.add_all(startups.values())
    session.flush()

    opportunities = {}
    for startup, title, type_, skills, extra in OPPORTUNITIES:
        opportunity = models.Opportunity(
            startup_id=startups[startup].id,
            title=title,
            type=models.OpportunityType(type_),
            description=f"Join {startup} and work directly with the founders. "
            "You will own a real part of the product from your first week.",
            **extra,
        )
        opportunity.skills = get_or_create_skills(session, skills)
        session.add(opportunity)
        session.flush()
        opportunities[title] = opportunity

    students = {}
    for first_name, last_name, field_of_study, skills, is_discoverable in STUDENTS:
        student = models.Student(
            first_name=first_name,
            last_name=last_name,
            email=f"{first_name.lower()}@demo.edu",
            hashed_password=hashed_password,
            university_id=university.id,
            field_of_study=field_of_study,
            is_discoverable=is_discoverable,
        )
        student.skills = get_or_create_skills(session, skills)
        session.add(student)
        session.flush()
        students[first_name] = student

    application = models.Application(
        student_id=students["Anna"].id,
        opportunity_id=opportunities["Frontend developer"].id,
        cover_letter="I built my student club's website in React and would love to "
        "work on something people use every day.",
    )
    session.add(application)
    session.flush()
    session.add(
        models.Message(
            application_id=application.id,
            sender=models.Role.startup,
            body="Hi Anna, thanks for applying! Do you have time for a call this week?",
        )
    )

    tomorrow = models.utc_now().replace(
        hour=17, minute=0, second=0, microsecond=0
    ) + datetime.timedelta(days=1)
    for startup, name, days, capacity in [
        ("Lumen Labs", "Sensor hack night", 6, 20),
        ("Pantry", "How we got our first 100 shops", 13, None),
    ]:
        start_time = tomorrow + datetime.timedelta(days=days)
        event = models.Event(
            startup_id=startups[startup].id,
            name=name,
            description="Meet the team, see what we are building and ask anything.",
            start_time=start_time,
            end_time=start_time + datetime.timedelta(hours=2),
            location=startups[startup].location,
            capacity=capacity,
        )
        event.attendees = [students["Piotr"]]
        session.add(event)

    team = models.Team(
        owner_id=students["Ola"].id,
        name="Greenhouse sensors",
        description="Affordable monitoring for small greenhouses. We have the biology "
        "covered and need someone who can solder and code.",
    )
    team.wanted_skills = get_or_create_skills(session, ["Electronics", "Python"])
    team.members = [
        models.TeamMember(
            student_id=students["Ola"].id, status=models.MemberStatus.member
        )
    ]
    session.add(team)
    session.commit()
    return True


if __name__ == "__main__":
    with Session(engine) as db_session:
        if seed(db_session):
            print(f"Demo data added. Every password is: {PASSWORD}")
            print("Student: anna@demo.edu   Startup: hello@pantry.app")
        else:
            print("Demo data is already there, nothing changed.")
