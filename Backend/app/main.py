from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




logger = logging.getLogger(__name__)

@app.get("/health")
async def health_check():
    return {"status": "healthy"}