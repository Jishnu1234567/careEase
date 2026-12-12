import os

from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()


# JWT Authentication Configuration
SECRET_KEY = os.getenv("SECRET_KEY")

ALGORITHM = os.getenv("ALGORITHM", "HS256")

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)


# Validate secret key
if not SECRET_KEY:
    raise ValueError("SECRET_KEY is missing from the .env file.")