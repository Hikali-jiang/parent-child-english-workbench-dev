#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""绘本带读（P0）回归。

用法: python3 test_books.py [页面路径或URL]
覆盖：入口条 -> 主题列表 -> 打开主题 -> 正文块(e/n/t) -> 隐藏中文提示
      -> 返回列表 -> 收起；顺带查不写 localStorage、320px 不横向溢出。
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT = Path(__file__).resolve().parent.parent / "亲子口语工作台.html"
target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT.as_uri()

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(target, wait_until="domcontentloaded", timeout=30000)
    pg.wait_for_timeout(600)

    # 0. 从默认亲子口语视图切到绘本带读（导航改造后两个模块是独立视图）
    pg.locator("#tabBook").click()
    pg.wait_for_timeout(300)
    assert pg.locator("#viewLab").is_visible(), "启蒙实操台视图没显示"
    assert pg.locator("#paneBook").is_visible(), "绘本带读视图没显示"

    # 1. 入口条（进入绘本视图即展开列表，无需再点入口）
    assert pg.locator("#bookBar").count() == 1, "缺入口条"
    assert pg.locator("#bookBar").is_visible(), "入口条不可见"
    n_theme = pg.locator("#bookCount").inner_text().strip()
    assert n_theme.startswith("19"), f"主题数不对: {n_theme}"

    # 2. 19 个主题已直接铺开
    assert pg.locator("#bookPanel").is_visible(), "面板没展开"
    assert pg.locator(".bkTopic").count() == 19, f"主题卡数不对: {pg.locator('.bkTopic').count()}"
    assert pg.locator("#bookRead").is_hidden(), "未点主题就出现了阅读页"

    # 3. 打开第一个主题（农场里的小机关）
    first = pg.locator(".bkTopic").first
    title0 = first.locator(".bt").evaluate("e => e.firstChild.textContent").strip()
    first.click()
    pg.wait_for_timeout(300)
    assert pg.locator("#bookRead").is_visible(), "阅读页没出现"
    assert pg.locator("#bookList").is_hidden(), "列表没收起"
    assert pg.locator(".bkTitle").inner_text().strip() == title0, "标题对不上"
    assert "原书" in pg.locator(".bkMeta").inner_text(), "没显示原书/适读信息"

    n_pages = pg.locator(".bkPage").count()
    n_e = pg.locator(".bkBody .e").count()
    n_n = pg.locator(".bkBody .n").count()
    n_t = pg.locator(".bkBody .t").count()
    assert n_pages >= 5, f"页数不对: {n_pages}"
    assert n_e >= 10, f"英文块太少: {n_e}"
    assert n_n >= 5, f"中文提示块太少: {n_n}"
    assert n_t >= 3, f"家长提示块太少: {n_t}"
    # 第一块必须是英文
    assert pg.locator(".bkBody .e").first.inner_text().strip(), "第一块为空"

    # 4. 隐藏中文提示 -> n 块不可见，e/t 仍在
    pg.locator(".bkTools button:first-child").click()
    pg.wait_for_timeout(200)
    assert not pg.locator(".bkBody .n").first.is_visible(), "隐藏后 n 块还可见"
    assert pg.locator(".bkBody .e").first.is_visible(), "隐藏中文把英文也藏了"
    pg.locator(".bkTools button:first-child").click()
    pg.wait_for_timeout(200)
    assert pg.locator(".bkBody .n").first.is_visible(), "再点没恢复中文"

    # 4b. 长按生词 -> 底部卡片（音标 + 中文 + 本页说法 + 发音按钮）
    assert pg.locator(".bkBody .e .w").count() >= 20, "生词标记太少"
    w = pg.locator(".bkBody .e .w").first
    key = w.get_attribute("data-w")
    box = w.bounding_box()
    pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    pg.mouse.down()
    pg.wait_for_timeout(600)
    pg.mouse.up()
    pg.wait_for_timeout(200)
    assert pg.locator("#wordSheet").is_visible(), "长按后词卡没出现"
    assert pg.locator("#wsWord").inner_text().strip() == key, "词卡单词不对"
    assert pg.locator("#wsCn").inner_text().strip(), "词卡没中文"
    assert pg.locator("#wsPh").inner_text().strip(), f"{key} 没音标"
    assert "本页说法" in pg.locator("#wsCtx").inner_text(), "没带上下文"
    # 播放按钮：有音频的词应可用，点了不报错
    if not pg.locator("#wsPlay").is_disabled():
        pg.locator("#wsPlay").click()
        pg.wait_for_timeout(300)
        src = pg.evaluate("() => window.wordPlayer && wordPlayer.src")
        assert src and "sharecode=" in src, f"发音 URL 没带 sharecode: {src}"
        assert ".mp3" in src, f"发音 URL 缺 .mp3 后缀: {src}"
        import pathlib as _p, urllib.parse as _u
        fname = _u.urlparse(src).path.rsplit("/", 1)[-1]
        assert (_p.Path(__file__).resolve().parent.parent / "audio" / "words" / fname).exists(), \
            f"发音文件不存在: {fname}"
    pg.locator("#wsClose").click()
    pg.wait_for_timeout(150)
    assert pg.locator("#wordSheet").is_hidden(), "词卡没收起"
    pg.locator("#lookupBtn").click()
    pg.wait_for_timeout(200)
    assert pg.locator(".bkBody .e .w").count() == 0, "关查词后还有可点词"
    pg.locator("#lookupBtn").click()
    pg.wait_for_timeout(200)
    assert pg.locator(".bkBody .e .w").count() >= 20, "再开查词没恢复"

    # 5. 返回列表
    pg.locator("#bookBack").click()
    pg.wait_for_timeout(200)
    assert pg.locator("#bookList").is_visible(), "返回后列表没回来"
    assert pg.locator("#bookRead").is_hidden(), "返回后阅读页没收起"

    # 6. 收起
    pg.locator("#bookClose").click()
    pg.wait_for_timeout(200)
    assert pg.locator("#bookPanel").is_hidden(), "收起失败"
    assert pg.locator("#bookOpen").get_attribute("aria-expanded") == "false", "aria-expanded 没归位"

    # 7. 不污染：localStorage 里不该出现带读相关键，也不该新建练习/复习记录
    keys = pg.evaluate("() => Object.keys(localStorage)")
    assert not [k for k in keys if "book" in k.lower()], f"带读写了 localStorage: {keys}"
    assert "practice.v1" not in keys, f"带读污染了练习统计: {keys}"

    # 8. 320px 窄屏不横向溢出（打开一篇最长的主题）
    pg.set_viewport_size({"width": 320, "height": 700})
    pg.locator("#bookOpen").click()
    pg.wait_for_timeout(200)
    pg.locator(".bkTopic").nth(10).click()   # 叫醒春天的小动物：最长
    pg.wait_for_timeout(300)
    overflow = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert overflow <= 1, f"320px 横向溢出 {overflow}px"

    assert not errs, f"页面报错: {errs[:3]}"
    print(f"✓ 带读 P0 通过：{n_theme} / 主题 {title0} 共 {n_pages} 页、英文 {n_e} 块、中文 {n_n} 块、提示 {n_t} 块；隐藏中文/长按查词(音标+词义+发音)/返回/收起/窄屏/无污染全过")
    b.close()
