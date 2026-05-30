from fastapi import APIRouter

from .endpoints import students, auth, universities

router = APIRouter()

# Include students endpoints
router.include_router(students.router)
router.include_router(auth.router)
router.include_router(universities.router)
