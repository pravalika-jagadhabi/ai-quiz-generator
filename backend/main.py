# main.py
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from database import SessionLocal, engine
from models import Base, QuizOut, Quiz
from scraper import scrape_wikipedia
from llm_quiz_generator import generate_quiz_from_text
import json
from sqlalchemy.orm import Session

# Create DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Wiki Quiz Generator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # lock down in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class GenerateRequest(BaseModel):
    url: str

@app.post("/generate_quiz")
def generate_quiz(req: GenerateRequest, db: Session = Depends(get_db)):
    try:
        scraped = scrape_wikipedia(req.url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Scraping failed: {str(e)}")

    # Call LLM to generate quiz
    try:
        llm_output = generate_quiz_from_text(scraped["clean_text"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM generation failed: {str(e)}")

    # Save to DB
    record = Quiz(
        url=req.url,
        title=scraped.get("title") or "",
        scraped_content=scraped.get("clean_text"),
        full_quiz_data=json.dumps(llm_output, ensure_ascii=False)
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    # Return full JSON (include id)
    out = llm_output
    out["id"] = record.id
    out["url"] = record.url
    out["title"] = record.title
    return out

@app.get("/history")
def history(db: Session = Depends(get_db)):
    items = db.query(Quiz).order_by(Quiz.date_generated.desc()).all()
    return [
        {
            "id": q.id,
            "url": q.url,
            "title": q.title,
            "date_generated": q.date_generated.isoformat()
        } for q in items
    ]

@app.get("/quiz/{quiz_id}")
def get_quiz(quiz_id: int, db: Session = Depends(get_db)):
    q = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found")
    try:
        data = json.loads(q.full_quiz_data)
    except Exception:
        data = {"raw": q.full_quiz_data}
    data["id"] = q.id
    data["url"] = q.url
    data["title"] = q.title
    return data 
