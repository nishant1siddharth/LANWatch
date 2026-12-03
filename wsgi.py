"""
wsgi.py – production WSGI entry point for Gunicorn.
Usage:  gunicorn wsgi:application
"""
import os
from dotenv import load_dotenv

load_dotenv()

from app import create_app  # noqa: E402

application = create_app(os.environ.get("FLASK_ENV", "production"))
