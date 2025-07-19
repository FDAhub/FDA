from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Literal, List
import json
import openai
import os
from pathlib import Path

app = FastAPI()

origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

openai.api_key = os.getenv(
    "OPENAI_API_KEY"
)  # You can load this from .env for local use

# Path to store feedback submissions
FEEDBACK_FILE = Path("data/feedback.json")
FEEDBACK_FILE.parent.mkdir(exist_ok=True)


class ChatRequest(BaseModel):
    language: Literal["en", "pt", "rw", "oj", "oh"]
    service: Literal["Customer Service", "Student Loan Help", "Agri-Advisory"]
    userInfo: dict
    message: str


class Feedback(BaseModel):
    name: str
    email: str
    rating: int
    comment: str


def read_feedback() -> List[dict]:
    if FEEDBACK_FILE.exists():
        with FEEDBACK_FILE.open("r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []


def write_feedback(entries: List[dict]):
    with FEEDBACK_FILE.open("w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


@app.get("/")
async def serve_form():
    return FileResponse("templates/feedback.html")


@app.post("/feedback")
async def submit_feedback(entry: Feedback):
    data = read_feedback()
    data.append(entry.dict())
    write_feedback(data)
    return JSONResponse({"message": "Feedback received"})


@app.get("/feedback")
async def list_feedback():
    return read_feedback()


@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    prompt = generate_prompt(req.service, req.language, req.message)

    try:
        completion = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]},
            ],
        )
        reply = completion.choices[0].message["content"]
        return {"reply": reply.strip()}

    except Exception as e:
        return {"reply": f"⚠️ Sorry, something went wrong: {str(e)}"}


def generate_prompt(service, language, message):
    intro = {
        "en": {
            "Customer Service": "You are a helpful customer service assistant.",
            "Student Loan Help": "You are a student loan advisor for university students in Namibia.",
            "Agri-Advisory": "You are an agriculture advisor helping farmers in Namibia.",
        },
        "pt": {
            "Customer Service": "Você é um assistente de atendimento ao cliente prestativo.",
            "Student Loan Help": "Você é um conselheiro de empréstimos estudantis para alunos na Namíbia.",
            "Agri-Advisory": "Você é um conselheiro agrícola que ajuda agricultores na Namíbia.",
        },
        "rw": {
            "Customer Service": "Ove omuhepe wokukara ma service yovantu mu Rukwangali.",
            "Student Loan Help": "Ove omutati wokupumbwa yovanyasha va University mu Rukwangali.",
            "Agri-Advisory": "Ove omutati wokulima moRukwangali, kutala kuvafuma.",
        },
        "oj": {
            "Customer Service": "Ove taamboka yaantu yaandjimbo yomatjangwa.",
            "Student Loan Help": "Ove omulongi woma student loans kombinga yoma University.",
            "Agri-Advisory": "Ove omutati woshilima oshitopolwa shOshiwambo.",
        },
        "oh": {
            "Customer Service": "Ove okambukiro kokugambura yama service moOtjiherero.",
            "Student Loan Help": "Ove omutati wokupitira oma student loans moOtjiherero.",
            "Agri-Advisory": "Ove omutati woshilima otjiherero mu Namibia.",
        },
    }

    base = intro.get(language, intro["en"]).get(
        service, intro["en"]["Customer Service"]
    )
    return {"system": base, "user": message}
