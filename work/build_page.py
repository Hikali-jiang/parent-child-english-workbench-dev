#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段 3：生成工作台 HTML（单文件，语料内嵌，纯前端组句）。

    python3 build_page.py            # 输出 亲子口语工作台.html

为什么不用资料库数据表 + SDK 读库：
  发布后的页面要给没有 WorkBuddy 账号的妈妈看。数据表 SDK 依赖登录态，
  匿名访问一旦不通，页面就是白屏——那是这一步唯一不能失手的地方。
  语料一年更新不了几次，内嵌进 HTML（约 300 KB）换来的确定性更值。
  代价：语料更新后要重跑本脚本并重新导入页面。已写进台帐。
"""
import base64
import csv
import json
import pathlib
import re

WORK = pathlib.Path(__file__).resolve().parent
SKILL = WORK  # 开发副本自包含：语料就在本目录
CORPUS = SKILL / "corpus.csv"
BOOKS = SKILL / "books.json"   # 飞书「英语带读&拓展」归一化产物，parse_books.py 生成
WORDS = SKILL / "words.json"   # 带读生词表（词义+音标+音频 id），build_words.py 生成
QA = SKILL / "qa.json"         # AI 问答底稿（道+法卡片+路由话术），build_qa.py 生成
TONE = SKILL / "tone_config.json"  # 云服务 publicConfig + 语气指引，build_tone.py 生成
FALLBACK = SKILL / "fallback.csv"
OUT = WORK / "亲子口语工作台.html"

# ---------- 手工纸纹理 ----------
def paper_uri(size, tooth=.15, cloud=.07, fiber=0.0, tint="#BE9C72", seed=3):
    """生成一层「手工纸」纹理的 data URI。

    三层噪声，每层都当蒙版把 tint 灌进去：
      cloud 低频大斑（纸张定量不匀）/ tooth 高频颗粒（纤维起点）/ fiber 竖向纤维（抄纸方向）。

    关键在「暗斑 + 亮斑用同一张噪声取反」：
      暗层 tableValues="0 s"  →  a' = s·a
      亮层 tableValues="s 0"  →  a' = s·(1-a)
    两层互补后平均明度几乎不变，只剩起伏。只做暗层会整页压黄——
    第一版就是这么翻车的（tint #6E5230 + slope 1.35，出来像砂纸）。
    tint 也要克制在「比底色深一两档」的同色系，用深褐就是咖啡渍。
    """
    def layer(fid, bf, octaves, sd, slope, toward_dark, flood):
        tv = f"0 {slope:.3f}" if toward_dark else f"{slope:.3f} 0"
        return (
            f'<filter id="{fid}" x="0" y="0" width="100%" height="100%">'
            f'<feTurbulence type="fractalNoise" baseFrequency="{bf}" numOctaves="{octaves}" '
            f'seed="{sd}" stitchTiles="stitch" result="n"/>'
            '<feColorMatrix in="n" type="saturate" values="0" result="ng"/>'
            '<feComponentTransfer in="ng" result="na">'
            f'<feFuncA type="table" tableValues="{tv}"/></feComponentTransfer>'
            f'<feFlood flood-color="{flood}" result="c"/>'
            '<feComposite in="c" in2="na" operator="in"/>'
            '</filter>')

    parts, rects = [], []
    for name, bf, oc, sd, sl in (
        ("cl", ".085", 4, seed, cloud),
        ("to", ".62", 3, seed + 8, tooth),
        ("fb", ".92 .018", 2, seed + 21, fiber),
    ):
        if not sl:
            continue
        parts.append(layer(name + "d", bf, oc, sd, sl, True, tint))
        parts.append(layer(name + "l", bf, oc, sd, sl, False, "#FFFFFF"))
        rects.append(f'<rect width="{size}" height="{size}" filter="url(#{name}d)"/>')
        rects.append(f'<rect width="{size}" height="{size}" filter="url(#{name}l)"/>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
           + "".join(parts) + "".join(rects) + "</svg>")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


# 地面一档、白纸面一档。纸比桌面更"有质感"是手账的常识，反过来就脏。
PAPER_GROUND = paper_uri(240, tooth=.15, cloud=.07, fiber=.05, tint="#BE9C72")
PAPER_SHEET = paper_uri(240, tooth=.18, cloud=.09, fiber=.06, tint="#C4A57C")

# ---------- 主插画：两个人说话 ----------
# 前两版都栽在坐标上：头圆心定在 y=18/26，身体从 y=72 向上画到 y≈50，
# 中间空 20px，读作「圆圈 + 拱门」。现在身体用「两竖 + 肩弧」的开放路径，
# 顶端直接接在头底，只留 2px 颈部；再加一只牵着的手和一撮呆毛。
HERO_THICK = [
    "M21 25a10 10 0 1 1 20 0a10 10 0 1 1-20 0",
    "M31 34.5v2.5",
    "M23 78V53C23 42 26.5 37.5 31 37.5S39 42 39 53V78",
    "M61.5 47a7.5 7.5 0 1 1 15 0a7.5 7.5 0 1 1-15 0",
    "M69 54v2",
    "M62 78V64C62 58 65 56.5 69 56.5S76 58 76 64V78",
    "M39 52c4.6-1.6 9.4-1.6 14 0",
    "M62 58.5c-3.4-1.6-6-3.4-9-6.5",
    "M67.4 40.2c.6-2.6 3.4-2.8 4.2-.6",
    "M56 5h27a6.5 6.5 0 0 1 0 13H73l-6.5 7.5V18H56a6.5 6.5 0 0 1 0-13z",
    "M6 78c27 2.2 54 1.8 82-.6",
]
HERO_THIN = [
    "M27.5 23.5a.9.9 0 1 1 0-.1",
    "M34.5 23.5a.9.9 0 1 1 0-.1",
    "M66 45.5a.8.8 0 1 1 0-.1",
    "M72 45.5a.8.8 0 1 1 0-.1",
    "M62 9h13M62 13.5h9",
]


def hero_art():
    """首屏插画。描边按 100 宽网格放大一档（4.2/3.1/2.2）。"""
    th = "".join(f'<path d="{d}"/>' for d in HERO_THICK)
    fn = th + "".join(f'<path d="{d}"/>' for d in HERO_THIN)
    return (
        '<svg viewBox="0 0 100 90" width="104" height="94" fill="none" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<g filter="url(#crayon)" opacity=".42" stroke-width="4.2" stroke="#5A4632" '
        'transform="translate(.9 .7)">' + th + '</g>'
        '<g filter="url(#crayon)" opacity=".5" stroke-width="3.1" stroke="#B44E28" '
        'stroke-dasharray="7 3 4 2">' + th + '</g>'
        '<g filter="url(#crayon)" stroke-width="2.2" opacity=".96" '
        'stroke="#B44E28">' + fn + '</g></svg>')


AGES = ["0-12m", "12-24m", "24-36m", "3-6y"]
TURNS = ["接住情境", "给选择", "动作指令", "回应示范", "收尾鼓励"]

# 场景关键词 → 兜底组（与 compose.py 保持一致）
GROUP_BY_SCENE = [
    (("剪指甲", "梳头", "理发", "擦鼻子", "涂保湿", "剪头发"), "grooming"),
    (("洗", "泡", "刷牙", "洗脸"), "bath"),
    (("饭", "吃", "喝", "喂", "奶", "点心"), "mealtime"),
    (("睡", "晚安", "午觉", "闹觉", "哄睡", "起床"), "sleep"),
    (("穿", "衣", "鞋", "袜"), "dressing"),
    (("出门", "推车", "安全座椅", "超市", "地铁", "公交", "火车", "餐厅", "公园"), "outdoor"),
    (("玩", "玩具", "游戏", "绘本"), "play"),
    (("病", "药", "医院", "打针", "疫苗", "疼", "鼻涕", "咳嗽", "发烧", "嗝",
      "摔倒", "磕", "碰", "伤", "疫苗"), "health"),
    (("哭", "生气", "怕", "情绪", "难过"), "emotion"),
]
GROUP_BY_TAG = [
    (("food", "mealtime", "snack", "feeding", "drink"), "mealtime"),
    (("bath", "hygiene", "teeth", "grooming"), "bath"),
    (("sleep", "bedtime", "nap"), "sleep"),
    (("dressing", "self-care"), "dressing"),
    (("outdoor", "transport", "shopping", "safety"), "outdoor"),
    (("play", "toys", "peekaboo", "movement"), "play"),
    (("health", "medical", "medicine", "symptoms", "comfort"), "health"),
    (("emotion", "regulation", "disagreement", "agreement"), "emotion"),
]

CN_END = re.compile(r"[。！？!?…”\"'）)】」』~～]$")
CN_CHAR = re.compile(r"[\u4e00-\u9fff]")

QUICK_SCENES = ["吃饭", "洗香香", "穿衣服", "换尿布", "说晚安", "坐安全座椅",
                "剪指甲", "上厕所", "散步", "吃水果", "抱宝宝", "梳头发"]

# 儿歌入口改成"按歌名选歌"。
# 歌单不写死在这儿：语料里凡 source 带「儿歌」的行，其 scene 标题就是歌名
# （儿歌页的标题即曲名），所以歌名本来就已经是一个 scene，点一首歌就等于
# 进它自己的场景取句，不用另建一份歌单、也不会出现"歌名指向不存在的内容"。
#
# 图标不是"一首一个"，而是按主题标签盖的分类戳：现在 5 个图标，以后歌加到
# 50 首也不会需要 50 张不同的画。标签全对不上的落到默认那个（说话的泡泡）——
# 唱歌本来就是说话，这个兜底不会读错意思。
SONG_ICON_RULES = [
    (("bath", "hygiene", "wash", "body", "grooming"), 0),           # 浴缸
    (("sleep", "bedtime", "nap", "self-soothing"), 1),               # 月亮
    (("food", "mealtime", "drink", "feeding"), 2),                   # 碗
    (("social", "turn-taking", "manners", "greeting",
      "interaction", "affection", "attachment", "peekaboo"), 3),    # 说话的泡泡
    (("movement", "instruction", "listening", "play", "toys"), 4),   # 跳起来
]
SONG_ICON_DEFAULT = 3
# 页面上"已收录 N / 50 首"的分母。也是提醒：这个数字是真要补齐的，
# 不是装饰——所以它由常量算，不靠文案里手写。
SONG_TOTAL = 50


def load_corpus():
    rows = list(csv.DictReader(open(CORPUS, encoding="utf-8-sig")))
    scenes, tags = [], []
    s_idx, g_idx = {}, {}
    out = []
    # 儿歌页：scene 名即歌名。这里只收集"哪些 scene 是儿歌"和它们的标签，
    # 顺序按语料出现顺序，页面上的歌单也照这个顺序排。
    songs, song_at = [], {}
    for r in rows:
        sc = r["scene"]
        if sc not in s_idx:
            s_idx[sc] = len(scenes)
            scenes.append(sc)
        row_tags = [t.strip() for t in r["theme_tags"].split(",") if t.strip()]
        gi = []
        for t in row_tags:
            if t not in g_idx:
                g_idx[t] = len(tags)
                tags.append(t)
            gi.append(g_idx[t])
        en = r["en_sentence"].strip()
        cn = r["cn_intent"].strip()
        # 页面上没有模型兜底改写，三类脏数据只能在这里筛掉：
        # 1) 无中文 —— 会留一张空白卡
        # 2) 带 ... 的占位残句 —— 句子本身不完整
        # 3) 疑似被源 PDF 截断的中文 —— 结尾没标点且字数明显少于英文词数
        #    （如 "拿毛巾把你" / "玩具玩完之后，请"），实测会让 48 个句位露出半句
        if not cn or "..." in en or "…" in en:
            continue
        if not CN_END.search(cn) and len(CN_CHAR.findall(cn)) < len(en.split()):
            continue
        if "儿歌" in r["source"]:
            if sc not in song_at:
                song_at[sc] = len(songs)
                songs.append([sc, set()])
            songs[song_at[sc]][1].update(row_tags)
        out.append([
            s_idx[sc],
            AGES.index(r["age_band"]) if r["age_band"] in AGES else 2,
            TURNS.index(r["turn_type"]) if r["turn_type"] in TURNS else 0,
            gi,
            en,
            cn,
        ])
    return scenes, tags, out, songs


def load_fallback():
    rows = list(csv.DictReader(open(FALLBACK, encoding="utf-8-sig")))
    groups = []
    gi = {}
    out = []
    for r in rows:
        g = r["group"]
        if g not in gi:
            gi[g] = len(groups)
            groups.append(g)
        # cn_intent 是写给技能看的「这句想让妈妈做到什么」，直接印在卡片上会和
        # 语料句的译文列语义打架。页面统一显示译文，取 cn_page。
        out.append([gi[g], TURNS.index(r["turn_type"]), r["en_sentence"],
                    r.get("cn_page") or r["cn_intent"]])
    return groups, out


def main():
    scenes, tags, rows, song_list = load_corpus()
    groups, fb = load_fallback()

    # 歌单条目：[歌名, 图标号, 句数, scene 下标]
    # 句数放在卡上没显示（卡上只有英文歌名），但结果区的"N 句候选"用它，
    # 也方便以后要显示"5 句"时不用再改数据结构。
    songs = []
    for name, tset in song_list:
        si = scenes.index(name)
        ic = SONG_ICON_DEFAULT
        for keys, idx in SONG_ICON_RULES:
            if tset & set(keys):
                ic = idx
                break
        songs.append([name, ic, sum(1 for r in rows if r[0] == si), si])

    data = {
        "s": scenes,
        "a": AGES,
        "t": TURNS,
        "g": tags,
        "r": rows,
        "G": groups,
        "f": fb,
        "gb": [[list(k), g] for k, g in GROUP_BY_SCENE],
        "gt": [[list(k), g] for k, g in GROUP_BY_TAG],
        "quick": [s for s in QUICK_SCENES if s in scenes],
        "songs": songs,
        "songTotal": SONG_TOTAL,
        "songIconDefault": SONG_ICON_DEFAULT,
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    # 字体由 build_fonts.py 单独生成（要联网裁字，不适合每次 build 都跑）。
    # fonts.css 缺失时不报错，页面回落到系统字体栈，版式不会崩。
    fonts_file = WORK / "fonts.css"
    fonts = fonts_file.read_text(encoding="utf-8") if fonts_file.exists() else ""

    html = TEMPLATE.replace("/*__FONTS__*/", fonts)
    html = html.replace("__PAPER_GROUND__", PAPER_GROUND)
    html = html.replace("__PAPER_SHEET__", PAPER_SHEET)
    html = html.replace("__HERO_ART__", hero_art())
    html = html.replace("/*__DATA__*/", "var DATA=" + blob + ";")
    # 绘本带读：books.json 缺失时给空数组，页面照常可用，只是入口条显示 0 个主题
    books = BOOKS.read_text(encoding="utf-8").strip() if BOOKS.exists() else '{"b":[]}'
    html = html.replace("/*__BOOKS__*/", "var BOOKS=" + books + ";")
    words = WORDS.read_text(encoding="utf-8").strip() if WORDS.exists() else '{"w":{}}'
    html = html.replace("/*__WORDS__*/", "var WORDS=" + words + ";")
    qa = QA.read_text(encoding="utf-8").strip() if QA.exists() else '{"cards":[],"routes":[],"daily":3}'
    html = html.replace("/*__QA__*/", "var QA=" + qa + ";")
    # 云服务 publicConfig（激活练习版应用后返回）+ 语气指引
    tone = TONE.read_text(encoding="utf-8").strip() if TONE.exists() else '{"endpoint":"","publishableKey":"","tone":"","guard":""}'
    html = html.replace("/*__TONE__*/", "var AI_CFG=" + tone + ";")
    OUT.write_text(html, encoding="utf-8")
    print(f"scenes={len(scenes)} tags={len(tags)} rows={len(rows)} fallback={len(fb)}")
    print(f"books={len(books)/1024:.0f}KB  words={len(words)/1024:.0f}KB")
    print(f"fonts={len(fonts)/1024:.0f}KB  data={len(blob)/1024:.0f}KB  "
          f"html={OUT.stat().st_size/1024:.0f}KB  -> {OUT}")



# 模板从文件读：线上快照反推而来，含全部最新改动（反馈框/文案/①②③）。
# 纹理、插画、字体在模板里已是静态内容，只有 DATA 和字体需要动态注入。
TEMPLATE = (WORK / "template.html").read_text(encoding="utf-8")

if __name__ == "__main__":
    main()
