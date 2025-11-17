# models.py
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from database import Base
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class Quiz(Base):
    __tablename__ = "quizzes"
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, index=True)
    title = Column(String)
    date_generated = Column(DateTime(timezone=True), server_default=func.now())
    scraped_content = Column(Text, nullable=True)
    full_quiz_data = Column(Text, nullable=False)  # JSON string

# ----- Pydantic models for API responses -----
class QuestionOut(BaseModel):
    question: str
    options: List[str]
    answer: str
    explanation: str
    difficulty: str

class QuizOut(BaseModel):
    id: Optional[int]
    url: str
    title: str
    summary: Optional[str]
    key_entities: Optional[Dict[str, List[str]]]
    sections: Optional[List[str]]
    quiz: List[QuestionOut]
    related_topics: Optional[List[str]]
