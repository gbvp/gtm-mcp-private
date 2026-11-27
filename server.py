"""Read-only Google Tag Manager MCP for an agency operator."""
import json
import os
import re
from dataclasses import dataclass, field
from typing import Callable, Literal

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

API = "https://tagmanager.googleapis.com/tagmanager/v2/"
SCOPE = "https://www.googleapis.com/auth/tagmanager.readonly"
CONTAINER = re.compile(r"accounts/[0-9]+/containers/[0-9]+")
ID = re.compile(r"[0-9]+")
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False)
mcp = FastMCP("Google Tag Manager Audit")


@dataclass
class GTM:
    access_token: str = field(repr=False)
    containers: dict[str, dict[str, str]]

    def path(self, client: str, container: str, workspace: str | None = None) -> str:
        path = self.containers.get(client, {}).get(container, "")
        if not CONTAINER.fullmatch(path):
            raise ValueError("Unknown client or container alias. Use list_client_containers.")
        if workspace is None:
            return path
        if not ID.fullmatch(workspace):
            raise ValueError("Workspace ID must be numeric.")
        return f"{path}/workspaces/{workspace}"

    def get(self, path: str, page_token: str | None = None) -> dict:
        params = {"pageToken": page_token} if page_token else None
        try:
            response = httpx.get(
                API + path,
                headers={"Authorization": f"Bearer {self.access_token}"},
                params=params,
                timeout=20,
                follow_redirects=False,
            )
        except httpx.RequestError:
            raise RuntimeError("Unable to reach the Tag Manager API.") from None
        if response.status_code != 200:
            raise RuntimeError(f"Tag Manager API returned HTTP {response.status_code}.")
        return response.json()


def load_containers() -> dict[str, dict[str, str]]:
    containers = json.loads(os.environ["GTM_CLIENT_CONTAINERS"])
    if not isinstance(containers, dict) or not containers:
        raise ValueError("GTM_CLIENT_CONTAINERS must be a nonempty JSON object.")
    for aliases in containers.values():
        if not isinstance(aliases, dict) or not aliases:
            raise ValueError("Each client needs at least one container alias.")
        if any(not isinstance(path, str) or not CONTAINER.fullmatch(path)
               for path in aliases.values()):
            raise ValueError("Container paths must use numeric GTM API IDs.")
    return containers


get_gtm: Callable[[], GTM]


@mcp.tool(annotations=READ_ONLY)
def list_client_containers() -> dict[str, dict[str, str]]:
    """List configured client aliases and their allowed GTM containers."""
    return get_gtm().containers


@mcp.tool(annotations=READ_ONLY)
def list_workspaces(client: str, container: str, page_token: str | None = None) -> dict:
    """List GTM workspaces for an allowed container. Follow nextPageToken when present."""
    gtm = get_gtm()
    return gtm.get(f"{gtm.path(client, container)}/workspaces", page_token)


@mcp.tool(annotations=READ_ONLY)
def get_live_version(client: str, container: str) -> dict:
    """Return the published GTM version, including its tags, triggers and variables."""
    gtm = get_gtm()
    return gtm.get(f"{gtm.path(client, container)}/versions:live")


@mcp.tool(annotations=READ_ONLY)
def list_workspace_items(
    client: str,
    container: str,
    workspace: str,
    resource: Literal["tags", "triggers", "variables"],
    page_token: str | None = None,
) -> dict:
    """Inspect draft tags, triggers or variables. Follow nextPageToken when present."""
    gtm = get_gtm()
    return gtm.get(f"{gtm.path(client, container, workspace)}/{resource}", page_token)


@mcp.tool(annotations=READ_ONLY)
def get_workspace_status(client: str, container: str, workspace: str) -> dict:
    """Return changes and merge conflicts in a GTM workspace."""
    gtm = get_gtm()
    return gtm.get(f"{gtm.path(client, container, workspace)}/status")


if __name__ == "__main__":
    local_gtm = GTM(os.environ["GTM_ACCESS_TOKEN"], load_containers())
    get_gtm = lambda: local_gtm
    mcp.run(transport="stdio")
