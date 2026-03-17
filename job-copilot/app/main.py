from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.api.routes_jobs import router as jobs_router

app = FastAPI(title="Job Copilot")


@app.get("/")
def root():
    return RedirectResponse(url="/jobs")


app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
