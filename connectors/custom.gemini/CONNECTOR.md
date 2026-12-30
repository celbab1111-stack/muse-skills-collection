# Gemini

- `custom.gemini` connects Muse to Gemini through the Gemini API on `generativelanguage.googleapis.com`.
- It authenticates with the registered `api_key` credential sent as the `X-Goog-Api-Key` header.
- Helpers live in `~/workspace/custom-connectors/custom.gemini/bin/`. `gemini.py` lists models, generates text and runs the official `gemini-api` CLI with a per-invocation surrogate.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect.

```json
{
  "provider": "gemini",
  "auth_scheme": "api_key",
  "placement": "custom_header:X-Goog-Api-Key",
  "api_hosts": ["generativelanguage.googleapis.com"]
}
```

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.gemini/bin/gemini.py models
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.
- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.
- Keep redirects disabled on authenticated requests.
- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.
- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## List models

- List the models the key can call and confirm the credential works.

```text
python3 ~/workspace/custom-connectors/custom.gemini/bin/gemini.py models
```

- The command prints one model name per line and a total on stderr. The verified call returned 50 models.
- This operation only reads data.

## Generate text

- Generate a short text answer with a model.

```text
python3 ~/workspace/custom-connectors/custom.gemini/bin/gemini.py generate "Say hello in exactly one word"
```

- The command prints only the generated text. Set `GEMINI_MODEL` to choose another model. The default is `gemini-3.8-flash`.
- The verified call with `gemini-3.5-flash-lite` returned `Hello.` and the call with `gemini-flash-lite-latest` returned `Hello`.
- This operation spends a small amount of quota on every call.

## Run the official CLI

- Run the official `gemini-api` CLI at `/usr/local/bin/gemini-api` with the stored credential.

```text
python3 ~/workspace/custom-connectors/custom.gemini/bin/gemini.py run-cli whoami
python3 ~/workspace/custom-connectors/custom.gemini/bin/gemini.py run-cli generate "Say hello in exactly one word" -m gemini-3.5-flash-lite --stream=false --output-format json
```

- The wrapper fetches a fresh surrogate for each invocation and passes it to the CLI as `GEMINI_API_KEY` for that process only. It never writes a key to the CLI config file.
- The verified `whoami` call showed the API key as set from the environment. The verified `generate` call returned a completed interaction with the text `Hello` and 8 total tokens.
- Do not run `gemini-api` directly without the wrapper. A direct call has no credential and fails with an authentication error.
- Do not run `gemini-api configure --api-key` with a surrogate. The surrogate is short lived and the config file must never hold a credential token.

## Recover from errors

- A 503 with high demand means the chosen model is busy. Wait a short time and retry, or switch to a lite model such as `gemini-3.5-flash-lite`.
- A 404 with no longer available means the chosen model is retired for new keys. Switch to the model the error message names, such as `gemini-3.8-flash`.
- A 401 or 403 means the credential was missing or rejected. Check that the helper attached the credential and that the host is registered.
- A timeout in the proxy tunnel is usually transient. Retry the same read once before investigating further.
- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- The official CLI binary is `gemini-api` version 0.5.0. The npm package `gemini-api-cli` is a different third party proof of concept and is not installed.
- The CLI reads its key from the environment through the wrapper. Its config file at `~/.config/gemini-api/config.yaml` holds no key.
- The `models` command in the helper lists the API models. The `gemini-api models` command in the CLI lists a curated offline catalog and the two lists differ.
- The default CLI model `gemini-4-hydrogen` returned high demand errors during verification. Lite models answered at once.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
