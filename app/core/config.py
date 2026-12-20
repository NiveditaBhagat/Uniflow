from dotenv import load_dotenv
import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)

DATABASE_URL = os.getenv("DATABASE_URL")
SECRET_KEY=os.getenv("SECRET_KEY")
JWT_ALGORITHM=os.getenv("JWT_ALGORITHM")
ACCESS_TOKEN_MINUTES=os.getenv("ACCESS_TOKEN_MINUTES")
REDIS_URL = os.getenv("REDIS_URL")
APP_BASE_URL = os.getenv("APP_BASE_URL")


GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")


BITBUCKET_CLIENT_ID= os.getenv("BITBUCKET_CLIENT_ID")

BITBUCKET_CLIENT_SECRET=os.getenv("BITBUCKET_CLIENT_SECRET")

ENCRYPTION_KEY=os.getenv("ENCRYPTION_KEY")