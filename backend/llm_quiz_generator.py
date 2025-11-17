# llm_quiz_generator.py

import os
import json
from dotenv import load_dotenv
from typing import Dict, Any

load_dotenv()

# Modern LangChain imports
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel
from typing import List, Dict


# ---------------------------
# Pydantic Schemas
# ---------------------------

class QuestionSchema(BaseModel):
    question: str
    options: List[str]
    answer: str
    explanation: str
    difficulty: str


class QuizSchema(BaseModel):
    summary: str
    key_entities: Dict
    sections: List[str]
    quiz: List[QuestionSchema]
    related_topics: List[str]


# parser
pydantic_parser = PydanticOutputParser(pydantic_object=QuizSchema)


# ---------------------------
# Prompt builder
# ---------------------------

def build_prompt(article_text: str) -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        (
            "system",
            "You read Wikipedia article text and produce structured JSON following the required schema."
        ),
        (
            "human",
            """
Read the following article text and extract structured information.

ARTICLE TEXT:
\"\"\"{article_text}\"\"\"


REQUIREMENTS:
- Output **valid JSON only**
- Must follow this schema exactly:
  summary: string
  key_entities: {people:[], organizations:[], locations:[]}
  sections: list of section titles
  quiz: list of 5-10 items, each containing:
      question, options(4), answer, explanation(1 sentence), difficulty(easy|medium|hard)
  related_topics: list of 3-6 topics

FORMAT INSTRUCTIONS:
{format_instructions}

Return only JSON, nothing else.
            """
        )
    ])


# ---------------------------
# Main function
# ---------------------------

def generate_quiz_from_text(article_text: str) -> Dict[str, Any]:

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing in .env file")

    llm = ChatGoogleGenerativeAI(
        model="gemini-1.5-mini",
        api_key=api_key,
        temperature=0.2
    )

    prompt = build_prompt(article_text)

    # LCEL pipeline
    chain = prompt | llm | pydantic_parser

    # Run
    result: QuizSchema = chain.invoke({
        "article_text": article_text[:5000],
        "format_instructions": pydantic_parser.get_format_instructions()
    })

    return result.dict()
