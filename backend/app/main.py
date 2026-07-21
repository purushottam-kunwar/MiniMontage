from fastapi import FastAPI 

app = FastAPI(
    title="MiniMontage",
    version="0.1.0"
)

@app.get("/")
def health():
    return {
        "status": "running",
        "project": "MiniMontage"
    }