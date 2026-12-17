# -*- encoding: utf-8 -*-
"""
Copyright (c) 2023 - present fbxapi.com
"""

# from itertools import product
from fastapi import FastAPI
# from fastapi.staticfiles import StaticFiles

from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from config import settings
from config import settings
from routers.index import router as index_router
from routers.auth import router as auth_router

if (settings.debug=='True'):
    app = FastAPI(debug=True, reload=True)
else:
    app = FastAPI()

origins = [
    "http://localhost",
    "http://localhost:8000",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Register middleware for the webhook
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["stripe.com", "*.stripe.com", "localhost"]
)

# for a possible index page coming soon
# app.mount("/static", StaticFiles(directory="src/static"), name="static")

app.include_router(index_router)
app.include_router(auth_router)