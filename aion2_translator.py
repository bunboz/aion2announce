"""Phan toi thieu patchbot.py can khi chay tren GitHub Actions (key lay tu Secrets)."""
import os, time

DEFAULT = {"gemini_key": "", "gemini_model": "gemini-2.5-flash"}


def load_cfg():
    return {"gemini_key": os.environ.get("GEMINI_KEY", "").strip()}


def gem_gen(key, model, contents, config):
    from google import genai
    client, last = genai.Client(api_key=key), None
    for i, mdl in enumerate((model, model, "gemini-3.5-flash-lite")):
        try:
            return client.models.generate_content(model=mdl, contents=contents, config=config)
        except Exception as e:
            if getattr(e, "code", None) in (500, 503, 504) or "UNAVAILABLE" in str(e):
                last = e
                time.sleep(2 * (i + 1))
                continue
            raise
    raise last
