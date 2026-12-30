# Firecrawl

- `custom.firecrawl` connects Muse to Firecrawl through its REST API on `api.firecrawl.dev`. It authenticates with the registered `api_key` credential sent as a bearer header.

- Helpers live in `~/workspace/custom-connectors/custom.firecrawl/bin/`. `firecrawl.py` scrapes a page to markdown and reads remaining credits.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect.

```json
{
  "provider": "firecrawl",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.firecrawl.dev"]
}
```

- Prove access with a harmless read before the first change in a conversation.

```text
python3 ~/workspace/custom-connectors/custom.firecrawl/bin/firecrawl.py credits
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement matches. Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Scrape a page

- Scrape one URL to markdown. This spends credits.

```text
python3 ~/workspace/custom-connectors/custom.firecrawl/bin/firecrawl.py scrape https://example.com
```

- Verified 2026-12-30: HTTP 200, `success: true`, markdown returned for example.com.

## Read credits

- Read remaining credits. This operation only reads data.

```text
python3 ~/workspace/custom-connectors/custom.firecrawl/bin/firecrawl.py credits
```

- Verified 2026-12-30: HTTP 200, remainingCredits 2024, planCredits 1000, billing period ends 2027-01-30.
