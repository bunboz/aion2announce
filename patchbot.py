"""Theo doi bang tin AION 2 Dai Loan, dich bai cap nhat sang tieng Viet va gui vao Discord (webhook).

  python patchbot.py --preview   dich bai cap nhat moi nhat ra file .txt, KHONG gui
  python patchbot.py             kiem tra bai moi, dich va gui (lan dau chi ghi nho bai cu)
"""
import io, json, os, re, sys, time, urllib.request

import aion2_translator as app

BASE = "https://api-tw-community.ncsoft.com/aion2_tw/board"
BOARDS = ("cm_story_zh", "update_zh")   # tin tuan [新聞] + bai cap nhat chi tiet [說明]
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
         "永恆寶石": "Quna", "基納": "Kinah", "奧德能量": "Od Energy",
         "遠征": "Conquest", "超越": "Transcendence", "聖域": "Sanctuary", "惡夢": "Nightmare",
         "諾伊蘭隱藏的遺產": "Noiran's Hidden Legacy", "穆斯費爾聖杯": "Chalice of Muspel", "樹古慶典": "Shugo Festa",
         "主神祈願": "Empyrean Prayer", "靈魂刻印": "Soul Sync", "強擊": "Double Chance",
         "傷害增幅": "Damage Boost", "傷害耐性": "Damage Tolerance", "武器傷害增幅": "Weapon Damage Boost",
         "刻印": "(Bound)",
         "跌打損傷": "Wounded", "萎縮": "Shrink", "破碎": "Pulverize", "連環拳": "Chain Fist", "迴旋腳": "Sweeping Kick",
         "地面強擊": "Ground Smash", "巨大憤怒": "Massive Rage", "暴走": "Rampage"}

PROMPT = """Đây là bài tin cập nhật của game AION 2 (server Đài Loan), nội dung nằm trong các ảnh, cắt liên tiếp từ trên xuống (có thể lặp vài dòng ở chỗ nối).
Hãy dịch TOÀN BỘ sang tiếng Việt cho người chơi Việt, theo kiểu THÔNG BÁO NGẮN GỌN, DỄ HIỂU, ĐẦY ĐỦ cho mọi người.

Quy tắc bắt buộc:
- Viết tiếng Việt CÓ DẤU đầy đủ. Không còn chữ Hán nào trong bản dịch.
- Tên riêng (class, skill, dungeon, vật phẩm, trang bị, tiền tệ, vật liệu, hiệu ứng, chế độ chơi, boss, NPC, địa danh): GIỮ NGUYÊN TIẾNG ANH theo BẢNG TÊN bên dưới. KHÔNG dịch tên riêng hay tên vật phẩm sang tiếng Việt, KHÔNG tự chế tên tiếng Anh mới.
- Tên vật phẩm (kể cả rương, vé, nguyên liệu, tiền, danh hiệu) luôn viết bằng tiếng Anh, kể cả trong danh sách phần thưởng. "(刻印)" trong tên vật phẩm viết là "(Bound)".
- Tên không có trong bảng: KHÔNG được tự chế tên tiếng Anh, KHÔNG phiên âm và KHÔNG dịch tên riêng sang tiếng Việt. Tên boss/NPC/địa danh không có trong bảng thì TUYỆT ĐỐI không viết tên riêng (kể cả phiên âm); chỉ ghi vai trò như "boss giữa", "boss cuối", "boss 1", "boss 2", "boss 3", "NPC". Nếu là vật phẩm thì ghi mô tả tiếng Việt ngắn trong ngoặc; nếu là skill/hệ thống thì dùng tên tiếng Anh chính thức của game nếu biết chắc, không chắc thì mô tả ngắn trong ngoặc.
- Giữ đúng ý khẳng định/phủ định và con số của bài gốc: "giữ nguyên" thì viết "giữ nguyên", "tăng" thì viết "tăng", "giảm" thì viết "giảm"; không tự đổi ý, không thêm hay bớt điều kiện.
- Tên pass/sự kiện không có trong bảng: bỏ hẳn tên riêng, chỉ gọi chung là "sự kiện Giáng Sinh", "Daeva Pass mới"... TUYỆT ĐỐI không dịch tên pass/sự kiện sang tiếng Việt và không đặt tên mới cho nó.
- Tiêu đề mục và tên chế độ/phó bản/hệ thống phải giữ đúng tên tiếng Anh trong bảng, không dịch sang tiếng Việt. Ví dụ: "CONQUEST: HOLLOW ARCANIS", "TRANSCENDENCE: FROST WIND CANYON", "EMPYREAN PRAYER: COMPASS", "NIGHTMARE", "RIFT OF TIME AND SPACE", "CLASS CHANGES", "OTHER CHANGES", "DAEVA PASS".
- Phần class: trình bày đúng theo MẪU CLASS bên dưới. Tên class chỉ viết tiếng Anh (viết "Gladiator", không viết "Đấu sĩ"). Không thêm nhãn kiểu "Kỹ năng khắc ấn", "chủ động/bị động".
- Mọi chữ Trung có trong bảng (kể cả hiệu ứng như 跌打損傷, 萎縮, 強擊) PHẢI viết đúng tên Anh tương ứng, không dịch nghĩa. Đọc kỹ tên skill ở cột bên trái từng bảng.
- Dịch từng dòng một, giữ đúng mọi con số, ngày giờ, PVE hay PVP, tăng hay giảm, thêm hay bỏ. Không tóm lược mất ý, không thêm ý.
- Thuật ngữ chỉ số: Damage Boost, Damage Tolerance, Weapon Damage Boost, Double Chance, Double Resist, Perfect Chance, Multi-Hit Chance, Endurance, Endurance Penetration, Regeneration, Front Attack, Back Attack, Block, Block Penetration, Stun, Taunt, Specialization, Stigma, Soul Sync.
- Dịch đủ MỌI mục của bài, kể cả mục sắp cập nhật (COMING SOON) và lịch áp dụng. Ngày viết dạng 16/12/2026.
- Bỏ phần lưu ý pháp lý cuối bài.
- Viết CHI TIẾT và DỄ HIỂU, câu ngắn, giọng tự nhiên như thông báo cho người chơi; không dịch kiểu từng chữ; giải thích ngắn trong ngoặc thuật ngữ khó ở lần xuất hiện đầu. Không bịa thêm tác dụng mà bài không nói.
- Đầu mỗi thay đổi class ghi một nhãn:
  [BUFF] CHỈ khi con số tăng giảm rõ ràng theo hướng có lợi (sát thương, hút máu, thời gian hiệu ứng có lợi tăng; hồi chiêu, tiêu hao giảm).
  [NERF] CHỈ khi con số tăng giảm rõ ràng theo hướng bất lợi.
  [ĐỔI] cho MỌI trường hợp còn lại: đổi hiệu ứng này sang hiệu ứng khác, thêm hoặc bỏ hiệu ứng, sửa lỗi, hình ảnh, âm thanh,
  vừa có phần lợi vừa có phần hại, hoặc bài không cho con số cũ và mới.
- Trong bảng gốc, MỖI dòng có mũi tên "→" là một cụm riêng: bên trái mũi tên là "Cũ", bên phải là "Mới".
  Chuyên hóa số 2 và số 5 là hai cụm khác nhau, mỗi cụm giữ đúng số của nó, không gộp. Đọc cả dòng nối tiếp bắt đầu bằng "→".
- Thay đổi mà bài cho biết trước và sau (con số hoặc hiệu ứng) thì viết 3 dòng, KHÔNG gộp vào một câu:
  [BUFF] Ground Smash
    Mới: hút máu 7%
    Cũ: hút máu 5%
  "Mới" chỉ ghi trạng thái mới, "Cũ" chỉ ghi trạng thái cũ. Chỉ nói "tăng X%" mà không có trước/sau thì viết một dòng. Bài không nói trước đó thế nào thì viết một dòng "[ĐỔI] Tên Skill: nội dung", không tự bịa phần Cũ.
  Một skill có nhiều thay đổi thì mỗi thay đổi một cụm riêng với nhãn riêng.

TRÌNH BÀY (bắt buộc):
- Văn bản thuần, KHÔNG dùng bảng, KHÔNG dùng markdown (không **, không #, không backtick).
- Mở đầu bằng dòng "TÓM TẮT NHANH", dưới đó 3-6 dòng bắt đầu bằng "- ", mỗi dòng một ý lớn, dễ hiểu cho người không đọc bản gốc.
- Sau đó đi lần lượt từng mục theo đúng thứ tự bài gốc. Mỗi mục có tiêu đề IN HOA trên một dòng riêng, cách mục trước bằng một dòng trống.
- Trong mỗi mục, mỗi ý một dòng bắt đầu bằng "- ". Ý phụ lùi vào 2 dấu cách, cũng bắt đầu bằng "- ". Không viết thành đoạn văn dài.
- Thông tin dạng thẻ/bảng trong bài gốc (cấp, chiến lực, số người, độ khó, số lần, thời gian, giá...) viết thành dòng "- Tên mục: giá trị", giữ đủ mọi giá trị, không bỏ sót.
- Phần class: mỗi class một dòng tên class (chỉ tên class, ví dụ "Gladiator"); dưới đó mỗi thay đổi một dòng theo MẪU CLASS.
- Phần sự kiện/pass: ghi rõ Thời gian, Giá, Điều kiện (nếu có); danh sách thưởng thì mỗi vật phẩm một dòng.

MẪU CLASS (bắt buộc; "Mới" và "Cũ" luôn nằm trên hai dòng riêng, không viết "từ A lên B" trong một câu):
Gladiator
[BUFF] Tên Skill: thời gian hiệu ứng
  Mới: 20 giây
  Cũ: 10 giây
[ĐỔI] Tên Skill: chuyên hóa số 2
  Mới: tàng hình 1 giây
  Cũ: khiên bằng 10% máu
[ĐỔI] Tên Skill: sửa lại âm thanh hiệu ứng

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


def labels(out):
    """Siet nhan bang code, khong tin AI: BUFF/NERF chi khi Moi/Cu khac nhau dung o con so."""
    def block(m):
        label, head, new, old = m.group(1), m.group(2), m.group(3).strip(), m.group(4).strip()
        if old.lower().startswith("không có"):   # khong co gi de so: gop thanh 1 dong
            return f"[{label}] {head}: {new}"
        words = lambda s: re.sub(r"[\d.,]+", "#", s.lower())
        if words(new) != words(old):
            label = "ĐỔI"
        return f"[{label}] {head}\n  Mới: {new}\n  Cũ: {old}"

    out = re.sub(r"\[(BUFF|NERF|ĐỔI)\] ([^\n]+)\n[ \t]*Mới:([^\n]*)\n[ \t]*Cũ:([^\n]*)", block, out)
    out = re.sub(r"(\[(?:BUFF|NERF|ĐỔI)\] [^\n]+)\n[ \t]*Mới:([^\n]*)(?!\n[ \t]*Cũ:)(?=\n|\Z)",
                 lambda m: f"{m.group(1)}: {m.group(2).strip()}", out)   # chi co "Moi": gop 1 dong
    return re.sub(r"(?mi)^\[(BUFF|NERF)\](?=[^\n]*(thêm hiệu ứng|bổ sung|thay đổi|chuyển))", "[ĐỔI]", out)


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
    """Ten skill (names_twkr.json) + ten vat pham/he thong (names_items.json) + FIXED."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return {**load(os.path.join(base, "names_twkr.json"), {}),
            **load(os.path.join(base, "names_items.json"), {}),
            **FIXED}


def item_names():
    """Ten trang bi, da, canh, ruong, vat pham (items_db.json + items_extra_db.json)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    out = {}
    for fn in ("items_db.json", "items_extra_db.json"):
        for x in load(os.path.join(base, fn), []):
            if isinstance(x, dict) and x.get("tw") and x.get("en"):
                out.setdefault(x["tw"], x["en"])
    return out


def all_names():
    return {**item_names(), **skill_names()}


def latest_updates():
    found = {}
    for board in BOARDS:
        d = json.loads(http(f"{BASE}/{board}/article/search/moreArticle?isVote=false&moreSize=10&moreDirection=BEFORE&previousArticleId=0"))
        for a in d.get("contentList") or []:
            if "更新" in a["title"] and "新聞" in a["title"]:
                ts = ((a.get("timestamps") or {}).get("postedEpoch")) or 0
                found[a["id"]] = (ts, a["id"], a["title"])
    return [(aid, title) for _, aid, title in sorted(found.values(), reverse=True)]


def article_page(aid):
    """-> (html, link bai goc)"""
    for board in BOARDS:
        art = json.loads(http(f"{BASE}/{board}/article/{aid}")).get("article")
        if art:
            pat = (art.get("categoryBoard") or {}).get("boardUrlPattern") or VIEW + "{articleId}"
            return art["content"]["content"], pat.replace("{articleId}", aid)
    raise RuntimeError(f"Khong tim thay bai {aid}")


def article_parts(aid):
    """-> (van ban, [anh JPEG da cat nho], link bai goc)"""
    from PIL import Image
    html, link = article_page(aid)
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
    return text, tiles, link


def translate(aid, title):
    cfg = {**app.DEFAULT, **app.load_cfg()}
    if not cfg.get("oa_key"):
        raise RuntimeError("Chua co OPENCODE_API_KEY (dat trong Secrets cua repo GitHub).")
    text, tiles, link = article_parts(aid)
    table = skill_names()
    lookup = all_names()
    system = PROMPT + "\n".join(f"{z} = {e}" for z, e in table.items())
    parts = [("image", "image/jpeg", t) for t in tiles]
    parts.append(f"Tieu de: {title}\nChu trong bai (neu co): {text[:4000]}")
    def ask(contents, system):
        for wait in (30, 90, 180, None):   # bot chay ngam: qua tai thi cho roi thu lai
            try:
                r = app.llm_gen(cfg["oa_key"], cfg["oa_base"], cfg["oa_model"], system, contents)
                break
            except Exception as e:
                if wait is None or not any(x in str(e) for x in ("503", "UNAVAILABLE", "429", "500", "502", "504")):
                    raise
                print(f"Model dang ban, cho {wait}s...", flush=True)
                time.sleep(wait)
        out = (r.text or "").strip()
        if not out:
            raise RuntimeError("Model tra ve rong.")
        return out

    zh = ask(parts[:-1] + [OCR], None)
    found = names_in(zh + text, lookup)
    must = "Tên riêng có trong bài này (dùng đúng, đủ, không thay bằng tên khác):\n" + "\n".join(f"{z} = {e}" for z, e in found)
    best = None
    skills = re.findall(r"【([^】]+)】", zh)
    for attempt in range(3):
        out = ask(parts + [must], system)
        left = len(HAN.findall(out))
        missing = [table[s.strip()] for s in skills if s.strip() in table and table[s.strip()].lower() not in out.lower()]
        missing += ["mục ngày " + d for d in missing_dates(zh, out)]
        for z, e in found:   # ten vat pham / ten rieng phai giu tieng Anh
            if e != "(Bound)" and e.lower() not in out.lower() and e not in [m.replace("tên ", "") for m in missing]:
                missing.append("tên " + e)
        if best is None or (len(missing), left) < best[0]:
            best = ((len(missing), left), out, missing)
        if not missing and left <= 15:
            break
        print(f"Lan {attempt + 1}: con {left} chu Han, thieu: {missing}", flush=True)
        if not missing:
            break   # chi con sot chu Han: sua rieng ben duoi, khoi dich lai ca bai
        must += "\nBản trước còn thiếu: " + ", ".join(missing)
    _, out, missing = best
    fix_names = [m.replace("tên ", "") for m in missing if m.startswith("tên ")]
    if fix_names:   # sua rieng cac ten vat pham / ten rieng con thieu
        try:
            fixed = ask(["Văn bản sau còn dùng sai hoặc thiếu các tên tiếng Anh sau: " + ", ".join(fix_names) +
                         ". Hãy thay các tên tiếng Việt tương ứng trong văn bản bằng đúng các tên tiếng Anh này. "
                         "Giữ nguyên mọi nội dung khác, không bỏ dòng nào, không thêm ý, trả về toàn bộ văn bản:\n\n" + out], None)
            if fixed and len(HAN.findall(fixed)) <= len(HAN.findall(out)):
                out = fixed
                missing = [m for m in missing if not (m.startswith("tên ") and m.replace("tên ", "").lower() in out.lower())]
        except Exception as ex:
            print("fix pass loi:", ex, flush=True)
    for z, e in sorted(lookup.items(), key=lambda x: -len(x[0])):
        out = out.replace(z, e)
    if HAN.search(out) or THAI.search(out):
        out = ask(["Trong văn bản tiếng Việt sau còn sót vài chữ Trung, Hàn hoặc Thái. Thay mỗi cụm đó bằng tên tiếng Anh chính thức "
                   "nếu là tên riêng/vật phẩm; nếu không thì mô tả tiếng Việt ngắn trong ngoặc (không đặt tên tiếng Anh mới). "
                   "Giữ nguyên mọi phần khác, trả về toàn bộ văn bản.\n\n" + out], None)
    if len(HAN.findall(out)) > 15:
        raise RuntimeError("Ban dich con nhieu chu Han, khong gui. Thu lai sau.")
    if missing:
        out += "\n\nCẦN KIỂM TRA LẠI trong bài gốc (có thể thiếu): " + ", ".join(missing)
    out = labels(tidy(out))
    out = re.sub(r"(?mi)^(\s*-?\s*)Kỹ năng (chủ động/bị động|khắc ấn)\s+(?=[A-Z(])", r"\1", out)
    return f"AION 2 (TW) - BẢN TIN CẬP NHẬT\nNguồn: {link}\nBản dịch tham khảo từ tin chính thức Đài Loan (tên riêng và vật phẩm giữ tiếng Anh).\n\n{out}\n"


def post(webhook, content, name, data, ctype):
    b = "----aion2patchbot"
    body = (f'--{b}\r\nContent-Disposition: form-data; name="payload_json"\r\n\r\n'
            f'{json.dumps({"content": content, "allowed_mentions": {"parse": []}})}\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="files[0]"; filename="{name}"\r\n'
            f'Content-Type: {ctype}\r\n\r\n').encode() + data + f"\r\n--{b}--\r\n".encode()
    http(webhook, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}", "User-Agent": "aion2-patchbot/1.0"})


def send(webhook, aid, text):
    """Gui tom tat + file .txt day du vao kenh Discord."""
    src = re.search(r"^Nguồn: (\S+)", text, re.M)
    sm = re.search(r"TÓM TẮT NHANH.*?(?=\n\n|\Z)", text, re.S | re.I)
    msg = f"📢 **AION 2 (TW) - CẬP NHẬT MỚI**\n<{src.group(1) if src else VIEW + aid}>\n📄 Bản dịch đầy đủ: file đính kèm.\n\n{(sm.group(0) if sm else '')}"[:1990]
    post(webhook, msg, "aion2_cap_nhat.txt", text.encode("utf-8-sig"), "text/plain; charset=utf-8")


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
        text = translate(aid, title)
        write_txt(aid, text)
        send(hook, aid, text)
        cfg["seen"] = (cfg["seen"] + [aid])[-50:]
        save(CFG, cfg)
        print("Da gui:", aid)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as e:   # lan chay sau se thu lai bai chua gui
        print(time.strftime("%d/%m %H:%M"), "LOI:", app.friendly(e) if hasattr(app, "friendly") else e)
        sys.exit(1)
