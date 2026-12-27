"""Client goi model qua OpenCode Go (OpenAI-compatible) cho patchbot.

Can bien moi truong OPENCODE_API_KEY (OpenCode Go key). Tuy chon:
OPENCODE_BASE (mac dinh https://opencode.ai/inference/go/openai/v1),
OPENCODE_MODEL (mac dinh deepseek-v4.1-flash-fast).
"""
import base64, json, os, urllib.error, urllib.request

DEFAULT = {
    "oa_key": "",
    "oa_base": "https://opencode.ai/inference/go/openai/v1",
    "oa_model": "deepseek-v4.1-flash-fast",
}
SESSION = "aion2-patchbot"
UA = "aion2announce/1.0"


def load_cfg():
    return {
        "oa_key": (os.environ.get("OPENCODE_API_KEY") or os.environ.get("OPENCODE_GO_KEY") or "").strip(),
        "oa_base": (os.environ.get("OPENCODE_BASE") or DEFAULT["oa_base"]).strip().rstrip("/"),
        "oa_model": (os.environ.get("OPENCODE_MODEL") or DEFAULT["oa_model"]).strip(),
    }


class Reply:
    def __init__(self, text):
        self.text = text


def llm_gen(key, base, model, system, parts, max_tokens=24000):
    """parts: list cua str (text) hoac tuple ("image", mime, bytes). Tra ve object co .text."""
    content = []
    for part in parts:
        if isinstance(part, str):
            if part:
                content.append({"type": "text", "text": part})
        else:
            _, mime, data = part
            url = "data:%s;base64,%s" % (mime, base64.b64encode(data).decode("ascii"))
            content.append({"type": "image_url", "image_url": {"url": url}})
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": content})
    body = json.dumps({"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0}).encode("utf-8")
    req = urllib.request.Request(base + "/chat/completions", data=body, headers={
        "Content-Type": "application/json", "Accept": "application/json", "Authorization": "Bearer " + key,
        "User-Agent": UA, "x-opencode-session": SESSION})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            j = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError("%s %s" % (e.code, e.read().decode("utf-8", "replace")[:300]))
    msg = (j.get("choices") or [{}])[0].get("message") or {}
    return Reply((msg.get("content") or "").strip())
