"""Chay bot tren GitHub: danh sach bai da gui nam trong seen.json (webhook KHONG bao gio ghi vao repo)."""
import json, os, sys

import patchbot as p

hook = os.environ.get("DISCORD_WEBHOOK", "").strip()
if not hook or not (os.environ.get("OPENCODE_API_KEY", "").strip() or os.environ.get("OPENCODE_GO_KEY", "").strip()):
    sys.exit("Thieu secret OPENCODE_API_KEY hoac DISCORD_WEBHOOK (Settings > Secrets and variables > Actions).")
if not hook.startswith("https://discord.com/api/webhooks/"):
    sys.exit("DISCORD_WEBHOOK khong phai link webhook Discord.")
p.save(p.CFG, {"webhook": hook, "seen": p.load("seen.json", [])})
try:
    p.main([])
finally:
    with open("seen.json", "w", encoding="utf-8") as f:
        json.dump(p.load(p.CFG, {}).get("seen", []), f, indent=1)
