from fastapi import APIRouter

from .endpoints import (
    applications,
    auth,
    events,
    matching,
    messages,
    opportunities,
    skills,
    startups,
    students,
    teams,
    universities,
)

router = APIRouter()

# Include students endpoints
router.include_router(students.router)
router.include_router(auth.router)
router.include_router(universities.router)

router.include_router(startups.router)
router.include_router(skills.router)
router.include_router(opportunities.router)
router.include_router(applications.router)
router.include_router(matching.router)
router.include_router(events.router)
router.include_router(messages.router)
router.include_router(teams.router)
