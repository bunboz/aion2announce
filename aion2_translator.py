"""Phan toi thieu patchbot.py can khi chay tren GitHub Actions (key lay tu Secrets)."""
import os, time

DEFAULT = {"gemini_key": "", "gemini_model": "gemini-2.5-flash"}


def load_cfg():
    return {"gemini_key": os.environ.get("GEMINI_KEY", "").strip()}


def gem_gen(key, model, contents, config):
    """Thu lan luot cac model: key moi khong con duoc dung 2.5 (404), hoac model dang qua tai."""
    from google import genai
    client, last = genai.Client(api_key=key), None
    for i, mdl in enumerate((model, "gemini-3.5-flash", "gemini-3.5-flash-lite")):
        try:
            r = client.models.generate_content(model=mdl, contents=contents, config=config)
            print("model:", mdl, flush=True)
            return r
        except Exception as e:
            if getattr(e, "code", None) not in (404, 429, 500, 503, 504):
                raise
            print(mdl, "loi", e.code, flush=True)
            if last is None or e.code != 404:   # giu loi "qua tai" de patchbot cho roi thu lai
                last = e
            time.sleep(2 * (i + 1))
    raise last
