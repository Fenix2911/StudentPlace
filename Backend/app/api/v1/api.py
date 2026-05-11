from fastapi import APIRouter

from .endpoints import students

router = APIRouter()

# Include students endpoints
router.include_router(students.router)