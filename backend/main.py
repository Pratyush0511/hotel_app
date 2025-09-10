from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from backend import auth, customers  # absolute import
from fastapi import Request
from fastapi.responses import HTMLResponse

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
app.templates = Jinja2Templates(directory="templates")

app.include_router(auth.router)
app.include_router(customers.router)

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return app.templates.TemplateResponse("login.html", {"request": request})
