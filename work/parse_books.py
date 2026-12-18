#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 books_raw.json 里的飞书原稿归一化成页面可直接渲染的 books.json。

    python3 parse_books.py [--dump 主题id]

数据契约（一页 = 一个阅读单元，正文拆成有序 block 流，不丢任何一段）：
  books.json = {"b": [ {id, th, bk, ag, pg: [ [label, [ [t, s], ... ] ], ... ] } ]}
    id  主题 id（稳定，不随书名改）
    th  主题名 —— 页面上显示的标题（按主题命名）
    bk  原书标识 —— 数据里保留书名，页面上做副标题小字
    ag  适读年龄标签
    pg  [[页标, blocks], ...]；页标 = 封面 / p1 / p2 …
    blocks 里的 t：
      e  英文口播稿（大字）
      n  中文提示（括注、译文、动作说明，小字）
      t  家长提示（tips，块状）

清洗规则（每条都对应原稿里实测到的脏数据，不删内容只改归属）：
  1. 行内串进来的标题（`…squishy!  ### p3`）先断行
  2. `-2Oh! Frogs!` 这类网盘页码残留前缀去掉
  3. `【家长提示】…` 切成 t 块；提示里若粘上了下一句英文，按「连续 40+ 字符
     拉丁文本」切回 e 块（bizzybear 实测）
  4. `<callout emoji="💡">家长提示：…</callout>` 收成 t 块
  5. `\\+`、`+`、空行等残留丢弃；表格行不进正文
  6. 页序按页码数字重排（古力 p10 被放在 p15 之后）；同页标重复的合并
     不覆盖（maisy 有重复 p4/p5，是两段不同内容）
"""
import json
import pathlib
import re
import sys

WORK = pathlib.Path(__file__).resolve().parent
RAW = WORK / "books_raw.json"
OUT = WORK / "books.json"

# 每个文档 -> 主题元数据。series 按原稿 H1 书名对号入座。
# 顺序即页面「主题列表」的展示顺序。
DOCS = {
    "myfirstbook_farm": [
        ("s1", "农场里的小机关", "My First Book · 农场", "6 个月起")],
    "huggy_kissy": [
        ("s2", "抱抱亲亲的小游戏", "Huggy Kissy", "6 个月起")],
    "jollybaby": [
        ("s3", "丛林动物的尾巴", "丛林尾巴布书", "6 个月起"),
        ("s4", "海洋动物的尾巴", "海洋动物布书", "6 个月起")],
    "dear_zoo": [
        ("s5", "动物园寄来的宠物", "Dear Zoo", "1 岁起")],
    "funny_face": [
        ("s6", "开心生气都写在脸上", "Funny Face", "1 岁起")],
    "belly_button": [
        ("s7", "我的肚脐藏在哪儿", "Where Is My Belly Button", "1 岁起")],
    "see_touch": [
        ("s8", "看一看 摸一摸 闻一闻", "See Touch Feel", "1 岁起")],
    "guojiang_goodmorning": [
        ("s9", "早安，去浇花", "Good Morning", "1 岁起")],
    "bizzybear_zoo": [
        ("s10", "当一天动物园管理员", "Bizzy Bear: Zoo Ranger", "1 岁起")],
    "guli_all": [
        ("s11", "叫醒春天的小动物", "Wake Up", "1.5 岁起"),
        ("s12", "洗澡搓泡泡", "Scrub", "1.5 岁起"),
        ("s13", "沙滩上堆城堡", "Pat Pat Pat", "1.5 岁起"),
        ("s14", "宠物店躲猫猫", "Hide and Seek", "1.5 岁起"),
        ("s15", "笑着打招呼", "Hello", "1.5 岁起")],
    "maisy_vehicles": [
        ("s16", "出海坐帆船", "Maisy · 帆船", "1 岁起"),
        ("s17", "第一次坐飞机", "Maisy · 飞机", "1 岁起"),
        ("s18", "开车出门", "Maisy · 汽车", "1 岁起"),
        ("s19", "坐火车出发", "Maisy · 火车", "1 岁起")],
}

SKIP_SECTIONS = ("绘本信息", "文本带读")
CJK = r"\u4e00-\u9fff"
CJKISH = "\u4e00-\u9fff\u3000-\u303f\uff00-\uffef“”‘’…—·"


def norm_md(md):
    md = md.replace("\u00a0", " ").replace("\r\n", "\n")
    # 行内串进来的标题断行：`…squishy!  ### p3` -> 换行
    md = re.sub(r"[ \t]+(#{2,4} )", lambda m: "\n\n" + m.group(1), md)
    return md


def is_cjk(ch):
    """中文字符与中文标点算 n 块；弯引号/省略号/破折号属于英文排版，留给 e 块。
    之前把弯引号和省略号也划进 n 块，结果 `Let’s` 被切成 `Let s`、`…` 被吞掉。"""
    o = ord(ch)
    return 0x4E00 <= o <= 0x9FFF or 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF


def is_enough(word):
    return word and len(word) >= 2


def split_en_cn(text):
    """把一段混排文本切成 e / n 两种 run。中文标点算 n。"""
    out, buf, buf_cjk = [], [], None

    def flush():
        if not buf:
            return
        s = "".join(buf).strip()
        if s:
            out.append(("n" if buf_cjk else "e", s))
        buf.clear()

    for ch in text:
        cjk = is_cjk(ch)
        if buf_cjk is None or cjk == buf_cjk:
            buf.append(ch)
            buf_cjk = cjk
        else:
            flush()
            buf.append(ch)
            buf_cjk = cjk
    flush()
    # 纯标点的拉丁碎片（如夹在中文里的省略号）并回前一个 n 块，不然会被当噪点丢掉
    fixed = []
    for cls, seg in out:
        bare = not re.search(r"[A-Za-z0-9]", seg)
        if bare and cls == "e" and fixed:
            fixed[-1][1] += seg
        else:
            fixed.append([cls, seg])
    return [(c, s) for c, s in fixed]


TIP_SPLIT = re.compile(r"[A-Za-z][A-Za-z0-9'’,\-\.!\?\"\s]{17,}")
TIP_QUOTE = re.compile(r"[“\"‘][A-Za-z]")


def split_tip(text):
    """`【家长提示】…` 切成 (提示, 后面的正文)。见文件头规则 3。"""
    text = text.strip()
    # 优先看引号：提示写完，后面紧跟 “English…” 就是下一句正文
    m = TIP_QUOTE.search(text)
    if m:
        return text[:m.start()].strip(), text[m.start():]
    m = TIP_SPLIT.search(text)
    if not m:
        return text, ""
    head = text[:m.start()].rstrip()
    # 英文尾巴前面必须挨着中文，否则说明整段本来就是英文
    if head and is_cjk(head[-1]):
        return head, text[m.start():]
    return text, ""


# 原稿里词与词粘连（飞书里几段话接在一起，取回来变成 `stationoh`）。
# 逐个核对过上下文，只收确认无疑的 40 条；改的是读起来断不断句，不改内容。
EN_FIX = {
    "sailboatlook": "sailboat. Look", "planelook": "plane. Look",
    "partymaisy": "party. Maisy", "wheelslet": "wheels. Let",
    "wheelswhat": "wheels. What", "wheelslook": "wheels. Look",
    "nowow": "now. Ow", "insideHaha": "inside. Haha", "canthe": "can. The",
    "yumbaby": "yum-yum. Baby", "standup": "stand up", "backwhere": "back. Where",
    "abard": "aboard", "aboardall": "aboard. All", "attch": "attach",
    "upzip": "unzip", "seahey": "sea. Hey", "stationoh": "station. Oh",
    "countertoday": "counter. Today", "shellnow": "shell. Now",
    "boatthis": "boat. This", "bridgethey": "bridge. They", "allright": "all right",
    "upfinally": "up. Finally", "theplayground": "the playground",
    "xylophoneeach": "xylophone. Each", "eveyrone": "everyone",
    "latern": "lantern", "scaraed": "scared", "trailor": "trailer",
    "suprise": "surprise", "rabiit": "rabbit", "sanwiches": "sandwiches",
    "straberry": "strawberry", "ballon": "balloon", "wigglewiggle": "wiggle wiggle",
    "nibbiling": "nibbling", "eveywhere": "everywhere", "coralhello": "coral. Hello",
    "crowncharley": "crown. Charley", "eelhello": "eel. Hello",
    "sealook": "sea. Look", "starfishhello": "starfish. Hello",
    "seahorsehello": "seahorse. Hello",
    "smilingpee-ka-boo": "smiling. Peek-a-boo", "backit": "back. It",
    "blowsthe": "blows. The", "bearlet's": "bear. Let's",
    "arrowta-da": "arrow. Ta-da", "fishi": "fish. I",
    "seethe": "see. The", "ths": "the", "fire trunk": "fire truck",
}
_FIXKEYS = sorted(EN_FIX, key=len, reverse=True)

# 切块时会在中文里留下「“ 看”」这类空格，回填时去掉
_CJK_SPACE = re.compile(r"(?<=[\u4e00-\u9fff“”]) +(?=[\u4e00-\u9fff“”])")


def tidy(text, typ):
    if typ == "e":
        for k in _FIXKEYS:
            if k in text:
                text = text.replace(k, EN_FIX[k])
    else:
        text = _CJK_SPACE.sub("", text)
    return text


def parse_blocks(lines):
    blocks = []
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        i += 1
        if not ln:
            continue
        if ln.startswith("|"):          # 表格不进正文
            continue
        if ln.startswith("<callout"):
            tip = []
            while i < len(lines) and "</callout>" not in lines[i]:
                tip.append(lines[i].strip())
                i += 1
            i += 1
            s = " ".join(t for t in tip if t)
            s = re.sub(r"^家长提示[：:]\s*", "", s).strip()
            if s:
                blocks.append(("t", s))
            continue
        if ln in ("+", "\\+", "-", "*"):
            continue
        ln = re.sub(r"^\\?\+\s*", "", ln)
        ln = re.sub(r"^-\d+", "", ln)        # `-2Oh! Frogs!` 页码残留
        ln = re.sub(r"^\*\*(.+?)\*\*$", r"\1", ln)
        ln = ln.strip()
        if not ln:
            continue
        # 【家长提示】可能一行里出现多次
        parts = ln.split("【家长提示】")
        segs = [(parts[0], False)] + [(p, True) for p in parts[1:]]
        for seg, is_tip in segs:
            if is_tip:
                tip, rest = split_tip(seg)
                if tip:
                    blocks.append(("t", tip))
                if rest:
                    blocks.extend(split_en_cn(rest))
            elif seg.strip():
                blocks.extend(split_en_cn(seg))
    # 合并相邻同类块（被换行切开的同一段英文/中文）
    merged = []
    for t, s in blocks:
        if merged and merged[-1][0] == t and t == "e":
            merged[-1][1] += " " + s
        elif merged and merged[-1][0] == t and t in ("n", "t"):
            merged[-1][1] += " " + s
        else:
            merged.append([t, s])
    # 丢掉纯标点/空的碎片
    return [[t, s] for t, s in merged if s and re.search(r"[A-Za-z\u4e00-\u9fff0-9]", s)]


PAGE_RE = re.compile(r"^(封面|封底|p\s*\d+|P\s*\d+)$")
HEAD_RE = re.compile(r"^(#{1,4}) (.+)$")


def parse_doc(key, md, metas):
    """返回 [book_dict]，按 metas 顺序。"""
    lines = norm_md(md).split("\n")
    # 切成 (h1, [ (level2, title), ...]) 结构，先做粗切分
    chunks = []          # [(h1_title, lines_after_h1)]
    cur = ("", [])
    for ln in lines:
        m = HEAD_RE.match(ln)
        if m and len(m.group(1)) == 1:
            chunks.append(cur)
            cur = (m.group(2).strip(), [])
        else:
            cur[1].append(ln)
    chunks.append(cur)
    chunks = [(t, ls) for t, ls in chunks if t or any(x.strip() for x in ls)]

    # 判断 single / series：single 的 H1 就是「绘本信息 / 文本带读」
    is_single = all(t in SKIP_SECTIONS or not t for t, _ in chunks)

    books = []
    if is_single:
        pages = collect_pages(lines, page_level=2)
        books.append(dict(pages=pages, title=""))
    else:
        # 跳过第一个可能为空的 chunk；每个书名一个 chunk
        idx = 0
        for title, ls in chunks:
            if title in SKIP_SECTIONS or not title:
                continue
            pages = collect_pages(ls, page_level=3, page_title_level=2)
            books.append(dict(pages=pages, title=title))
            idx += 1
    return books


def _clean_title(t):
    return t.strip().strip("《》").strip()


def collect_pages(lines, page_level=2, page_title_level=None):
    pages = []           # [[label, [lines]]]
    cur_label, cur_lines = None, []
    in_section = False   # 是否已进入「文本带读」
    for ln in lines:
        m = HEAD_RE.match(ln.strip())
        if m:
            lvl, title = len(m.group(1)), m.group(2).strip()
            if page_title_level and lvl == page_title_level:
                in_section = title in ("文本带读",) or (title not in SKIP_SECTIONS and page_title_level == 1)
                if title in SKIP_SECTIONS:
                    continue
            if lvl == page_title_level and title in ("绘本信息",):
                in_section = False
                continue
            if lvl == page_title_level and title == "文本带读":
                in_section = True
                continue
            if lvl == page_level and (in_section or page_title_level is None):
                cur_label = title
                cur_lines = []
                pages.append((cur_label, cur_lines))
                continue
            # 其它标题（如 jollybaby 的尾巴名）当页标
            if lvl == page_level and not in_section:
                cur_label = title
                cur_lines = []
                pages.append((cur_label, cur_lines))
                continue
            continue
        if cur_lines is not None and cur_label is not None:
            cur_lines.append(ln)
        elif page_title_level is None:
            pass
    out = []
    for label, ls in pages:
        if label is None:
            continue
        bl = parse_blocks(ls)
        if bl:
            out.append([normalize_label(label), bl])
    return out


def normalize_label(s):
    s = s.strip()
    m = re.match(r"^[pP]\s*(\d+)$", s)
    return "p" + m.group(1) if m else s


def page_key(label):
    m = re.match(r"^p(\d+)$", label)
    if m:
        return (1, int(m.group(1)))
    if label == "封面":
        return (0, 0)
    return (2, label)


def fix_pages(pages):
    # 合并同页标（不是覆盖：maisy 的重复 p4/p5 是两段内容）
    order, pos = [], {}
    for label, blocks in pages:
        if label in pos:
            pos[label][1].extend(blocks)
        else:
            pos[label] = [label, list(blocks)]
            order.append(label)
    out = [pos[l] for l in order]
    # 全是 pN/封面 才按页码排；否则保持原序（jollybaby 按尾巴顺序）
    if all(page_key(l)[0] in (0, 1) for l in order):
        out.sort(key=lambda x: page_key(x[0]))
    # 合并后相邻同类块再并一次
    for p in out:
        p[1] = parse_blocks_merge(p[1])
    return out


def parse_blocks_merge(blocks):
    merged = []
    for t, s in blocks:
        if merged and merged[-1][0] == t:
            merged[-1][1] += " " + s
        else:
            merged.append([t, s])
    return merged


def main():
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    by_key = {}
    for d in raw["docs"]:
        # 文档 key：用标题里的特征词对到 DOCS 的 key 上不方便，改用顺序无关的匹配
        by_key[d["obj_token"]] = d

    # 标题 -> key 的映射（原稿标题会改，用包含词判定）
    TITLE_HINTS = [
        ("huggy", "huggy_kissy"), ("古力", "guli_all"), ("maisy", "maisy_vehicles"),
        ("果酱", "guojiang_goodmorning"), ("bizzy", "bizzybear_zoo"),
        ("my first book", "myfirstbook_farm"), ("dear zoo", "dear_zoo"),
        ("funny face", "funny_face"), ("belly button", "belly_button"),
        ("see and touch", "see_touch"), ("jollybaby", "jollybaby"),
    ]
    picked = {}
    for d in raw["docs"]:
        t = d["title"].lower()
        for hint, key in TITLE_HINTS:
            if hint in t:
                picked[key] = d
                break
    missing = [k for k in DOCS if k not in picked]
    if missing:
        raise SystemExit(f"文档缺失: {missing}")

    books = []
    for key, metas in DOCS.items():
        parsed = parse_doc(key, picked[key]["md"], metas)
        for (bid, theme, book, age), got in zip(metas, parsed):
            pages = fix_pages(got["pages"])
            books.append({
                "id": bid, "th": theme, "bk": book, "ag": age,
                "pg": pages,
            })
    for b in books:
        for p in b["pg"]:
            p[1] = [[t, tidy(s, t)] for t, s in p[1]]
    blob = {"b": books}
    OUT.write_text(json.dumps(blob, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # ---- QA 表 ----
    print(f"{'主题':<14}{'页':>4}{'e段':>5}{'n段':>5}{'tips':>6}{'英文词':>7}  校验")
    for b in books:
        e = sum(1 for p in b["pg"] for t, s in p[1] if t == "e")
        n = sum(1 for p in b["pg"] for t, s in p[1] if t == "n")
        tip = sum(1 for p in b["pg"] for t, s in p[1] if t == "t")
        w = sum(len(s.split()) for p in b["pg"] for t, s in p[1] if t == "e")
        # 残留检查：e 块里混进汉字 / n 块里混进长英文句 / 残留 markdown 符号
        bad_e = sum(1 for p in b["pg"] for t, s in p[1] if t == "e" and re.search(r"[\u4e00-\u9fff]", s))
        bad_md = sum(1 for p in b["pg"] for t, s in p[1]
                     if re.search(r"^#|\*\*|<callout|^-\\\\?\\d|\\\\\\+|【家长提示】", s))
        flag = []
        if bad_e: flag.append(f"e块含中文×{bad_e}")
        if bad_md: flag.append(f"残留符号×{bad_md}")
        if not e: flag.append("无英文!")
        print(f"{b['th']:<14}{len(b['pg']):>4}{e:>5}{n:>5}{tip:>6}{w:>7}  {' '.join(flag) or 'OK'}")
    print(f"\n{len(books)} 个主题  {len(blob)} -> {OUT}  {OUT.stat().st_size/1024:.0f}KB")
    if "--dump" in sys.argv:
        want = sys.argv[sys.argv.index("--dump") + 1]
        for b in books:
            if b["id"] == want:
                for label, blocks in b["pg"][:4]:
                    print("---", label)
                    for t, s in blocks:
                        print(f"  [{t}] {s[:160]}")


if __name__ == "__main__":
    main()
