"""OAuth-protected Streamable HTTP entry point for EasyPanel."""
import logging
import os
from urllib.parse import urlsplit

from cryptography.fernet import Fernet
from fastmcp import FastMCP
from fastmcp.server.auth.providers.google import GoogleProvider
from fastmcp.server.dependencies import get_access_token
from key_value.aio.stores.filetree import FileTreeStore
from key_value.aio.wrappers.encryption import FernetEncryptionWrapper
from starlette.responses import PlainTextResponse

import server

# Google token introspection uses a query parameter. Suppress HTTP request logs.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

EMAIL_SCOPE = "https://www.googleapis.com/auth/userinfo.email"
base_url = os.environ["GTM_BASE_URL"].rstrip("/")
url = urlsplit(base_url)
if url.scheme != "https" or not url.hostname or url.username or url.path or url.query or url.fragment:
    raise ValueError("GTM_BASE_URL must be an HTTPS origin.")

operator = os.environ["GTM_OPERATOR_EMAIL"].strip().casefold()
if not operator or "@" not in operator:
    raise ValueError("GTM_OPERATOR_EMAIL must specify one Google account.")

signing_key = os.environ["GTM_JWT_SIGNING_KEY"]
if len(signing_key) < 43:
    raise ValueError("Generate a random GTM_JWT_SIGNING_KEY as shown in README.md.")


class AgencyGoogleProvider(GoogleProvider):
    async def load_access_token(self, token: str):
        access = await super().load_access_token(token)
        if access is None:
            return None
        claims = access.claims or {}
        email = claims.get("email")
        verified = claims.get("email_verified")
        if (verified is not True and verified != "true") or not isinstance(email, str):
            return None
        if email.casefold() != operator:
            return None
        return access


provider = AgencyGoogleProvider(
    client_id=os.environ["GTM_GOOGLE_CLIENT_ID"],
    client_secret=os.environ["GTM_GOOGLE_CLIENT_SECRET"],
    base_url=base_url,
    redirect_path="/auth/callback",
    required_scopes=["openid", EMAIL_SCOPE, server.SCOPE],
    jwt_signing_key=signing_key,
    client_storage=FernetEncryptionWrapper(
        key_value=FileTreeStore(data_directory=os.environ.get("GTM_DATA_DIR", "/data")),
        fernet=Fernet(os.environ["GTM_STORAGE_KEY"].encode("ascii")),
    ),
)
containers = server.load_containers()


def get_gtm() -> server.GTM:
    access = get_access_token()
    if access is None or server.SCOPE not in access.scopes:
        raise RuntimeError("Read-only Google Tag Manager authorization is required.")
    return server.GTM(access.token, containers)


server.get_gtm = get_gtm
mcp = FastMCP("Google Tag Manager Audit", auth=provider)
for tool in (
    server.list_client_containers,
    server.list_workspaces,
    server.get_live_version,
    server.list_workspace_items,
    server.get_workspace_status,
):
    mcp.tool(tool, annotations=server.READ_ONLY)


@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    return PlainTextResponse("ok")


app = mcp.http_app(path="/mcp", stateless_http=True, json_response=True)
