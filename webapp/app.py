#!/usr/bin/env python3
"""Local web interface: describe a song's tone, get a MK300 .dzh preset.

Calls the Claude API (ANTHROPIC_API_KEY must be set in the environment) to
translate a free-text description into a tone spec (docs/tone_spec_schema.md),
then runs the same generator used by tools/generate_preset.py.

Usage:
    python webapp/app.py
    (then open http://127.0.0.1:5000)
"""
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from mk300tools.prompt import build_system_prompt  # noqa: E402
from generate_preset import DEFAULT_BASE, generate  # noqa: E402
from mk300tools import save  # noqa: E402

app = Flask(__name__)

MODEL = "claude-sonnet-5"
SYSTEM_PROMPT = build_system_prompt()


def get_api_key() -> str | None:
    """os.environ first; falls back to the persisted Windows user/machine
    env var, since a `setx`-set value isn't visible to processes whose
    parent started before the change (common right after `setx` + closing
    just one terminal, without a full logon/session refresh)."""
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
    return render_template("index.html")


@app.route("/api/generate", methods=["POST"])
def api_generate():
    description = (request.get_json(silent=True) or {}).get("description", "").strip()
    if not description:
        return jsonify({"error": "Descreva o timbre ou a música primeiro."}), 400

    api_key = get_api_key()
    if not api_key:
        return jsonify({"error": "ANTHROPIC_API_KEY não configurada no ambiente."}), 500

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
    app.run(debug=True, port=5000)
