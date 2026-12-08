"""Theo doi bang tin AION 2 Dai Loan, dich bai cap nhat sang tieng Viet va gui vao Discord (webhook).

  python patchbot.py --preview   dich bai cap nhat moi nhat ra file .txt, KHONG gui
  python patchbot.py             kiem tra bai moi, dich va gui (lan dau chi ghi nho bai cu)
"""
import io, json, os, re, sys, time, urllib.request

import aion2_translator as app

API = "https://api-tw-community.ncsoft.com/aion2_tw/board/cm_story_zh"
VIEW = "https://tw.ncsoft.com/aion2/board/cm_story/view?articleId="
HEAD = {"User-Agent": "Mozilla/5.0", "Referer": "https://tw.ncsoft.com/"}
DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Aion2ChatTranslator")
CFG = os.path.join(DIR, "patchbot.json")      # {"webhook": "...", "seen": [...]}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patch_notes")
HAN = re.compile(r"[㐀-鿿]")
# Ten da kiem chung (nguoi dung xac nhan, hoac doi chieu questlog ban KR/TW)
THAI = re.compile(r"[฀-๿가-힣]+")   # chu Thai / chu Han Quoc lot vao
# Ten da kiem chung (nguoi dung xac nhan, hoac doi chieu questlog ban KR/TW)
FIXED = {"劍星": "Gladiator", "守護星": "Templar", "殺星": "Assassin", "弓星": "Ranger", "魔道星": "Sorcerer",
         "精靈星": "Spiritmaster", "治癒星": "Cleric", "護法星": "Chanter", "拳星": "Fighter",
         "永恆寶石": "Quna", "基納": "Kinah", "奧德能量": "Od", "超越": "Transcendence", "聖域": "Sanctuary",
         "諾伊蘭隱藏的遺產": "Noiran's Hidden Legacy", "穆斯費爾聖杯": "Chalice of Muspel", "樹古慶典": "Shugo Festa",
         "跌打損傷": "Wounded", "萎縮": "Shrink", "破碎": "Pulverize", "連環拳": "Chain Fist", "迴旋腳": "Sweeping Kick",
         "地面強擊": "Ground Smash", "巨大憤怒": "Massive Rage", "暴走": "Rampage",
         "延續的旅程": "pass năng lượng Od mới"}

PROMPT = """Đây là bài tin cập nhật của game AION 2 (server Đài Loan), nội dung nằm trong các ảnh, cắt liên tiếp từ trên xuống (có thể lặp vài dòng ở chỗ nối).
Hãy dịch TOÀN BỘ sang tiếng Việt cho người chơi Việt.

Quy tắc bắt buộc:
- Viết tiếng Việt CÓ DẤU đầy đủ. Không còn chữ Hán nào.
- Tên riêng (class, skill, dungeon, vật phẩm, hiệu ứng, pass, chế độ chơi): CHỈ dùng tên tiếng Anh trong BẢNG TÊN bên dưới.
  Tên không có trong bảng: không được tự đặt tên tiếng Anh và không dịch thành tên riêng; chỉ mô tả bằng tiếng Việt thường (ví dụ "một buff lửa", "pass năng lượng Od mới", "chế độ xâm nhập trong Shugo Festa").
- Tên pass, tên sự kiện không có trong bảng: bỏ hẳn tên, kể cả trong tiêu đề và trong ngoặc kép (không viết bản dịch của tên đó). Tiêu đề mục dùng đúng tên Anh trong bảng, không dịch tên dungeon.
- Trong phần class, mỗi dòng có dạng "Tên Skill: nội dung thay đổi". Không thêm nhãn kiểu "Kỹ năng khắc ấn", "chủ động/bị động".
- Mọi chữ Trung có trong bảng (kể cả hiệu ứng như 跌打損傷, 萎縮) PHẢI viết đúng tên Anh tương ứng, không dịch nghĩa. Đọc kỹ tên skill ở cột bên trái từng bảng.
- Dịch từng dòng một, giữ đúng mọi con số, ngày giờ, PVE hay PVP, tăng hay giảm, thêm hay bỏ. Không tóm lược mất ý, không thêm ý.
- Thuật ngữ: Damage Boost, Damage Tolerance, Front Attack, Back Attack, Block, Block Penetration, "khắc ấn" (烙印), "chuyên hóa" (特化).
- Dịch đủ MỌI mục của bài, kể cả mục sắp cập nhật (COMING SOON) và lịch áp dụng. Ngày viết dạng 16/12/2026.
- Bỏ phần lưu ý pháp lý cuối bài.
- Viết CHI TIẾT và DỄ HIỂU, câu ngắn, giọng tự nhiên như người chơi nói với nhau; không dịch kiểu từng chữ.
  Thay đổi con số thì viết "trước → sau" (ví dụ "hút máu 5% → 7%").
  Đầu mỗi dòng thay đổi class ghi [BUFF] (mạnh lên), [NERF] (yếu đi) hoặc [ĐỔI] (đổi cách hoạt động, hoặc không rõ mạnh hay yếu).
  Thuật ngữ khó thì giải thích ngắn trong ngoặc ở lần xuất hiện đầu. Không bịa thêm tác dụng mà bài không nói.
- Văn bản thuần: mở đầu bằng "TÓM TẮT NHANH" (3-6 gạch đầu dòng), sau đó từng mục có tiêu đề IN HOA; phần class chia theo từng class, mỗi skill một dòng. Không dùng bảng, không markdown.

BẢNG TÊN (chữ Trung = tên Anh):
"""

OCR = """Chép lại NGUYÊN VĂN toàn bộ chữ Trung trong các ảnh (cắt liên tiếp từ trên xuống; phần lặp ở chỗ nối chỉ chép một lần).
Không dịch, không tóm tắt, không sửa chữ. Giữ mọi con số. Mỗi mục một dòng.
Trong bảng thay đổi class, mỗi dòng viết: 【tên skill ở cột trái】 nội dung cột phải. Nhiều skill chung một ô thì viết 【tên 1】【tên 2】.
Tên riêng trong câu giữ nguyên dấu 「」. Bỏ phần cảnh báo pháp lý."""


def names_in(zh, table):
    """Ten rieng co trong bai, tra tu bang (khong de AI tu chon)."""
    found, rest = [], zh
    for z, e in sorted(table.items(), key=lambda x: -len(x[0])):
        if z in rest:
            found.append((z, e))
            rest = rest.replace(z, " ")
    return found


def tidy(out):
    """Don chu la con sot: ten chua kiem chung trong ngoac thi ghi ro, khong de ngoac rong."""
    out = re.sub(r"[【\[「《][^】\]」》\n]*[㐀-鿿][^】\]」》\n]*[】\]」》]|\[\s*\]", "(tên xem trong bài gốc)", out)
    out = out.replace("Ma석", "Manastone").replace("Chén thánh Muspel", "Chalice of Muspel")
    out = THAI.sub("", HAN.sub("", out.replace("หลัง", " sau")))
    return re.sub(r"\b([A-Z][a-z]+) \(\1s?\)", r"\1", out)   # "Gladiator (Gladiator)"


def missing_dates(zh, out):
    """Ngay thang co trong bai goc nhung khong co trong phan chi tiet (sau muc tom tat)."""
    body = out.split("\n\n", 1)[-1]
    return sorted({f"{int(d)}/{int(m)}" for m, d in re.findall(r"(\d{1,2})\s*月\s*(\d{1,2})\s*日", zh)
                   if not re.search(rf"\b0?{int(d)}\s*(/|tháng)\s*0?{int(m)}\b", body)})


def http(url, data=None, headers=None, timeout=40):
    req = urllib.request.Request(url, data=data, headers={**HEAD, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, obj):
    os.makedirs(DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def skill_names():
    """Ten skill ban KR/TW (questlog.gg, en-nc/zh-nc), luu san trong names_twkr.json."""
    path = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "names_twkr.json")
    return {**load(path, {}), **FIXED}


def latest_updates():
    d = json.loads(http(API + "/article/search/moreArticle?isVote=false&moreSize=10&moreDirection=BEFORE&previousArticleId=0"))
    return [(a["id"], a["title"]) for a in d["contentList"] if "更新" in a["title"] and "新聞" in a["title"]]


def article_parts(aid):
    """-> (van ban, [anh JPEG da cat nho])"""
    from PIL import Image
    html = json.loads(http(f"{API}/article/{aid}"))["article"]["content"]["content"]
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()
    tiles = []
    for src in dict.fromkeys(re.findall(r'<img[^>]+src="(https://[^"]+playnccdn\.com/[^"]+)"', html)):
        im = Image.open(io.BytesIO(http(src))).convert("RGB")
        if im.height < 300:   # banner / duong ke
            continue
        for top in range(0, im.height, 1500):
            buf = io.BytesIO()
            tile = im.crop((0, top, im.width, min(im.height, top + 1600)))
            tile.resize((tile.width * 3 // 2, tile.height * 3 // 2), Image.LANCZOS).save(buf, "JPEG", quality=92)
            tiles.append(buf.getvalue())
    return text, tiles


def translate(aid, title, pics=None):
    from google import genai  # noqa: F401
    from google.genai import types
    cfg = {**app.DEFAULT, **app.load_cfg()}
    if not cfg.get("gemini_key"):
        raise RuntimeError("Chua co key Gemini (mo app > Cai dat).")
    text, tiles = article_parts(aid)
    table = skill_names()
    system = PROMPT + "\n".join(f"{z} = {e}" for z, e in table.items())
    parts = [types.Part.from_bytes(data=t, mime_type="image/jpeg") for t in tiles]
    parts.append(f"Tieu de: {title}\nChu trong bai (neu co): {text[:4000]}")
    def ask(contents, system):
        conf = types.GenerateContentConfig(system_instruction=system, max_output_tokens=24000, temperature=0,
                                           thinking_config=types.ThinkingConfig(thinking_budget=2048))
        for wait in (30, 90, 180, None):   # bot chay ngam: qua tai thi cho roi thu lai
            try:
                r = app.gem_gen(cfg["gemini_key"], cfg["gemini_model"], contents, conf)
                break
            except Exception as e:
                if wait is None or not any(x in str(e) for x in ("503", "UNAVAILABLE", "429", "500")):
                    raise
                print(f"Gemini dang ban, cho {wait}s...", flush=True)
                time.sleep(wait)
        out = (r.text or "").strip()
        if not out:
            raise RuntimeError("Gemini tra ve rong.")
        return out

    if pics is not None:
        pics += pictures(tiles, ask)
    zh = ask(parts[:-1] + [OCR], None)
    found = names_in(zh + text, table)
    must = "Tên riêng có trong bài này (dùng đúng, đủ, không thay bằng tên khác):\n" + "\n".join(f"{z} = {e}" for z, e in found)
    best = None
    skills = re.findall(r"【([^】]+)】", zh)
    for attempt in range(3):
        out = ask(parts + [must], system)
        left = len(HAN.findall(out))
        missing = [table[s.strip()] for s in skills if s.strip() in table and table[s.strip()] not in out]
        missing += ["mục ngày " + d for d in missing_dates(zh, out)]
        if best is None or (len(missing), left) < best[0]:
            best = ((len(missing), left), out, missing)
        if not missing and left <= 15:
            break
        print(f"Lan {attempt + 1}: con {left} chu Han, thieu: {missing}", flush=True)
        if not missing:
            break   # chi con sot chu Han: sua rieng ben duoi, khoi dich lai ca bai
        must += "\nBản trước còn thiếu: " + ", ".join(missing)
    _, out, missing = best
    for z, e in sorted(table.items(), key=lambda x: -len(x[0])):
        out = out.replace(z, e)
    if HAN.search(out) or THAI.search(out):
        out = ask(["Trong văn bản tiếng Việt sau còn sót vài chữ Trung, Hàn hoặc Thái. Thay mỗi cụm đó bằng mô tả tiếng Việt thường "
                   "(không đặt tên tiếng Anh). Giữ nguyên mọi phần khác, trả về toàn bộ văn bản.\n\n" + out], None)
    if len(HAN.findall(out)) > 15:
        raise RuntimeError("Ban dich con nhieu chu Han, khong gui. Thu lai sau.")
    if missing:
        out += "\n\nCẦN KIỂM TRA LẠI trong bài gốc (có thể thiếu): " + ", ".join(missing)
    out = tidy(out)
    out = re.sub(r"(?mi)^(\s*-?\s*)Kỹ năng (chủ động/bị động|khắc ấn)\s+(?=[A-Z(])", r"\1", out)
    return f"AION 2 (Đài Loan) - BẢN DỊCH CẬP NHẬT\nNguồn: {VIEW}{aid}\nBản dịch máy, hãy đối chiếu bài gốc.\n\n{out}\n"


PICK = """Tìm các HÌNH MINH HOẠ trong ảnh: ảnh chụp màn hình game, ảnh minh hoạ giao diện, tranh nhân vật hoặc ảnh bìa.
KHÔNG lấy bảng chữ, khung chữ, tiêu đề, biểu tượng nhỏ. Không có thì trả [].
Trả về JSON: [{"box_2d":[ymin,xmin,ymax,xmax],"vi":"chú thích tiếng Việt thật ngắn, không đặt tên riêng"}] (toạ độ 0-1000)."""


def pictures(tiles, ask, limit=4):
    """-> [(chu thich, JPEG)] cat tu bai goc. Loi o day khong duoc lam hong ban dich."""
    from PIL import Image
    from google.genai import types
    found = []
    for n, data in enumerate(tiles):
        try:
            raw = ask([types.Part.from_bytes(data=data, mime_type="image/jpeg"), PICK], None)
            im = Image.open(io.BytesIO(data))
            for item in json.loads(re.search(r"\[.*\]", raw, re.S).group(0)):
                y0, x0, y1, x1 = item["box_2d"]
                box = (x0 * im.width // 1000, y0 * im.height // 1000, x1 * im.width // 1000, y1 * im.height // 1000)
                cut_off = (y0 < 5 and n > 0) or (y1 > 995 and n < len(tiles) - 1)   # hinh bi cat o mep manh
                if box[2] - box[0] < im.width * 0.5 or box[3] - box[1] < 200 or cut_off:
                    continue
                buf = io.BytesIO()
                im.crop(box).save(buf, "JPEG", quality=88)
                found.append((tidy(str(item.get("vi", ""))), buf.getvalue()))
        except Exception as e:
            print("Bo qua hinh o manh", n + 1, "-", str(e)[:80], flush=True)
    return found[:limit]


def post(webhook, content, name, data, ctype):
    b = "----aion2patchbot"
    body = (f'--{b}\r\nContent-Disposition: form-data; name="payload_json"\r\n\r\n'
            f'{json.dumps({"content": content, "allowed_mentions": {"parse": []}})}\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="files[0]"; filename="{name}"\r\n'
            f'Content-Type: {ctype}\r\n\r\n').encode() + data + f"\r\n--{b}--\r\n".encode()
    http(webhook, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}", "User-Agent": "aion2-patchbot/1.0"})


def send(webhook, aid, text, pics=()):
    """Gui tom tat + file .txt day du vao kenh Discord."""
    m = re.search(r"TÓM TẮT NHANH.*?(?=\n\n|\Z)", text, re.S | re.I)
    msg = f"📢 **AION 2 TW có bản cập nhật mới**\n<{VIEW}{aid}>\n\n{(m.group(0) if m else '')}"[:1900]
    post(webhook, msg, "aion2_cap_nhat.txt", text.encode("utf-8-sig"), "text/plain; charset=utf-8")
    for i, (caption, data) in enumerate(pics, 1):
        time.sleep(1)   # tranh gioi han toc do cua Discord
        try:
            post(webhook, f"🖼️ {caption}"[:300], f"minh_hoa_{i}.jpg", data, "image/jpeg")
        except Exception as e:   # chu da gui roi, khong gui lai ca bai vi mot tam hinh
            print("Khong gui duoc hinh", i, "-", e, flush=True)


def write_txt(aid, text):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{aid}.txt")
    with open(path, "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(text)
    return path


def main(argv):
    posts = latest_updates()
    if "--preview" in argv:
        aid, title = posts[0]
        print("Da luu:", write_txt(aid, translate(aid, title)))
        return
    cfg = load(CFG, {})
    hook = cfg.get("webhook", "").strip()
    if not hook.startswith("https://discord.com/api/webhooks/"):
        cfg.setdefault("webhook", "")
        save(CFG, cfg)
        print("Chua co webhook. Dan URL webhook cua kenh Discord vao:", CFG)
        return
    if "seen" not in cfg:  # lan dau: khong do ca dong bai cu vao kenh
        cfg["seen"] = [a for a, _ in posts]
        save(CFG, cfg)
        print("Da ghi nho", len(posts), "bai cu. Tu gio co bai moi se gui.")
        return
    for aid, title in reversed(posts):
        if aid in cfg["seen"]:
            continue
        pics = []
        text = translate(aid, title, pics)
        write_txt(aid, text)
        send(hook, aid, text, pics)
        cfg["seen"] = (cfg["seen"] + [aid])[-50:]
        save(CFG, cfg)
        print("Da gui:", aid)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as e:   # lan chay sau se thu lai bai chua gui
        print(time.strftime("%d/%m %H:%M"), "LOI:", app.friendly(e) if hasattr(app, "friendly") else e)
        sys.exit(1)
