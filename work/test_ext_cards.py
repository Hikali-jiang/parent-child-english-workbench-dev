#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证 4 张外部增量卡片命中正确、来源标注、边界不被破坏。"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
DEFAULT = Path("/tmp/pcew-dev-live/亲子口语工作台.html")
target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT.as_uri()

CASES = [
    ("我英语基础不好、发音也不标准，还能自己带孩子做启蒙吗？", "w01", "外部参考"),
    ("我家不是双语家庭，家里长辈都说中文，这样能做英语启蒙吗？", "w02", "外部参考"),
    ("同一个东西英文说法要不要固定？今天说 come here 明天换个说法可以吗？", "w03", "外部参考"),
    ("做英文启蒙中文会不会退化？母语强势会不会妨碍学英语？", "w04", "外部参考"),
]

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True)
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(target, wait_until="domcontentloaded", timeout=30000); pg.wait_for_timeout(500)
    if pg.locator("#navOpenBtn").count() and pg.locator("#navOpenBtn").is_visible():
        pg.locator("#navOpenBtn").click(); pg.wait_for_timeout(120)
    pg.locator("#navRail [data-view='ai']").click(); pg.wait_for_timeout(200)
    for q, want_id, want_src in CASES:
        hit = pg.evaluate("q => aiMatch(q)", q)
        cid = hit.get("card",{}).get("id") if hit.get("card") else None
        src = hit.get("src","")
        print(f"{want_id}: 命中={cid} 出处={src} | {q[:20]}")
        assert cid == want_id, f"期望 {want_id} 实际 {cid}"
        assert want_src in src, f"来源标注不对: {src}"
    # 边界仍生效
    assert pg.evaluate("()=>aiMatch('给我几句吃饭时的英语').type") == "route", "句子类路由被破坏"
    assert pg.evaluate("()=>aiMatch('帮我规划一下我家孩子').type") == "route", "诊断类路由被破坏"
    assert pg.evaluate("()=>aiMatch('今天天气怎么样').type") == "unknown", "兜底被破坏"
    print("边界路由全部保持 ✓")
    assert not errs, errs
    b.close()
    print("✓ 4 张外部卡片命中/标注/边界全通过")
