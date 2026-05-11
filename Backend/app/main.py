from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
import logging
from app.api.v1.api import router as api_v1_router
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



app.include_router(api_v1_router, prefix="/api/v1")

logger = logging.getLogger(__name__)
@app.get("/health")
async def health_check():
    return {"status": "healthy"}