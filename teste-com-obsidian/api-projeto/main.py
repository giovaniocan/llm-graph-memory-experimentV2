from fastapi import FastAPI

app = FastAPI(
    title="api-project",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "status": "ok",
        "project": "api-project"
    }