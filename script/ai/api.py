"""HTTP door to the chat loop, so the Next.js UI can reach it.

Run from the project root: uvicorn ai.api:app --port 8000
"""
import logging
import os
import re
import secrets

from fastapi import FastAPI, Header, HTTPException
from google import genai
from pydantic import BaseModel, Field

from ai.chat import ask  # importing chat also loads config into os.environ

app = FastAPI(title="Professor Moo API")
client = genai.Client()


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    previous_id: str | None = None  # Gemini's memory of the conversation


class ChatResponse(BaseModel):
    answer: str
    previous_id: str | None
    title: str | None = None  # current topic, shown in the chat history


# the "TITLE: ..." line that the system instruction asks for, at the end of the answer
TITLE_LINE = re.compile(r"\n?[*_ ]*TITLE:[*_ ]*(.*?)[*_ ]*\s*$")


def split_title(answer: str) -> tuple[str, str | None]:
    match = TITLE_LINE.search(answer)
    if not match:
        return answer, None
    return answer[: match.start()].rstrip(), match.group(1)[:60] or None


@app.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest, x_api_key: str = Header(default="")):
    # set DEMO_API_KEY before opening this API to the internet; empty = local use only
    expected = os.environ.get("DEMO_API_KEY", "")
    if expected and not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="wrong API key")

    try:
        answer, previous_id = ask(client, body.question, body.previous_id)
    except Exception:
        logging.exception("chat failed")
        raise HTTPException(status_code=502, detail="chat failed, check the API terminal")

    answer, title = split_title(answer)
    return ChatResponse(answer=answer, previous_id=previous_id, title=title)
