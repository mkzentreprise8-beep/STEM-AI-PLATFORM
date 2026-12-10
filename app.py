from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
import stem_database
import stem_brain

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="STEM AI Platform", version="0.1.0")

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"platform_name": "STEM AI"}
    )

@app.get("/health")
async def health():
    return {"status": "ok", "app": "STEM AI Platform", "version": "0.1.0"}
