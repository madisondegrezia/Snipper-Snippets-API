from fastapi import Body, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import jwt
from config import TOKEN_SECRET, ALGORITHM


# pydantic model for User when creating a new user or logging an existing user in


class UserAuth(BaseModel):
    email: str
    password: str


def basic_auth(user: UserAuth = Body(...)):
    if not user.email or not user.password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required"
        )
    return user


# extracts the Authorization header from incoming requests with the "Bearer" scheme
security = HTTPBearer()


def jwt_auth(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # extracts the actual token string that was sent in header
    token = credentials.credentials
    try:
        payload = jwt.decode(token, TOKEN_SECRET, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
