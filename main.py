from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from database import get_connection, release_connection
from pydantic import BaseModel, Field, EmailStr, model_validator
from auth import hash_password, verify_password, create_access_token, verify_access_token
from database import register_user, get_user_details, get_user_by_id, create_post, get_all_posts, get_post_by_id, update_post_by_id, delete_post_by_id, get_posts_paginated
from helper import decode_cursor, encode_cursor
import psycopg2.errors 
from jose import JWTError
from typing import Annotated, Dict, List, Optional
from typing_extensions import Self  
import string
from datetime import datetime
from psycopg2.extras import DictCursor

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

app = FastAPI()

# Pydantic Base models

class UserRegister(BaseModel):
    username : Annotated[str, Field(max_length=50, min_length=4)]
    email : Annotated[EmailStr, Field(max_length=256, min_length=8)]
    password: Annotated[str, Field(max_length=64,min_length=8)]

    @model_validator(mode = 'after')
    def validate_password(self)->Self:
        SPECIAL_CHARACTER_SET = {"_","#","@"}
        password_set = set(self.password)
        if set(string.ascii_lowercase).isdisjoint(password_set):
            raise ValueError("Requires atleast 1 lowercase character")
        if set(string.ascii_uppercase).isdisjoint(password_set):
            raise ValueError("Requires atleast 1 Upper case letter")
        if set(string.digits).isdisjoint(password_set):
            raise ValueError("Requires atleast 1 digit")
        if not {" "}.isdisjoint(password_set):
            raise ValueError("No space")
        if SPECIAL_CHARACTER_SET.isdisjoint(password_set):
            raise ValueError(f"Requires atleast 1 special character:{SPECIAL_CHARACTER_SET}")
        return self

class Token(BaseModel):
    access_token : str
    token_type : str

class UserResponse(BaseModel):
    id : int
    username : str
    email : str
    created_at : datetime

class PostCreate(BaseModel):
    title : Annotated[str, Field(min_length=5, max_length=200)]
    content : Annotated[str, Field(min_length=10, max_length=10000)]

class PostResponse(BaseModel):
    id : int
    user_id : int
    title : str
    content : str
    created_at : datetime
    updated_at : datetime

class PostView(BaseModel):
    id : int
    user_id : int
    username : str
    title : str
    content : str
    created_at : datetime
    updated_at : datetime

class PostUpdate(BaseModel):
    title : Annotated[Optional[str], Field(min_length=5, max_length=200)] = None
    content : Annotated[Optional[str], Field(min_length=10, max_length=10000)] = None

class PaginationMeta(BaseModel):
    next_cursor: str | None = None
    has_more : bool

class PaginatedPostsResponse(BaseModel):
    data : List[PostView]
    pagination : PaginationMeta

# Endpoints

@app.get("/")
async def root():
    try:
        connection = get_connection()
        cur = connection.cursor(cursor_factory=DictCursor)
        cur.execute("SELECT COUNT(*) AS count FROM users;")
        data = cur.fetchone()
        cur.close()
        return {"message":"API working", "rows" : data["count"]}
    finally:
        release_connection(connection)

@app.post("/auth/register", status_code=status.HTTP_201_CREATED)
async def register(user : UserRegister):
    user_data = user.model_dump()
    user_data["password_hash"] = hash_password(user_data.pop("password"))

    try:
        register_user(user_data)
    except psycopg2.errors.UniqueViolation as e:
        if "username" in e.pgerror:
            raise HTTPException(status_code= status.HTTP_409_CONFLICT, detail = "Username already exists")
        elif "email" in e.pgerror:
            raise HTTPException(status_code= status.HTTP_409_CONFLICT, detail = "Email already in use")
        else:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail = "Duplicate entry")
    except psycopg2.errors.OperationalError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail = "Database not found")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail = "Internal service error")
    
    return {"message" : "User registered"}

def get_current_user(token : Annotated[str, Depends(oauth2_scheme)]) -> Dict:
    user_id = verify_access_token(token)
    user_data = get_user_by_id(id = int(user_id))
    
    if user_data is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail = "Could not validate credentials", headers={"WWW-Authenticate":"Bearer"})
    return user_data

@app.post("/auth/login")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    user_record = get_user_details(form_data.username)
    if not user_record:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail = "Invalid password or username")
    if not verify_password(form_data.password, user_record["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail = "Invalid password or username")
    access_token = create_access_token(user_record["id"])
    return Token(access_token=access_token,token_type="bearer")

@app.get("/user/me", response_model=UserResponse)
async def get_me(user_data : Annotated[Dict, Depends(get_current_user)]):
    return user_data

@app.post("/posts", status_code=status.HTTP_201_CREATED, response_model= PostResponse)
async def new_post(post : PostCreate, current_user: Annotated[Dict, Depends(get_current_user)]):
    created_post = create_post(current_user["id"],post.title, post.content)
    return created_post

@app.get("/posts", response_model= PaginatedPostsResponse)
async def all_posts(limit : int =  10, cursor : str | None = None):
    limit = max(1, min(limit, 20))

    cursor_data = None
    if cursor:
        cursor_data = decode_cursor(cursor)

    actual_limit = limit + 1
    posts = get_posts_paginated(actual_limit, cursor_data)

    # Fetch one more than given limit
    # If number of posts is less than or equal to the given limit, that means there is no more posts after this.
    # Else if the number of posts is actually limit+1 , that means there is actually more posts to display.
    if len(posts) <= limit:
        pagination = PaginationMeta(next_cursor=None, has_more=False)
    else:
        posts = posts[:limit]
        last_post = posts[-1]
        next_cursor = encode_cursor(last_post["created_at"], last_post["id"])
        pagination = PaginationMeta(next_cursor=next_cursor, has_more=True)

    return PaginatedPostsResponse(data = posts, pagination = pagination)

@app.get("/posts/{post_id}", response_model= PostView)
async def get_post(post_id : int):  
    post_data = get_post_by_id(post_id)
    if post_data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail = "No post with this ID found")
    return post_data

@app.patch("/posts/{post_id}", response_model = PostView)
async def update_post_endpoint(post_id : int,update_data : PostUpdate,  current_user : Annotated[Dict, Depends(get_current_user)]):
    post_data = get_post_by_id(post_id)
    if post_data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail = "No post with this ID found")
    if post_data["user_id"] != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail = "Not authorized")
    
    new_data = update_data.model_dump(exclude_unset=True)
    if not new_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail = "Provide atleast 1 field for update")
    
    return update_post_by_id(post_id, new_data)

@app.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post_endpoint(post_id: int, current_user: Annotated[Dict, Depends(get_current_user)]):
    post_data = get_post_by_id(post_id)
    if post_data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail = "No post with this ID found")
    if post_data["user_id"] != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail = "Not authorized")
    
    delete_post_by_id(post_id)

    return None