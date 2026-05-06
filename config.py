import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'intelligent-resume-parser-secret-2026')
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resume_parser.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    COHERE_API_KEY = os.environ.get('COHERE_API_KEY', 'ngrvWnp8UJ2ta2rN68kAxFHwDVKcVSHlSgZovzOZ')
    ALLOWED_EXTENSIONS = {'pdf', 'docx'}
