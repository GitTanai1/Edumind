from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.database import engine
from db import models
from api.routes import auth, documents, qa

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="EduMind API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(qa.router)

@app.get("/")
def root():
    return {"message": "EduMind API is running"}