from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse, HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import json
import os
from cryptography.fernet import Fernet
from config import ENCRYPTION_KEY
from authlib.integrations.starlette_client import OAuth
from starlette.middleware.sessions import SessionMiddleware
from urllib.parse import urlencode


# fernet instance
fernet = Fernet(ENCRYPTION_KEY)

DATA_FILE = "seedData.json"

# FastApi instance
app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=os.environ["AUTH0_SECRET"])

oauth = OAuth()
oauth.register(
    name="auth0",
    client_id=os.environ["AUTH0_CLIENT_ID"],
    client_secret=os.environ["AUTH0_CLIENT_SECRET"],
    client_kwargs={"scope": "openid profile email"},
    server_metadata_url=f"https://{os.environ['AUTH0_DOMAIN']}/.well-known/openid-configuration"
)

# pydantic model for Snippet


class Snippet(BaseModel):
    id: int
    language: str
    code: str

# pydantic model for Snippet when creating a new object


class SnippetCreate(BaseModel):
    language: str
    code: str

# pydantic model for User


class User(BaseModel):
    id: int
    email: str
    password: str


# Function to load data from the JSON file


def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return {"snippets": [], "users": []}

# Function to save data to the JSON file


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

# verifies if user is logged in


def verify_session(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401)
    return user

# GET all snippets or by specific language parameter if passed in


@app.get("/snippets", response_model=List[Snippet])
def get_snippets(language: Optional[str] = Query(None), user=Depends(verify_session)):
    data = load_data()
    snippets = data.get("snippets", [])
    if language:
        snippets = [s for s in snippets if s["language"].lower() ==
                    language.lower()]
    for snippet in snippets:
        # decrypts the code
        snippet['code'] = fernet.decrypt(snippet['code'].encode()).decode()
    return snippets

# GET snippet by id


@app.get("/snippets/{snippet_id}", response_model=Snippet)
def get_snippet(snippet_id: int, user=Depends(verify_session)):
    data = load_data()
    snippets = data.get("snippets", [])

    # get the individual snippet you are looking for
    for snippet in snippets:
        if snippet["id"] == snippet_id:
            # decrypts the code
            snippet['code'] = fernet.decrypt(snippet['code'].encode()).decode()
            return snippet
    raise HTTPException(status_code=404, detail="Snippet not found")


# POST new snippet


@app.post("/snippets", response_model=Snippet, status_code=201)
def create_snippet(snippet: SnippetCreate, user=Depends(verify_session)):
    data = load_data()
    snippets = data.setdefault("snippets", [])

    snippet_id = max([s['id'] for s in snippets], default=0) + 1
    # encypt the code before storing
    encrypted_code = fernet.encrypt(snippet.code.encode()).decode()

    new_snippet = Snippet(
        id=snippet_id,
        language=snippet.language,
        code=encrypted_code
    )

    snippets.append(new_snippet.model_dump())
    save_data(data)
    return new_snippet

# *** routes using Auth0 ***


@app.get("/")
async def home(request: Request):
    user = request.session.get("user")
    if user:
        return HTMLResponse(f"<h1>Welcome {user['userinfo']['name']}!</h1><a href='/logout'>Logout</a>")
    return HTMLResponse("<h1>Welcome Guest!</h1><a href='/login'>Login</a>")

# route to login using OAuth


@app.get("/login")
async def login(request: Request):
    redirect_uri = request.url_for("callback")
    return await oauth.auth0.authorize_redirect(request, redirect_uri)


@app.get("/callback")
async def callback(request: Request):
    token = await oauth.auth0.authorize_access_token(request)
    id_token = token.get("id_token")
    if not id_token:
        return HTMLResponse("<h1>Error: no ID token received</h1>", status_code=400)
    request.session["user"] = token
    return RedirectResponse(url="/")


@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    params = {
        "returnTo": "http://127.0.0.1:8000",
        "client_id": os.environ["AUTH0_CLIENT_ID"]
    }
    logout_url = f"https://{os.environ['AUTH0_DOMAIN']}/v2/logout?{urlencode(params)}"
    return RedirectResponse(logout_url)
