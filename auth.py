from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
import os
from dotenv import load_dotenv
from typing import Dict
from fastapi import HTTPException, status

load_dotenv()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated = "auto")

def hash_password(password : str) -> str:
    return pwd_context.hash(password)

def verify_password(password : str, hashed_password : str) -> bool:
    return pwd_context.verify(password,hashed_password)

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(user_id : int) -> dict:       


    expire = datetime.now(timezone.utc) + timedelta(minutes = ACCESS_TOKEN_EXPIRE_MINUTES)

    token_payload = {
        "exp" : int(expire.timestamp()),
        "sub" : str(user_id),
    }
    
    encoded_jwt = jwt.encode(claims=token_payload, key = SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt

def verify_access_token(encoded_token : str) -> str:
    try:
        decoded = jwt.decode(token = encoded_token,key = SECRET_KEY, algorithms=[ALGORITHM])
        return decoded["sub"]
    except (JWTError, KeyError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail = "Could not validate credentials", headers={"WWW-Authenticate":"Bearer"})
    
