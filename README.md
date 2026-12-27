# AION 2 TW patch bot

Tu dong dich bai cap nhat AION 2 (Dai Loan) sang tieng Viet va gui vao Discord.

- Model: OpenCode Go, `deepseek-v4.1-flash-fast` (OpenAI-compatible). Co the doi bang bien `OPENCODE_MODEL`, `OPENCODE_BASE`.
- Can 2 secret: `OPENCODE_API_KEY`, `DISCORD_WEBHOOK`.
- Ten rieng, ten skill, ten vat pham: giu tieng Anh.
  Bang ten: `names_twkr.json` (skill), `names_items.json` (vat pham / he thong), `FIXED` trong `patchbot.py`.
- Lich tu dong trong `.github/workflows/patch.yml` dang tam tat; chay tay bang workflow_dispatch khi can dang tin.
