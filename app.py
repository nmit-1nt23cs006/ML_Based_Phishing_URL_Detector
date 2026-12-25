"""Vercel WSGI entry point for the existing standalone backend."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from backend.app import create_app

app = create_app()
