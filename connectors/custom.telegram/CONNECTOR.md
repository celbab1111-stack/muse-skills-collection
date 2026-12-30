# Telegram

- `custom.telegram` connects Muse to Telegram through its Bot API. It authenticates with the registered `api_key` credential and calls only `api.telegram.org`.

- Helpers live in `~/workspace/custom-connectors/custom.telegram/bin/telegram.py`. It supports `getMe`, `getUpdates` and `sendMessage`.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "telegram",
  "auth_scheme": "api_key",
  "placement": "url_path_segment:/bot{}",
  "api_hosts": ["api.telegram.org"]
}
```

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.telegram/bin/telegram.py getMe
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Check the bot

- `getMe` returns the bot profile when the token is valid. It reads data and changes nothing.

```text
python3 ~/workspace/custom-connectors/custom.telegram/bin/telegram.py getMe
```

- On 2026-11-15 at 11:30 WIB and again at 11:32 WIB, `getMe` returned HTTP 404 `{"ok":false,"error_code":404,"description":"Not Found"}`. Diagnosis 24 Nov 2026 ~22:47 WIB proved the stored token was VALID all along: a probe with a bogus well-formed token returns 401, while an empty or `hsurr:`-shaped token returns 404 — and the helper was sending exactly that shape. Root cause was in the helper, not the token: `dynamic_credentials.url_with_surrogate_path_segment` runs `urllib.parse.quote(surrogate, safe="")`, turning `hsurr:...` into `hsurr%3A...`, which authd/Sentinel does not recognise, so the real token was never swapped in. Fixed the same night by building the URL with the raw surrogate (`/bot{surrogate}/getMe`, colon unencoded, as real Telegram tokens are sent). After the fix `getMe` returns HTTP 200: bot **@Musepredictbot**, id 9078424198, first name "Crptopredic". `getUpdates` also works (empty result 24 Nov 22:47 WIB — nobody has messaged the bot yet, so no chat id is known).

## Read updates

- `getUpdates` lists recent messages to the bot, including the chat id needed to send a message. It reads data and changes nothing.

```text
python3 ~/workspace/custom-connectors/custom.telegram/bin/telegram.py getUpdates
```

- Works since the 24 Nov fix. Still returns an empty `result` as of 24 Nov 23:35 WIB even after the user tapped "already /started" — `getWebhookInfo` shows no webhook set and `pending_update_count` 0, so genuinely no message has reached the bot yet. A `/start` (or any text) sent to @Musepredictbot should appear here; until then there is no chat id to send to.

## Send a message

- `sendMessage` sends text to one chat id. It changes data in Telegram.

```text
python3 ~/workspace/custom-connectors/custom.telegram/bin/telegram.py sendMessage --chat-id <id> --text "pesan"
```

- Verified 24 Nov 2026 23:39 WIB: test message delivered, then a fresh scan sent 21/21 strong signals to the user's chat (Bronds @SIGMA393). Sending works through the fixed helper; `muse_tools.py scan-send` marks sent rows in `state/crypto.db` so repeats are deduped.

## Recover from errors

- 404 Not Found means the request path is wrong or the token is malformed. Check that the path is `https://api.telegram.org/bot<token>/getMe`, that the word `bot` appears once before the token, and that the token has no spaces, quotes or trailing newline.

- 401 Unauthorized means the token is wrong, truncated or revoked. Copy it again from BotFather under `/mybots`, then the bot, then API Token.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- This connector cannot read the stored token back. It can only use it through the surrogate exchange.

- Telegram Bot API rate limits apply. Send signals with a cooldown instead of sending every scan.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
