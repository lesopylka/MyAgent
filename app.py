import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from core import ROOT, sample, validate_case, audit
from agent import run_demo, run_live

app = FastAPI(title="Допуск")


class Chat(BaseModel):
    question: str = Field(min_length=1,max_length=3000)
    case: dict
    history: list[dict] = Field(default_factory=list,max_length=12)
    mode: str = "demo"


@app.get("/api/case")
def get_case():
    case = sample()
    return {"case":case,"audit":audit(case),"live":bool(os.getenv("OPENAI_API_KEY"))}


@app.post("/api/audit")
def get_audit(case:dict):
    try:
        return audit(validate_case(case))
    except ValueError as e:
        raise HTTPException(422,str(e)) from e


@app.post("/api/chat")
def chat(req:Chat):
    try:
        case = validate_case(req.case)
        history = [{"role":x["role"],"content":x["content"][:3000]} for x in req.history if x.get("role") in {"user","assistant"} and isinstance(x.get("content"),str)]
        if req.mode not in {"live","demo"}:
            raise ValueError("Неизвестный режим")
    except ValueError as e:
        raise HTTPException(422,str(e)) from e
    if req.mode == "live":
        if not os.getenv("OPENAI_API_KEY"):
            raise HTTPException(400,"Укажите OPENAI_API_KEY на сервере")
        try:
            result = run_live(case,req.question,history)
        except Exception as e:
            raise HTTPException(502,f"Запуск модели не завершён: {type(e).__name__}. Проверьте зависимости, сеть и настройки API.") from e
    else:
        result = run_demo(case,req.question)
    return {"answer":result["answer"],"trace":result["trace"],"rounds":result["rounds"],"mode":req.mode}


app.mount("/",StaticFiles(directory=ROOT / "static",html=True),name="static")
