#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证 A 组书摘补丁（选书工具箱）卡片命中、来源标注、旧卡不被抢、边界不被破坏。"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
DEFAULT = Path("/tmp/pcew-dev-live/亲子口语工作台.html")
target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT.as_uri()

NEW = [
    ("孩子读一本英文绘本老卡壳，怎么判断这本书难不难？五指法则具体怎么数？", "f15"),
    ("五指法则怎么用", "f15"),
    ("怎么判断英文书对孩子太难", "f15"),
    ("怎么给孩子挑一本既读得懂、他又愿意读的英文书？", "f16"),
    ("I PICK 是什么", "f16"),
    ("给孩子挑英文书有什么原则", "f16"),
    ("怎么选英文绘本", "f16"),
]
OLD = [
    ("分级读物怎么选？蓝思、AR 这些级别怎么看？", "f11"),
    ("亲子共读具体怎么做？", "f05"),
    ("英文绘本要不要逐句翻译？", "f06"),
    ("自然拼读是什么？什么时候学合适？", "f12"),
    ("孩子四五岁了才开始，是不是太晚了？", "d13"),
]

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(target, wait_until="domcontentloaded", timeout=30000)
    pg.wait_for_timeout(500)
    for q, want in NEW:
        hit = pg.evaluate("q => aiMatch(q)", q)
        cid = hit.get("card", {}).get("id") if hit.get("card") else hit.get("type")
        src = hit.get("src", "")
        print(f"{want}: 命中={cid} 出处={src} | {q[:22]}")
        assert cid == want, f"期望 {want} 实际 {cid}"
        assert "不能错过的英语启蒙" in src, f"来源标注不对: {src}"
    for q, want in OLD:
        hit = pg.evaluate("q => aiMatch(q)", q)
        cid = hit.get("card", {}).get("id") if hit.get("card") else hit.get("type")
        assert cid == want, f"旧卡被抢: {q} 期望 {want} 实际 {cid}"
    print("旧卡不被抢 ✓")
    assert pg.evaluate("()=>aiMatch('给我几句吃饭时的英语').type") == "route", "句子类路由被破坏"
    assert pg.evaluate("()=>aiMatch('帮我规划一下我家孩子').type") == "route", "诊断类路由被破坏"
    assert pg.evaluate("()=>aiMatch('今天天气怎么样').type") == "unknown", "兜底被破坏"
    print("边界路由全部保持 ✓")
    assert not errs, errs
    b.close()
    print("✓ A 组书摘补丁卡片命中/标注/旧卡/边界全通过")
