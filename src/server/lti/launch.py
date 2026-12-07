import os
import secrets
import jwt
from typing import Annotated, Any, Dict, List, Literal
from datetime import datetime, timezone, timedelta
from jwt import PyJWKClient
from fastapi import APIRouter, Form, Cookie, HTTPException, Request, Depends
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, HttpUrl, ConfigDict, model_validator
from urllib.parse import urlencode
from server import settings
from server.auth.tokens import mint_handoff_code
import sqlalchemy
from sqlalchemy.orm import Session
from server.db.session import get_session
from server.db.models import Log
from server.db.models import MoodleDeployment

class LtiPlatform(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )
    iss:                 str
    pid:                 str
    client_id:           str
    auth_login_url:      HttpUrl
    key_set_url:         HttpUrl

def get_platform_by_iss_and_pid(session: Session, iss: str, pid: str) -> LtiPlatform | None:
    # TODO: never speak of this code again
    LTI_PLATFORMS = map(
        LtiPlatform.model_validate,
        session.scalars(sqlalchemy.select(MoodleDeployment)).all(),
    )
    maybePlatforms = list(filter(lambda p: p.iss == iss and p.pid == pid, LTI_PLATFORMS))
    if len(maybePlatforms) == 1:
        return maybePlatforms[0]
    return None

def get_platform_by_iss_and_client_id(session: Session, iss: str, client_id: str) -> LtiPlatform | None:
    # TODO: ugh
    LTI_PLATFORMS = map(
        LtiPlatform.model_validate,
        session.scalars(sqlalchemy.select(MoodleDeployment)).all(),
    )
    maybePlatforms = list(filter(lambda p: p.iss == iss and p.client_id == client_id, LTI_PLATFORMS))
    if len(maybePlatforms) == 1:
        return maybePlatforms[0]
    return None

LOGIN_COOKIE_MAX_AGE = 5 * 60  # 5 minutes
SESSION_COOKIE_MAX_AGE = 8 * 60 * 60  # 8 hours


class LtiLoginRequestParams(BaseModel):
    iss:                str
    login_hint:         str
    lti_message_hint:   str | None = None
    target_link_uri:    HttpUrl | None = None

class ToolClaims(BaseModel):
    state:      str
    nonce:      str
    iss:        str
    client_id:  str
    iat:        int
    nbf:        int
    exp:        int

    @model_validator(mode="before")
    def set_timestamps(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).timestamp()
        values.setdefault("iat", int(now))
        values.setdefault("nbf", int(now))
        values.setdefault("exp", int(now + timedelta(minutes=5).seconds))
        return values

class LtiLoginResponseParams(BaseModel):
    scope:            str = "openid"
    response_type:    str = "id_token"
    response_mode:    str = "form_post"
    prompt:           str = "none"
    client_id:        str
    redirect_uri:     HttpUrl
    state:            str
    nonce:            str
    login_hint:       str
    lti_message_hint: str | None = None

class LtiAuthRequestParams(BaseModel):
    id_token:   str
    state:      str

class LtiContext(BaseModel):
    id:     str | None = None
    label:  str | None = None
    title:  str | None = None
    type:   List[str] | None = None

class LtiResourceLink(BaseModel):
    id:             str
    description:    str | None = None
    title:          str | None = None

class LtiToolPlatform(BaseModel):
    guid:                str
    contact_email:       str | None = None
    description:         str | None = None
    name:                str | None = None
    url:                 HttpUrl | None = None
    product_family_code: str | None = None
    version:             str | None = None

class LtiLaunchPresentation(BaseModel):
    document_target: Literal["frame", "iframe", "window"] | None = None
    return_url: HttpUrl | None = None
    locale: str | None = None

class LtiPlatformClaims(BaseModel):
    iss:                 str
    aud:                 List[str] | str
    iat:                 int
    exp:                 int
    nbf:                 int | None = None
    nonce:               str
    #### required claims as per https://www.imsglobal.org/spec/lti/v1p3#required-message-claims
    message_type:        str = Field(alias="https://purl.imsglobal.org/spec/lti/claim/message_type")
    lti_version:         str = Field(alias="https://purl.imsglobal.org/spec/lti/claim/version")
    deployment_id:       str = Field(alias="https://purl.imsglobal.org/spec/lti/claim/deployment_id")
    target_link_uri:     HttpUrl = Field(alias="https://purl.imsglobal.org/spec/lti/claim/target_link_uri")
    resource_link:       LtiResourceLink = Field(alias="https://purl.imsglobal.org/spec/lti/claim/resource_link")
    roles:               List[str] = Field(default_factory=list, alias="https://purl.imsglobal.org/spec/lti/claim/roles")
    ### required and optional user identity claims as per https://www.imsglobal.org/spec/lti/v1p3#user-identity-claims
    sub:                 str
    name:                str | None = None
    given_name:          str | None = None
    family_name:         str | None = None
    email:               str | None = None
    locale:              str | None = None
    #### optional claims as per https://www.imsglobal.org/spec/lti/v1p3#optional-message-claims
    context:             LtiContext | None = Field(default=None, alias="https://purl.imsglobal.org/spec/lti/claim/context")
    tool_platform:       LtiToolPlatform | None = Field(default=None, alias="https://purl.imsglobal.org/spec/lti/claim/tool_platform")
    role_scope_mentor:   List[str] | None = Field(default=None, alias="https://purl.imsglobal.org/spec/lti/claim/role_scope_mentor")
    launch_presentation: LtiLaunchPresentation | None = Field(default=None, alias="https://purl.imsglobal.org/spec/lti/claim/launch_presentation")
    lis:                 Dict[str, Any] | None = Field(default=None, alias="https://purl.imsglobal.org/spec/lti/claim/lis")

    model_config = ConfigDict(extra="allow", populate_by_name=True)

class ToolSessionClaims(BaseModel):
    sub:                str
    platform_iss:       str
    client_id:          str
    name:               str | None = None
    given_name:         str | None = None
    family_name:        str | None = None
    email:              str
    context:            LtiContext | None = None
    lti_message_type:   str | None = None
    deployment_id:      str | None = None
    iat:                int
    nbf:                int
    exp:                int

    @model_validator(mode="before")
    def set_timestamps(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).timestamp()
        values.setdefault("iat", int(now))
        values.setdefault("nbf", int(now))
        values.setdefault("exp", int(now + timedelta(hours=8).seconds))
        return values

router = APIRouter(prefix="/lti", tags=["lti"])

@router.api_route("/login", methods=["GET", "POST"])
async def lti_login(
    pid: str,
    request_params: Annotated[LtiLoginRequestParams, Form()],
    request: Request,
    db: Session = Depends(get_session)
) -> RedirectResponse:

    db.add(Log(
        level="INFO",
        message="Attempted login at /lti/login",
        data=request_params.model_dump_json(indent=1)
    ))
    db.flush()
    db.commit()
 
    ### guard unknown issuing platform
    if (ltiPlatform := get_platform_by_iss_and_pid(db, request_params.iss, pid)) is None:
        raise HTTPException(400, f"Unknown issuer: {request_params.iss}")

    cookie_claims = ToolClaims(
        state=secrets.token_urlsafe(32),
        nonce=secrets.token_urlsafe(32),
        iss=request_params.iss,
        client_id=ltiPlatform.client_id,
    )

    response_params = LtiLoginResponseParams(
        client_id=ltiPlatform.client_id,
        redirect_uri=HttpUrl(settings.TOOL_LAUNCH_URL),
        state=cookie_claims.state,
        nonce=cookie_claims.nonce,
        login_hint=request_params.login_hint,
        lti_message_hint=request_params.lti_message_hint,
    )

    redirect = RedirectResponse(
                f'{ltiPlatform.auth_login_url}?{urlencode(response_params.model_dump(
                    by_alias=True, 
                    exclude_none=True
                ))}', 
                status_code=302
               )

    redirect.set_cookie(
        key=settings.LTI_LOGIN_COOKIE_KEY,
        value=jwt.encode(
                cookie_claims.model_dump(),
                settings.LOGIN_COOKIE_SIGNING_SECRET,
                algorithm="HS256",
        ),
        max_age=LOGIN_COOKIE_MAX_AGE,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
    )
    return redirect

@router.api_route("/launch", methods=["GET", "POST"])
async def lti_launch(
    request_params: Annotated[LtiAuthRequestParams, Form()],
    login_cookie: Annotated[str, Cookie(alias=settings.LTI_LOGIN_COOKIE_KEY)],
    db: Session = Depends(get_session)
) -> RedirectResponse:
    try:
        tool_claims = ToolClaims(**jwt.decode(
            login_cookie,
            settings.LOGIN_COOKIE_SIGNING_SECRET,
            algorithms=["HS256"],
            options={"require": ["exp", "iat", "nbf"]},
            leeway=10,
        ))
    except jwt.InvalidTokenError as e:
        raise HTTPException(400, f"Invalid login cookie: {e}")

    ### guard state mismatch between state posted by platform and state returned in cookie
    if request_params.state != tool_claims.state:
        raise HTTPException(400, "State mismatch")
    
    ### guard unknown issuer
    if (ltiPlatform := get_platform_by_iss_and_client_id(db, tool_claims.iss, tool_claims.client_id)) is None:
        raise HTTPException(400, f"Unknown issuer: {tool_claims.iss}")

    jwk_client = PyJWKClient(str(ltiPlatform.key_set_url))
    try:
        signing_key = jwk_client.get_signing_key_from_jwt(request_params.id_token).key
        platform_payload = jwt.decode(
            request_params.id_token,
            key=signing_key,
            algorithms=["RS256"],
            audience=tool_claims.client_id,
            issuer=tool_claims.iss,
            options={"require": ["exp", "iat"]},
            leeway=10,
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(400, f"Invalid id_token: {e}")

    platform_claims = LtiPlatformClaims(**platform_payload)

    # guard nonce
    if platform_claims.nonce != tool_claims.nonce:
        raise HTTPException(400, "Nonce mismatch")

    tool_session_claims = ToolSessionClaims(
        sub=platform_claims.sub,
        platform_iss=tool_claims.iss,
        client_id=tool_claims.client_id,
        name=platform_claims.name,
        email=platform_claims.email,
        context=platform_claims.context,
        lti_message_type=platform_claims.message_type,
        deployment_id=platform_claims.deployment_id
    )

    tool_session_jwt = jwt.encode(
        tool_session_claims.model_dump(by_alias=True, exclude_none=True),
        settings.APP_SESSION_SIGNING_SECRET,
        algorithm="HS256",
    )

    code = mint_handoff_code(tool_session_claims.email.lower())
    redirect = RedirectResponse(url=f"{settings.PSP_WEB_HOST}/app/auth/callback?code={code}", status_code=302)
    redirect.delete_cookie(settings.LTI_LOGIN_COOKIE_KEY, secure=True, samesite="none", path="/")
    redirect.set_cookie(
        key=settings.APP_SESSION_COOKIE_KEY,
        value=tool_session_jwt,
        max_age=SESSION_COOKIE_MAX_AGE,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
    )

    db.add(Log(
        level="INFO",
        message="Attempted launch at /lti/launch",
        data=tool_session_claims.model_dump_json(indent=1)
    ))
    db.flush()
    db.commit()

    return redirect