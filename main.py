from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal
import openai
import os

app = FastAPI()

origins = [
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

openai.api_key = os.getenv("OPENAI_API_KEY")  # You can load this from .env for local use

class ChatRequest(BaseModel):
    language: Literal['en', 'pt', 'rw', 'oj', 'oh']
    service: Literal['Customer Service', 'Student Loan Help', 'Agri-Advisory']
    userInfo: dict
    message: str

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    prompt = generate_prompt(req.service, req.language, req.message)

    try:
        completion = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": prompt['system']},
                {"role": "user", "content": prompt['user']}
            ]
        )
        reply = completion.choices[0].message['content']
        return {"reply": reply.strip()}

    except Exception as e:
        return {"reply": f"⚠️ Sorry, something went wrong: {str(e)}"}


def generate_prompt(service, language, message):
    intro = {
        'en': {
            'Customer Service': "You are a helpful customer service assistant.",
            'Student Loan Help': "You are a student loan advisor for university students in Namibia.",
            'Agri-Advisory': "You are an agriculture advisor helping farmers in Namibia."
        },
        'pt': {
            'Customer Service': "Você é um assistente de atendimento ao cliente prestativo.",
            'Student Loan Help': "Você é um conselheiro de empréstimos estudantis para alunos na Namíbia.",
            'Agri-Advisory': "Você é um conselheiro agrícola que ajuda agricultores na Namíbia."
        },
        'rw': {
            'Customer Service': "Ove omuhepe wokukara ma service yovantu mu Rukwangali.",
            'Student Loan Help': "Ove omutati wokupumbwa yovanyasha va University mu Rukwangali.",
            'Agri-Advisory': "Ove omutati wokulima moRukwangali, kutala kuvafuma." 
        },
        'oj': {
            'Customer Service': "Ove taamboka yaantu yaandjimbo yomatjangwa.",
            'Student Loan Help': "Ove omulongi woma student loans kombinga yoma University.",
            'Agri-Advisory': "Ove omutati woshilima oshitopolwa shOshiwambo."
        },
        'oh': {
            'Customer Service': "Ove okambukiro kokugambura yama service moOtjiherero.",
            'Student Loan Help': "Ove omutati wokupitira oma student loans moOtjiherero.",
            'Agri-Advisory': "Ove omutati woshilima otjiherero mu Namibia."
        }
    }

    base = intro.get(language, intro['en']).get(service, intro['en']['Customer Service'])
    return {
        "system": base,
        "user": message
    }
