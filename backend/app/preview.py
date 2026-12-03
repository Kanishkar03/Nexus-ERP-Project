"""Serve the prebuilt React UI with the FastAPI backend on one local port."""
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .main import app
front=Path(__file__).resolve().parents[2]/'frontend'
app.mount('/offline',StaticFiles(directory=front/'offline'),name='offline')
@app.get('/',include_in_schema=False)
def index(): return FileResponse(front/'offline/index.html')
