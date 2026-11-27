# Google Tag Manager MCP

This read-only MCP audits Google Tag Manager through API v2. Deploy the Docker image on EasyPanel for ChatGPT, or run the stdio entry point locally. It uses five read-only tools and an explicit client-to-container allowlist. It is intended for one trusted agency operator. Each caller of the process can inspect every configured client.

## Local setup

1. Enable the Tag Manager API in your Google Cloud project. Obtain a short-lived Google OAuth access token with only the scope `https://www.googleapis.com/auth/tagmanager.readonly`. Use a Google identity with GTM Read access to the target containers. The app accepts the access token at launch, so an expired token requires a new launch with a fresh token.
2. Set `GTM_ACCESS_TOKEN` in the MCP client's environment or secret store. Set `GTM_CLIENT_CONTAINERS` to a JSON mapping like the example below. Replace the sample numeric account and container IDs with the API IDs. The public GTM-XXXX identifier is used on the website and differs from the numeric container ID.
3. Install with `python -m pip install -r requirements.txt`. Configure the local MCP client to launch `python /absolute/path/to/server.py` via stdio with the two environment variables.

```json
{"kaavyaratna":{"web":"accounts/123/containers/456"}}
```

The Dockerfile starts the remote service. For local stdio testing, launch `server.py` directly as described above.

## First audit

1. Call `list_client_containers` and select the exact client and web container.
2. Call `get_live_version`. Identify legacy and August 2026 Google Ads conversion tags and inspect paused state, trigger relationships, and conversion IDs and labels.
3. For draft changes, call `list_workspaces`, then `get_workspace_status` or `list_workspace_items` using the returned workspace ID.
4. Use the existing Google Ads MCP for the explicitly selected Ads customer to inspect corresponding conversion actions and their Primary/Secondary settings. Use Tag Assistant and a test OTP submission to verify actual firing. Use Ads and CRM evidence to verify recorded leads and duplicate counts.

## EasyPanel and ChatGPT

1. Commit the contents of this folder to the private GTM repo with the Dockerfile at the repo root. The remote files do not require changes to your Google Ads repo.
2. In the existing Google Cloud project with Tag Manager API enabled, create a separate **Web application** OAuth client named **GTM MCP**. If using the hostname below, set the authorized redirect URI to `https://gtm-mcp.realdo.tech/auth/callback`. In Google Auth Platform, configure the requested scopes and ensure your sign-in account can use the app. If the OAuth app is in Testing, add the operator as a test user and expect periodic reauthorization.
3. Create a separate EasyPanel App service named `gtm-mcp`. Use the Git repo as source, build with the root Dockerfile and proxy HTTPS for `gtm-mcp.realdo.tech` to container port `8080`.
4. Mount persistent storage at `/data` and ensure it is writable by UID 10001. Run one replica with this filesystem storage. Keep both keys constant across redeployments. Generate each key separately on a trusted machine with Python:

   ```sh
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   For the storage key, use the second value with a trailing `=`. Keep both private.

   | Environment variable | Value |
   | --- | --- |
   | `GTM_BASE_URL` | `https://gtm-mcp.realdo.tech` |
   | `GTM_GOOGLE_CLIENT_ID` | Web OAuth client ID |
   | `GTM_GOOGLE_CLIENT_SECRET` | Web OAuth client secret |
   | `GTM_OPERATOR_EMAIL` | One authorized Google sign-in email |
   | `GTM_JWT_SIGNING_KEY` | First generated key |
   | `GTM_STORAGE_KEY` | Padded second key |
   | `GTM_CLIENT_CONTAINERS` | Client and container JSON mapping from Local setup |

5. Verify that `GET /health` returns `ok` and that `GET /.well-known/oauth-protected-resource/mcp` returns OAuth metadata for the public MCP URL. Add `https://gtm-mcp.realdo.tech/mcp` as an OAuth MCP connection in ChatGPT. Sign in as the configured operator and call `get_live_version` for Kaavyaratna.
6. Add additional client aliases when their GTM containers are ready. Access is shared across the aliases by the configured operator, and Google must grant that account read access to each container.

The service requests `openid`, `https://www.googleapis.com/auth/userinfo.email`, and `https://www.googleapis.com/auth/tagmanager.readonly`. The identity scopes verify the operator. The GTM scope limits the API access to reading.

## Future editing

When editing is introduced, add a dedicated write service with an edit-scoped credential. Start with a specific operation such as pausing a legacy conversion tag in a named workspace. Generate a diff identifying the client, container, workspace, tag, and fingerprint. Apply only the approved payload after rechecking the fingerprint and workspace. Record approval and outcome. Use GTM UI publish initially. Version creation and publishing can be added as separate capabilities after the workspace workflow is tested.

For Ads editing, use an independent write service and approve each client/customer, conversion action and proposed change. GTM and Ads changes run independently, so verify each result and surface partial success when one side fails.
