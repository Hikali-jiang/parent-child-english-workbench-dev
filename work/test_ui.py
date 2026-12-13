#!/usr/bin/env python3
"""校验页面在手机端能正常渲染、取句、初始化。

用法: python3 test_ui.py [页面路径或URL]
默认用仓库根目录的 亲子口语工作台.html。
需要 playwright + chrome。音频真实播放靠 test_voice_online.py 或真机验证。
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT = Path(__file__).resolve().parent.parent / "亲子口语工作台.html"
target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT.as_uri()

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for w in (390, 320, 430):
        pg = b.new_page(viewport={"width": w, "height": 844}, is_mobile=True, has_touch=True)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(target, wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_timeout(1200)
        assert pg.locator("#go").count() == 1, f"{w}px 缺取句按钮"
        assert pg.locator(".feedbackBox").count() == 1, f"{w}px 缺反馈框"
        pg.locator("#go").click()
        pg.wait_for_timeout(600)
        n = pg.locator(".say").count()
        assert n >= 5, f"{w}px 取句不足5条: {n}"
        assert not errs, f"{w}px 页面报错: {errs[:2]}"
        print(f"{w}px: 取句{n}条、反馈框在、无报错 ✓")
        pg.close()
    b.close()
