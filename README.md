# Google Tag Manager MCP

This first release is a local stdio MCP for auditing Google Tag Manager through API v2. It uses five read-only tools and an explicit client-to-container allowlist. It is intended for one trusted agency operator. Each caller of the process can inspect every configured client.

## Local setup

1. Enable the Tag Manager API in your Google Cloud project. Obtain a short-lived Google OAuth access token with only the scope `https://www.googleapis.com/auth/tagmanager.readonly`. Use a Google identity with GTM Read access to the target containers. The app accepts the access token at launch, so an expired token requires a new launch with a fresh token.
2. Set `GTM_ACCESS_TOKEN` in the MCP client's environment or secret store. Set `GTM_CLIENT_CONTAINERS` to a JSON mapping like the example below. Replace the sample numeric account and container IDs with the API IDs. The public GTM-XXXX identifier is used on the website and differs from the numeric container ID.
3. Install with `python -m pip install -r requirements.txt`. Configure the local MCP client to launch `python /absolute/path/to/server.py` via stdio with the two environment variables.

```json
{"kaavyaratna":{"web":"accounts/123/containers/456"}}
```

For a local container build, run `docker build -t gtm-mcp .`. Configure the MCP client to launch `docker run --rm -i --env GTM_ACCESS_TOKEN --env GTM_CLIENT_CONTAINERS gtm-mcp`.

## First audit

1. Call `list_client_containers` and select the exact client and web container.
2. Call `get_live_version`. Identify legacy and August 2026 Google Ads conversion tags and inspect paused state, trigger relationships, and conversion IDs and labels.
3. For draft changes, call `list_workspaces`, then `get_workspace_status` or `list_workspace_items` using the returned workspace ID.
4. Use the existing Google Ads MCP for the explicitly selected Ads customer to inspect corresponding conversion actions and their Primary/Secondary settings. Use Tag Assistant and a test OTP submission to verify actual firing. Use Ads and CRM evidence to verify recorded leads and duplicate counts.

## Remote access and editing

The next deployment milestone is a separate HTTPS MCP endpoint on EasyPanel. Reuse the existing Ads server's OAuth/PKCE and encrypted persistent token storage pattern with a dedicated GTM OAuth client and read-only scope. Enforce the container allowlist per authenticated operator if multiple operators use it. Keep the manual access-token flow for local smoke testing.

When editing is introduced, add a dedicated write service with an edit-scoped credential. Start with a specific operation such as pausing a legacy conversion tag in a named workspace. Generate a diff identifying the client, container, workspace, tag, and fingerprint. Apply only the approved payload after rechecking the fingerprint and workspace. Record approval and outcome. Use GTM UI publish initially. Version creation and publishing can be added as separate capabilities after the workspace workflow is tested.

For Ads editing, use an independent write service and approve each client/customer, conversion action and proposed change. GTM and Ads changes run independently, so verify each result and surface partial success when one side fails.
