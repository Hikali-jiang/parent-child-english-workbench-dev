#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 books.json 提取生词，用 ECDICT 生成 words.json（词义+音标+音频文件名）。

    python3 build_words.py

生词定义：带读稿里除 top300 高频词之外的词形（约 750 个）。
只给生词生成词卡，熟词不标记，避免破坏「看着念」的流畅度。

输出：
  words.json     {"w": {word: [phonetic, cn, audio_id]}}，audio_id 为空表示不发音
  missing.txt    ECDICT 查不到、也没人工表的词（飞书改稿后看这个文件补）
  audio_manifest.json  需要生成 MP3 的词 -> 文件名（供 build_audio.py 用）

ECDICT 数据来自 skywind3000/ECDICT（MIT），ecdict.csv 63MB 不进仓库，
页面只带裁好的 750 条。要重建时重新下载：
  curl -sL -o ecdict.csv https://raw.githubusercontent.com/skywind3000/ECDICT/master/ecdict.csv
"""
import collections
import csv
import hashlib
import json
import pathlib
import re
import sys

WORK = pathlib.Path(__file__).resolve().parent
BOOKS = WORK / "books.json"
ECDICT = WORK / "ecdict.csv"
OUT = WORK / "words.json"
MISSING = WORK / "missing.txt"
AUDIO_MANIFEST = WORK / "audio_manifest.json"
TOP_N = 300

# 手工表优先级最高。三类：故事角色（别翻成普通词）、拟声词（词典给不出人话）、
# 在这套稿子里有特殊含义的词（trunk=象鼻 而不是树干）。
# cn 要求：3-10 字，给妈妈看的，不是词典义项堆砌。
MANUAL = {
    # 故事角色 / 专名
    "maisy": ("", "小鼠波波（故事里的小老鼠）", 1),
    "charley": ("", "查理（波波的好朋友）", 1),
    "jojo": ("", "乔乔（故事里的小动物）", 1),
    "ducky": ("", "小鸭（故事里的角色）", 1),
    "bella": ("", "贝拉（故事里的小动物）", 1),
    "gyuri": ("", "古力（小超人的名字）", 1),
    "leo": ("", "里奥（故事里的小狮子）", 1),
    "huggy": ("", "抱抱（拟声的亲昵说法）", 1),
    "bizzy": ("", "小熊布奇（故事角色）", 1),
    "cyril": ("", "西里尔（故事里的角色）", 1),
    "eddie": ("", "埃迪（故事里的角色）", 1),
    "campbell": ("", "坎贝尔（作者名）", 1),
    "mr": ("", "先生", 1),
    "rod": ("", "罗德（人名）", 1),
    # 绘本语境里的特殊含义
    "trunk": ("trʌŋk", "大象的鼻子；消防车车箱", 1),
    "flies": ("flai", "苍蝇；飞（fly 的第三人称单数）", 1),
    "bark": ("bɑːrk", "狗叫声；吠", 1),
    "barks": ("bɑːrks", "狗叫声；吠", 1),
    "left": ("left", "左边", 1),
    "right": ("raɪt", "右边", 1),
    "bumpy": ("ˈbʌmpi", "凹凸不平的", 1),
    "fluffy": ("ˈflʌfi", "毛茸茸的", 1),
    "furrowed": ("ˈfɜːroʊd", "皱起的（眉头）", 1),
    "glasses": ("ˈɡlæsɪz", "眼镜", 1),
    "well": ("wel", "嗯……（接话用）", 1),
    "ring": ("rɪŋ", "响铃； ringing 叮铃铃", 1),
    "back": ("bæk", "回去；后面", 1),
    "turn": ("tɜːrn", "轮流；转", 1),
    "wave": ("weɪv", "挥手；海浪", 1),
    "water": ("ˈwɔːtər", "水；浇水", 1),
    "duck": ("dʌk", "鸭子", 1),
    "comb": ("koʊm", "梳子；梳", 1),
    "clip": ("klɪp", "剪", 1),
    "gear": ("ɡɪr", "装备", 1),
    "tank": ("tæŋk", "氧气瓶（潜水用）", 1),
    "fins": ("fɪnz", "脚蹼", 1),
    "lever": ("ˈlevər", "拉杆", 1),
    "tickets": ("ˈtɪkɪts", "车票", 1),
    "coral": ("ˈkɔːrəl", "珊瑚", 1),
    "starfish": ("ˈstɑːrfɪʃ", "海星", 1),
    "seahorse": ("ˈsiːhɔːrs", "海马", 1),
    "jellyfish": ("ˈdʒelɪfɪʃ", "水母", 1),
    "hedgehog": ("ˈhedʒhɑːɡ", "刺猬", 1),
    "slug": ("slʌɡ", "鼻涕虫", 1),
    "raccoon": ("ræˈkuːn", "浣熊", 1),
    "porcupine": ("ˈpɔːrkjupaɪn", "豪猪", 1),
    "platypus": ("ˈplætɪpʊs", "鸭嘴兽", 1),
    "pelican": ("ˈpelɪkən", "鹈鹕", 1),
    "flamingoes": ("fləˈmɪŋɡoʊz", "火烈鸟", 1),
    "toucan": ("ˈtuːkæn", "巨嘴鸟", 1),
    "geese": ("ɡiːs", "鹅（复数）", 1),
    "scuba": ("ˈskuːbə", "水肺潜水", 1),
    "goggles": ("ˈɡɑːɡlz", "潜水镜", 1),
    "wetsuit": ("ˈwetsuːt", "潜水衣", 1),
    "sandcastle": ("ˈsændkæsl", "沙堡", 1),
    "wheelbarrow": ("ˈwiːlbæroʊ", "独轮手推车", 1),
    "raindrops": ("ˈreɪndrɑːps", "雨滴", 1),
    "blossoming": ("ˈblɑːsəmɪŋ", "开花", 1),
    "snoring": ("ˈsnɔːrɪŋ", "打呼噜", 1),
    "glowing": ("ˈɡloʊɪŋ", "发光", 1),
    "puffing": ("ˈpʌfɪŋ", "喷气；喘气", 1),
    "kitty": ("ˈkɪti", "小猫", 1),
    "tummy": ("ˈtʌmi", "小肚子", 1),
    "belly": ("ˈbeli", "肚子", 1),
    "navel": ("ˈneɪvl", "肚脐", 1),
    "peekaboo": ("", "躲猫猫", 1),
    "squishy": ("ˈskwɪʃi", "软乎乎的", 1),
    "scrub": ("skrʌb", "搓洗", 1),
    "squeeze": ("skwiːz", "挤", 1),
    "dig": ("dɪɡ", "挖", 1),
    "scoop": ("skuːp", "舀；挖", 1),
    "pinch": ("pɪntʃ", "捏", 1),
    "stuck": ("stʌk", "卡住了", 1),
    "tugging": ("ˈtʌɡɪŋ", "扯；拽", 1),
    "swinging": ("ˈswɪŋɪŋ", "摇荡", 1),
    "wobbly": ("ˈwɑːbli", "摇摇晃晃的", 1),
    "crunchy": ("ˈkrʌntʃi", "脆脆的", 1),
    "creamy": ("ˈkriːmi", "奶油般的", 1),
    "thirsty": ("ˈθɜːrsti", "口渴的", 1),
    "yucky": ("ˈjʌki", "难吃的；脏兮兮的", 1),
    "yuck": ("jʌk", "呸（表示难吃）", 1),
    "superhero": ("ˈsuːpərhiːroʊ", "超级英雄", 1),
    "nighty": ("", "晚安（儿语）", 1),
    "huggy": ("", "抱抱", 1),
    "tug": ("tʌɡ", "拉；扯", 1),
    "lick": ("lɪk", "舔", 1),
    "tickle": ("ˈtɪkl", "挠痒痒", 1),
    "stroke": ("stroʊk", "抚摸", 1),
    "rub": ("rʌb", "揉；擦", 1),
    "wipe": ("waɪp", "擦", 1),
    "soapy": ("ˈsoʊpi", "有肥皂泡的", 1),
    "sponge": ("spʌndʒ", "海绵", 1),
    "towels": ("ˈtaʊəlz", "毛巾", 1),
    "bathroom": ("ˈbæθruːm", "浴室", 1),
    "surfboard": ("ˈsɜːrfbɔːrd", "冲浪板", 1),
    "hedgehogs": ("ˈhedʒhɑːɡz", "刺猬（复数）", 1),
    "mushrooms": ("ˈmʌʃruːmz", "蘑菇", 1),
    "acorns": ("ˈeɪkɔːrnz", "橡果", 1),
    "teacups": ("ˈtiːkʌps", "茶杯", 1),
    "popsicle": ("ˈpɑːpsɪkl", "冰棍", 1),
    "microphone": ("ˈmaɪkrəfoʊn", "麦克风", 1),
    "telescope": ("ˈtelɪskoʊp", "望远镜", 1),
    "safari": ("səˈfɑːri", "野生动物探险", 1),
    "conductor": ("kənˈdʌktər", "列车员", 1),
    "passengers": ("ˈpæsɪndʒərz", "乘客", 1),
    "valley": ("ˈvæli", "山谷", 1),
    "butterfly": ("ˈbʌtərflaɪ", "蝴蝶", 1),
    "cuddly": ("ˈkʌdli", "让人想抱抱的", 1),
    "graceful": ("ˈɡreɪsfl", "优雅的", 1),
    "gentle": ("ˈdʒentl", "温柔的", 1),
    "ladder": ("ˈlædər", "梯子", 1),
    "hose": ("hoʊz", "水管", 1),
    "frying": ("ˈfraɪɪŋ", "煎（食物）", 1),
    "peek-a-boo": ("", "躲猫猫", 1),
    "oink-oink": ("", "猪叫：哼哼", 0),
    "baa-baa": ("", "羊叫：咩咩", 0),
    "cluck-cluck-cluck": ("", "母鸡叫：咯咯", 0),
    "cheep-cheep-cheep": ("", "小鸡叫：叽叽", 0),
    "quack-quack": ("", "鸭子叫：嘎嘎", 0),
    "woof-woof": ("", "狗叫：汪汪", 0),
    "snip-snip": ("", "剪东西：咔嚓咔嚓", 0),
    "snip-snap": ("", "剪东西：咔嚓咔嚓", 0),
    "click-clack": ("", "咔哒咔哒（机关声）", 0),
    "vroom": ("", "汽车轰隆声", 0),
    "vroom-vroom": ("", "汽车轰隆声", 0),
    "vroom-vroom-vroom": ("", "汽车轰隆声", 0),
    "beep": ("", "喇叭声：哔", 0),
    "beep-beep": ("", "喇叭声：哔哔", 0),
    "whoosh": ("", "嗖的一声（风声）", 0),
    "zoom": ("", "嗖（快速移动）", 0),
    "zoom-zoom-zoom": ("", "嗖嗖嗖", 0),
    "mooooo": ("", "牛叫：哞——", 0),
    "grrr": ("", "吼声：嗷呜", 0),
    "grrowwll": ("", "老虎吼声：嗷呜", 0),
    "ssssss": ("", "蛇嘶嘶声", 0),
    "shhh": ("", "嘘（让人安静）", 0),
    "ding-ding-ding": ("", "叮叮叮（铃声）", 0),
    "tickle-tickle": ("", "挠痒痒", 0),
    "swish-swish": ("", "沙沙声", 0),
    "snap-snap": ("", "啪嗒啪嗒", 0),
    "yum-yum": ("", "真好吃（呀姆呀姆）", 0),
    "ta-da": ("", "哒哒（展示时的声音）", 0),
    "haha": ("", "哈哈（笑声）", 0),
    "yay": ("", "耶（欢呼）", 0),
    "oops": ("", "哎呀（出小意外）", 0),
    "ouch": ("", "哎哟（疼）", 0),
    "ow": ("", "哎哟（疼）", 0),
    "yummy": ("ˈjʌmi", "好吃的", 1),
    "hmm": ("", "嗯……（想事情）", 0),
    "umm": ("", "嗯……（犹豫）", 0),
    "splash": ("splæʃ", "扑通（溅水）", 0),
    "puff": ("pʌf", "噗（吹气）", 0),
    "poof": ("pʊf", "噗（喷气）", 0),
    "cluck": ("", "咯咯（母鸡叫）", 0),
    "cheep": ("", "叽叽（小鸡叫）", 0),
    "xxxx": ("", "（留白，让孩子自己说）", 0),
    "yum-yum-yum": ("", "真好吃（呀姆呀姆）", 0),
    "ta-daa": ("", "哒哒（变魔术的声音）", 0),
    "oooooh": ("", "哦——（惊喜）", 0), "ohhh": ("", "哦～（明白了）", 0),
    "ahhh": ("", "啊——（放松）", 0),
    "maisy's": ("", "波波的（所有格）", 1),
    "brmm": ("", "轰隆隆（汽车声）", 0),
    "nee-nah": ("", "呐呐（警车鸣笛）", 0),
    "looong": ("", "长长的（拉长音）", 1),
    "wiggle-wiggle": ("", "扭来扭去", 1),
    "faceoh": ("", "脸；哦（两词粘连，原稿待修）", 0),
    "handd": ("hænd", "手（原稿拼写待修）", 1),
    "it'sjojo's": ("", "它是乔乔的（原稿粘连）", 1),
    "hellllp": ("help", "救命（拉长音）", 1),
    "hide-and": ("", "躲猫猫（hide-and-seek 的前半）", 0),
}

IRREGULAR = {
    "geese": "goose", "feet": "foot", "men": "man", "children": "child",
    "mice": "mouse", "teeth": "tooth", "leaves": "leaf", "wolves": "wolf",
    "knives": "knife", "lives": "life", "wagged": "wag", "wiggles": "wiggle",
    "wiggly": "wiggly", "flutters": "flutter", "blinks": "blink",
    "flies": "fly", "wagging": "wag", "babies": "baby", "kisses": "kiss",
    "buses": "bus", "boxes": "box", "dishes": "dish", "watches": "watch",
    "ponies": "pony", "ladies": "lady", "berries": "berry",
}

# 词典义项太长时只取第一个中文义，限长
CN_MAX = 22


def norm(w):
    return w.lower().replace("’", "'").strip("-'")


def load_ecdict():
    if not ECDICT.exists():
        raise SystemExit(f"缺 {ECDICT}，先下载：curl -sL -o {ECDICT} https://raw.githubusercontent.com/skywind3000/ECDICT/master/ecdict.csv")
    out = {}
    with open(ECDICT, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            w = norm(row.get("word") or "")
            if not w or w in out:
                continue
            ph = (row.get("phonetic") or "").strip()
            tr = (row.get("translation") or "").strip()
            out[w] = (ph, tr)
    return out


def short_cn(tr):
    if not tr:
        return ""
    # ECDICT 的 translation 里换行是字面量 \n，不是真换行
    tr = tr.replace("\\n", "\n")
    pos = r"(?:n|v|vt|vi|adj|adv|a|ad|prep|int|pron|conj|art|num|aux)"
    m = re.search(r"(?:^|\n)\s*" + pos + r"\.\s*([^\n]+)", tr)
    first = (m.group(1) if m else tr.split("\n")[0]).strip()
    first = re.sub(r"^\s*" + pos + r"\.\s*", "", first)
    first = re.sub(r"\[.*?\]", "", first).strip(" ；;，,")
    # 只留第一个义项：给妈妈看的，不是词典义项堆砌
    first = re.split(r"[；;，,]", first)[0].strip(" ，,")
    return first[:CN_MAX]


def candidates(w):
    """先给词根，再给原形。ECDICT 的 -s 变形常常收录了奇怪义项
    （puts=卖出选择权、fingers=梳状剔除器），给孩子用必须回到词根义。"""
    if w in IRREGULAR:
        yield IRREGULAR[w]
    seen = []
    def add(c):
        if c and c != w and c not in seen:
            seen.append(c)
    if w.endswith("ies") and len(w) > 4:
        add(w[:-3] + "y")
    for suf, extra in (("s", ""), ("es", ""), ("'s", ""), ("er", ""), ("ly", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            add(w[:-len(suf)] + extra)
    for c in seen:
        yield c
    for suf, add in (("ing", ""), ("ing", "e"), ("ed", ""), ("ed", "e")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            yield w[:-len(suf)] + add
    yield w


def main():
    books = json.loads(BOOKS.read_text(encoding="utf-8"))
    freq = collections.Counter()
    for b in books["b"]:
        for label, blocks in b["pg"]:
            for t, s in blocks:
                if t == "e":
                    for x in re.findall(r"[A-Za-z][A-Za-z'’\-]*", s):
                        x = norm(x)
                        if x:
                            freq[x] += 1
    top = {w for w, _ in freq.most_common(TOP_N)}
    # MANUAL 里的词即使频次高也要能查（trunk/bark 这类多义词最容易坑家长）
    rare = [w for w, _ in freq.most_common() if w not in top or w in MANUAL]
    ec = load_ecdict()

    words, missing, audio = {}, [], {}
    for w in rare:
        ph, cn, speakable = "", "", 1
        if w in MANUAL:
            ph, cn, speakable = MANUAL[w]
        else:
            for c in candidates(w):
                if c in ec:
                    ph, tr = ec[c]
                    cn = short_cn(tr)
                    if c != w and cn:
                        cn = f"{cn}（{c}）" if len(cn) < 12 else cn
                    break
        if not cn:
            missing.append(w)
            cn = ""
        aid = ""
        if speakable and cn:
            aid = hashlib.md5(w.encode()).hexdigest()[:10] + ".mp3"
            audio[w] = aid + ".mp3"
        words[w] = [ph, cn, aid]

    blob = {"w": words, "top": TOP_N}
    OUT.write_text(json.dumps(blob, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    MISSING.write_text("\n".join(missing) + ("\n" if missing else ""), encoding="utf-8")
    AUDIO_MANIFEST.write_text(json.dumps(audio, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"词频总数 {len(freq)} | 熟词 top{TOP_N} | 生词 {len(rare)}")
    print(f"有中文 {sum(1 for v in words.values() if v[1])} | 缺释义 {len(missing)} | 需发音 {len(audio)}")
    print(f"缺释义词: {' '.join(missing[:40])}")
    print(f"-> {OUT.name} {OUT.stat().st_size/1024:.0f}KB, {MISSING.name}, {AUDIO_MANIFEST.name}")


if __name__ == "__main__":
    main()
