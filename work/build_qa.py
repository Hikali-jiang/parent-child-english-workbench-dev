#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""编译问答底稿 -> qa.json（供 build_page.py 内嵌进页面）。

    python3 build_qa.py

从 qa_cards.py 读卡片与路由话术，校验后输出紧凑 JSON。
校验：id 唯一、字段齐全、19 篇来源尽量覆盖、路由话术齐。
"""
import json
import pathlib

from qa_cards import CARDS, ROUTES, QUOTA_REPLY, WIKI_URL

WORK = pathlib.Path(__file__).resolve().parent
OUT = WORK / "qa.json"
RAW = WORK / "qa_raw.json"

SRC_EXPECT = {
    "路线全景：从零到自主，三条线一起走",
    "认知是起点：决定方向的，从来不是资源",
    "英语不是学科，是一项要“长出来”的能力",
    "习得，不是学得：语言能力的真正来源",
    "可理解输入：听得懂，才算数",
    "顺序不可颠倒：先听说，后读写",
    "敏感期不是倒计时：晚一点也能走对",
    "从反应到开口：输出的阶梯",
    "有效启蒙的判定标准：过程看什么，结果看什么",
    "七本启蒙经典的共识与分歧：一套可迁移的判断框架",
    "三线并行的全路径地图",
    "通向自主阅读：七种读法",
    "动画高效用法与自主交流",
    "复述能力七阶段",
    "启蒙从听开始：三大法宝",
    "亲子共读的操作法",
    "分级阅读与以测促学",
    "自然拼读：听说到读写的桥",
    "从输入到输出：现在该做什么",
}


def main():
    seen = set()
    cards = []
    for c in CARDS:
        cid, sec, src, q, alt, keys, a = c
        assert cid not in seen, f"重复 id: {cid}"
        seen.add(cid)
        assert sec in ("道", "法", "外"), f"{cid} sec 错: {sec}"
        assert q and a and src, f"{cid} 字段空"
        assert isinstance(alt, list) and isinstance(keys, list), f"{cid} alt/keys 类型错"
        cards.append({
            "id": cid, "sec": sec, "src": src, "q": q,
            "alt": alt, "keys": keys, "a": a,
        })

    src_got = {c["src"] for c in cards}
    missing = SRC_EXPECT - src_got
    assert not missing, f"未覆盖篇目: {missing}"

    # 路由完整性
    r_ids = [r["id"] for r in ROUTES]
    assert "r_sentence" in r_ids and "r_diagnosis" in r_ids and "r_unknown" in r_ids, "路由缺项"
    for r in ROUTES:
        assert r["answer"], f"{r['id']} 话术空"

    data = {
        "v": 1,
        "cards": cards,
        "routes": ROUTES,
        "quota": QUOTA_REPLY,
        "wiki": WIKI_URL,
        "daily": 3,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                   encoding="utf-8")
    print(f"卡片 {len(cards)} 条（道 {sum(1 for c in cards if c['sec']=='道')} / 法 {sum(1 for c in cards if c['sec']=='法')} / 外 {sum(1 for c in cards if c['sec']=='外')}）")
    print(f"覆盖篇目 {len(src_got)}/{len(SRC_EXPECT)}  路由 {len(ROUTES)} 条")
    print(f"-> {OUT}  {OUT.stat().st_size/1024:.1f}KB")


if __name__ == "__main__":
    main()
