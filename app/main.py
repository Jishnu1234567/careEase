from fastapi import FastAPI, Request

from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from sqlalchemy import text

from app.database.connection import engine

from app.api.v1.endpoints import auth

from app.api.v1.endpoints import department

from app.api.v1.endpoints import doctor

app = FastAPI(
    title="CareEase",
    description="AI-Powered Hospital Management and Patient Assistance System",
    version="1.0.0"
)


# Register API Routers
app.include_router(
    auth.router,
    prefix="/api/v1"
)


# Connect Static Files
app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)


# Connect HTML Templates
templates = Jinja2Templates(
    directory="app/templates"
)


# Homepage
@app.get("/")
def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={}
    )


# About API
@app.get("/about")
def about():

    return {
        "project": "CareEase",
        "description": "AI-Powered Hospital Management System"
    }


# Database Connection Test
@app.get("/test-db")
def test_database():

    try:

        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "CareEase MySQL Database Connected Successfully"
        }

    except Exception as e:

        return {
            "status": "error",
            "message": str(e)
        }



app.include_router(
    department.router,
    prefix="/api/v1"
)

app.include_router(
    doctor.router,
    prefix="/api/v1"
)