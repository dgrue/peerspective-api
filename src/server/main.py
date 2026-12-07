from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.httpsredirect import HTTPSRedirectMiddleware
from server import settings
import server.lti.launch
import server.api.routes
import server.auth.routes

app = FastAPI(
    openapi_url=None,
    redoc_url=None,
    docs_url=None,
)

if settings.is_production:
    app.add_middleware(HTTPSRedirectMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.PSP_WEB_HOST],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(server.lti.launch.router)
app.include_router(server.api.routes.router)
app.include_router(server.auth.routes.router)