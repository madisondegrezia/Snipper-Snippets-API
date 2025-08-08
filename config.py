import os
from dotenv import load_dotenv

load_dotenv()

# convert string back to bytes
ENCRYPTION_KEY = os.getenv("FERNET_KEY").encode()
TOKEN_SECRET = os.getenv("TOKEN_SECRET")
if not TOKEN_SECRET:
    raise RuntimeError("Missing token from environment variables!")
ALGORITHM = os.getenv("ALGORITHM")
ACCESS_TOKEN_EXPIRES_HOURS = int(os.getenv("ACCESS_TOKEN_EXPIRES"))
