# FreeAI

- `custom.freeai` connects Muse to FreeAI (freeai.com), a free coding agent run by Keak AI through Cheaper Inference. It authenticates with the registered `api_key` credential and calls only `www.freeai.com`.

- The account is the user's Cheaper Inference account `celbab1111` (Personal Free, member since 13 Dec 2026). The stored token is named `muse-router`, created 13 Dec 2026 at https://www.freeai.com/settings/api with the user's approval.

- Helpers live in `~/workspace/custom-connectors/custom.freeai/bin/`. `freeai.py` sends one chat completion and prints the reply text.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "freeai",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["www.freeai.com"]
}
```

- Prove access with a harmless call before relying on it:

```text
python3 ~/workspace/custom-connectors/custom.freeai/bin/freeai.py ask "Jawab satu kata saja: Halo"
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Ask a chat completion

- Send one prompt to the OpenAI-compatible endpoint `https://www.freeai.com/api/v1/chat/completions` with model `auto/coding:free`. The reply text goes to stdout and the answering model plus latency go to stderr.

```text
python3 ~/workspace/custom-connectors/custom.freeai/bin/freeai.py ask "<prompt>"
```

- Verified live 13 Dec 2026 17:10 WIB. The prompt "Jawab satu kata saja: Halo" returned "Halo" from model `nemotron-3.5-lightning-free` in 37.2 seconds.

- The router calls this helper through the `connector_wrapper` adapter. FreeAI is priority 19 in `~/workspace/tools/ai-free-router/providers.json`, the last fallback among active providers.

## Recover from errors

- HTTP 401 or 403 means the token was rejected or revoked. Confirm the helper attached the credential, then reconnect with the details above. The user can revoke the `muse-router` token alone at https://www.freeai.com/settings/api.

- HTTP 429 means the 100 requests per minute account limit was hit. Wait and let the router fall back to another provider.

- A slow reply is normal here. The first verified call took 37.2 seconds because routing runs on free tiers of other providers and switches models when they are busy.

## Limits

- The settings page states 100 requests a minute per account and no daily cap. The daily cap claim is untested beyond two web prompts and one API call.

- The answering model changes between calls and its quality is inconsistent. A web test on 13 Dec 2026 produced complete code from `muse-ember-1.1` and then a SyntaxError from `nemotron-3.5-lightning-free` on the follow-up edit. Verify every output before use.

- Prompts go to free-tier providers and some may train on them. Never send sensitive personal data, credentials, or identity documents through this connector.

- GitHub is not connected to the FreeAI account. Do not connect it or open pull requests without the user's explicit approval for that specific step.

- Full analysis: `~/workspace/research/freeai-com-analisis-2026-12-13.md`.

## Related skills

- [ai-free-router](~/workspace/custom-skills/ai-free-router/SKILL.md)

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
