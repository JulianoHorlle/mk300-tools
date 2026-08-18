#!/usr/bin/env python3
"""Web interface: describe a song's tone, get a MK300 .dzh preset.

Calls the Claude API (ANTHROPIC_API_KEY must be set in the environment) to
translate a free-text description into a tone spec (docs/tone_spec_schema.md),
then runs the same generator used by tools/generate_preset.py.

Local dev:
    python webapp/app.py
    (then open http://127.0.0.1:5000)

Production (e.g. Render — see render.yaml): served via gunicorn, which
imports the `app` object directly and never runs the __main__ block below.
"""
import io
import json
import os
import re
import secrets
import sys
import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from mk300tools.prompt import build_system_prompt  # noqa: E402
from generate_preset import DEFAULT_BASE, generate  # noqa: E402
from mk300tools import save  # noqa: E402

app = Flask(__name__)
limiter = Limiter(get_remote_address, app=app, default_limits=[])

MODEL = "claude-sonnet-5"
SYSTEM_PROMPT = build_system_prompt()
MAX_DESCRIPTION_CHARS = 1000

# Requests/hour applied to the generation endpoint regardless of whether a
# password is set, as a hard cap on worst-case API spend if a password
# leaks or the site runs open (ACCESS_PASSWORD unset).
GENERATE_RATE_LIMIT = os.environ.get("GENERATE_RATE_LIMIT", "20 per hour")


def get_api_key() -> str | None:
    """os.environ first; falls back to the persisted Windows user/machine
    env var, since a `setx`-set value isn't visible to processes whose
    parent started before the change (common right after `setx` + closing
    just one terminal, without a full logon/session refresh). The Windows
    fallback is a no-op on any other platform (e.g. Render's Linux)."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    if sys.platform != "win32":
        return None
    import subprocess
    for scope in ("User", "Machine"):
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f"[System.Environment]::GetEnvironmentVariable('ANTHROPIC_API_KEY','{scope}')"],
                capture_output=True, text=True, timeout=10,
            )
            value = result.stdout.strip()
            if value:
                return value
        except Exception:  # noqa: BLE001
            pass
    return None


def check_access_password(request) -> bool:
    """True if access is allowed. If ACCESS_PASSWORD isn't configured, the
    site is open to anyone — fine for local-only use, not for a public
    deploy (set ACCESS_PASSWORD before hosting this publicly)."""
    expected = os.environ.get("ACCESS_PASSWORD")
    if not expected:
        return True
    provided = (request.get_json(silent=True) or {}).get("password", "")
    return secrets.compare_digest(provided, expected)


def _extract_json(text: str) -> dict:
    """Claude is asked to answer with pure JSON, but strip a markdown code
    fence defensively in case one slips in."""
    stripped = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", stripped, re.DOTALL)
    if match:
        stripped = match.group(1)
    return json.loads(stripped)


@app.route("/")
def index():
    return render_template("index.html", password_required=bool(os.environ.get("ACCESS_PASSWORD")))


@app.route("/api/generate", methods=["POST"])
@limiter.limit(GENERATE_RATE_LIMIT)
def api_generate():
    if not check_access_password(request):
        return jsonify({"error": "Senha incorreta."}), 401

    description = (request.get_json(silent=True) or {}).get("description", "").strip()
    if not description:
        return jsonify({"error": "Descreva o timbre ou a música primeiro."}), 400
    if len(description) > MAX_DESCRIPTION_CHARS:
        return jsonify({"error": f"Descrição muito longa (máximo {MAX_DESCRIPTION_CHARS} caracteres)."}), 400

    api_key = get_api_key()
    if not api_key:
        return jsonify({"error": "ANTHROPIC_API_KEY não configurada no servidor."}), 500

    import anthropic
    client = anthropic.Anthropic(api_key=api_key)

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": description}],
        )
        raw_text = "".join(block.text for block in response.content if block.type == "text")
        spec = _extract_json(raw_text)
    except json.JSONDecodeError:
        return jsonify({"error": "A IA não respondeu com um JSON válido.", "raw": raw_text}), 502
    except Exception as exc:  # noqa: BLE001 — surface any API error to the UI
        return jsonify({"error": f"Erro ao chamar a IA: {exc}"}), 502

    try:
        preset = generate(spec, DEFAULT_BASE)
    except (ValueError, KeyError) as exc:
        return jsonify({"error": f"O JSON gerado não pôde ser aplicado: {exc}", "spec": spec}), 422

    fd, tmp_name = tempfile.mkstemp(suffix=".dzh")
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        save(tmp_path, preset)
        buffer = io.BytesIO(tmp_path.read_bytes())
    finally:
        tmp_path.unlink()
    buffer.seek(0)

    filename = f"{preset.name or 'preset'}.dzh".replace("/", "-")
    response = send_file(
        buffer,
        mimetype="application/octet-stream",
        as_attachment=True,
        download_name=filename,
    )
    response.headers["X-Tone-Spec"] = json.dumps(spec, ensure_ascii=True)
    return response


if __name__ == "__main__":
    if not get_api_key():
        print("AVISO: ANTHROPIC_API_KEY não encontrada (nem no ambiente, nem no registro do Windows).")
    if not os.environ.get("ACCESS_PASSWORD"):
        print("AVISO: ACCESS_PASSWORD não definida — o site fica aberto pra qualquer um (ok pra uso local).")
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="127.0.0.1", port=port)
