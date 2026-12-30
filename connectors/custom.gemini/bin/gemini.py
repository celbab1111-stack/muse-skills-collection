#!/usr/bin/env python3
"""Call the Gemini API with the registered custom.gemini credential.

The real API key lives in the registered connection and is never read here.
Each call fetches an ``hsurr:`` surrogate from authd and places it where the
provider reads the key (``X-Goog-Api-Key`` header). The egress layer swaps
the surrogate for the real key on approved requests to the registered host.

Commands:
  models                 List available models (harmless read).
  generate <prompt>      Generate text with a model (default gemini-3.8-flash).
  run-cli <args...>      Run the official gemini-api CLI with a per-invocation
                         surrogate in GEMINI_API_KEY. Nothing is persisted.
"""

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (
    add_surrogate_to_request,
    dynamic_credential_entry,
    read_json_response,
)

BASE = "https://generativelanguage.googleapis.com/v1beta"
ALLOWED_HOSTS = ["generativelanguage.googleapis.com"]
CREDENTIAL = "custom.gemini"
CLI = "/usr/local/bin/gemini-api"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def _open(request, data=None, timeout=60):
    opener = urllib.request.build_opener(NoRedirect())
    return opener.open(request, data=data, timeout=timeout)


def _read_error(err):
    try:
        payload = json.loads(err.read().decode("utf-8"))
    except Exception:
        print(f"HTTP {err.code}: {err.reason}", file=sys.stderr)
        return 1
    detail = payload.get("error", {})
    print(f"HTTP {err.code}: {detail.get('message', payload)}", file=sys.stderr)
    return 1


def cmd_models():
    request = urllib.request.Request(f"{BASE}/models")
    add_surrogate_to_request(request, CREDENTIAL, allowed_hosts=ALLOWED_HOSTS)
    try:
        response = _open(request, timeout=30)
    except urllib.error.HTTPError as err:
        return _read_error(err)
    with response:
        payload = read_json_response(response)
    models = payload.get("models", [])
    for model in models:
        print(model.get("name", ""))
    print(f"total: {len(models)}", file=sys.stderr)


def cmd_generate(argv):
    prompt = " ".join(argv)
    if not prompt:
        print("usage: gemini.py generate <prompt>", file=sys.stderr)
        return 2
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
    body = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{BASE}/models/{model}:generateContent",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    add_surrogate_to_request(request, CREDENTIAL, allowed_hosts=ALLOWED_HOSTS)
    try:
        response = _open(request, timeout=60)
    except urllib.error.HTTPError as err:
        return _read_error(err)
    with response:
        payload = read_json_response(response)
    if "error" in payload:
        err = payload["error"]
        print(f"error {err.get('code')}: {err.get('message')}", file=sys.stderr)
        return 1
    texts = []
    for candidate in payload.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            if "text" in part:
                texts.append(part["text"])
    print("".join(texts))
    return 0


def cmd_generate_image(argv):
    """generate-image <path-gambar> <prompt...> — vision, kunci tetap di vault."""
    import base64
    import mimetypes

    if len(argv) < 2:
        print("usage: gemini.py generate-image <path> <prompt>", file=sys.stderr)
        return 2
    path, prompt = argv[0], " ".join(argv[1:])
    with open(path, "rb") as fh:
        data = base64.b64encode(fh.read()).decode("ascii")
    mime = mimetypes.guess_type(path)[0] or "image/png"
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
    body = json.dumps({"contents": [{"parts": [
        {"text": prompt},
        {"inline_data": {"mime_type": mime, "data": data}},
    ]}]}).encode("utf-8")
    request = urllib.request.Request(
        f"{BASE}/models/{model}:generateContent", data=body,
        headers={"Content-Type": "application/json"}, method="POST")
    add_surrogate_to_request(request, CREDENTIAL, allowed_hosts=ALLOWED_HOSTS)
    try:
        response = _open(request, timeout=120)
    except urllib.error.HTTPError as err:
        return _read_error(err)
    with response:
        payload = read_json_response(response)
    if "error" in payload:
        err = payload["error"]
        print(f"error {err.get('code')}: {err.get('message')}", file=sys.stderr)
        return 1
    texts = [part["text"] for cand in payload.get("candidates", [])
             for part in cand.get("content", {}).get("parts", []) if "text" in part]
    print("".join(texts))
    return 0


def cmd_run_cli(argv):
    if not argv:
        print("usage: gemini.py run-cli <gemini-api args...>", file=sys.stderr)
        return 2
    entry = dynamic_credential_entry(CREDENTIAL)
    surrogate = str(entry["surrogate"]).strip()
    # The surrogate is short lived and is passed only to this one child
    # process. It is never written to the CLI config file or to disk, and
    # it is not the real key: the egress layer swaps it on the way out.
    env = dict(os.environ)
    env["GEMINI_API_KEY"] = surrogate
    result = subprocess.run([CLI, *argv], env=env)
    return result.returncode


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    command, rest = argv[0], argv[1:]
    if command == "models":
        cmd_models()
        return 0
    if command == "generate":
        return cmd_generate(rest)
    if command == "generate-image":
        return cmd_generate_image(rest)
    if command == "run-cli":
        return cmd_run_cli(rest)
    print(f"unknown command: {command}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
