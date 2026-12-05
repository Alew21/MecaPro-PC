"""Asistente IA: Google Gemini (nivel gratuito) o Claude (API de Anthropic). Solo usa la biblioteca estándar."""
from __future__ import annotations

import base64
import json
import ssl
import urllib.error
import urllib.request

SYSTEM = ("Eres MecaPro, asistente experto en ingeniería mecánica, mantenimiento industrial, confiabilidad (RCM, RCA, "
          "AMEF), lubricación, vibraciones, hidráulica y diseño de elementos de máquinas (Shigley, normas ISO). Responde "
          "siempre en español, con pasos claros, fórmulas cuando ayuden, unidades del SI y advertencias de seguridad "
          "cuando correspondan. Si faltan datos, dilo y propone valores típicos.")


class AIError(Exception):
    pass


def _post(url, payload, headers, timeout=90):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(body).get("error", {})
            msg = msg.get("message", body) if isinstance(msg, dict) else str(msg)
        except ValueError:
            msg = body[:300]
        hint = ""
        if e.code in (401, 403):
            hint = " Revisa la clave en Ajustes."
        elif e.code == 429:
            hint = " Límite gratuito alcanzado; espera un minuto o cambia de modelo."
        raise AIError(f"Error {e.code}: {msg}{hint}") from None
    except urllib.error.URLError as e:
        raise AIError(f"Sin conexión: {e.reason}") from None


def ask(settings, history, image_bytes=None, image_mime="image/jpeg"):
    """history: lista de {"role": "user"|"assistant", "text": str}. Devuelve el texto de respuesta."""
    prov = settings.get("proveedor", "gemini")
    if prov == "claude":
        key = settings.get("claude_key", "").strip()
        if not key:
            raise AIError("Falta la clave de Claude. Agrégala en Ajustes (platform.claude.com → API keys).")
        msgs = []
        for i, h in enumerate(history):
            content = [{"type": "text", "text": h["text"]}]
            if image_bytes and i == len(history) - 1 and h["role"] == "user":
                content.insert(0, {"type": "image", "source": {"type": "base64", "media_type": image_mime,
                                                               "data": base64.b64encode(image_bytes).decode()}})
            msgs.append({"role": h["role"], "content": content})
        data = _post("https://api.anthropic.com/v1/messages",
                     {"model": settings.get("modelo_claude") or "claude-sonnet-5-5", "max_tokens": 2048,
                      "system": SYSTEM, "messages": msgs},
                     {"x-api-key": key, "anthropic-version": "2023-06-01"})
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()

    key = settings.get("gemini_key", "").strip()
    if not key:
        raise AIError("Falta la clave de Gemini (gratis en aistudio.google.com → Get API key). Agrégala en Ajustes.")
    contents = []
    for i, h in enumerate(history):
        parts = [{"text": h["text"]}]
        if image_bytes and i == len(history) - 1 and h["role"] == "user":
            parts.insert(0, {"inline_data": {"mime_type": image_mime, "data": base64.b64encode(image_bytes).decode()}})
        contents.append({"role": "user" if h["role"] == "user" else "model", "parts": parts})
    model = settings.get("modelo_gemini") or "gemini-3.8-flash"
    data = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                 {"system_instruction": {"parts": [{"text": SYSTEM}]}, "contents": contents,
                  "generationConfig": {"temperature": 0.4, "maxOutputTokens": 2048}},
                 {"x-goog-api-key": key})
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]).strip()
    except (KeyError, IndexError):
        raise AIError("La IA no devolvió texto (posible bloqueo de contenido).") from None
