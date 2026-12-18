#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""左侧导航外壳专项回归。

用法: python3 test_nav.py [页面路径或URL]
覆盖：手机默认收起/桌面默认展开、启蒙实操台直达亲子口语、页内切绘本、
      4 个一级入口与占位文案、锁定收起、切视图停音频、320px 不溢出、
      音频 sharecode 仍在、反馈框仍在。
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT = Path(__file__).resolve().parent.parent / "亲子口语工作台.html"
target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT.as_uri()

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)

    # ---------- 手机：默认收起，点汉堡才展开 ----------
    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(target, wait_until="domcontentloaded", timeout=30000)
    pg.wait_for_timeout(500)

    assert pg.evaluate("()=>navState.collapsed") is True, "手机应默认收起导航"
    assert pg.locator("#navRail").is_hidden(), "手机收起时导航应隐藏"
    assert pg.locator("#navOpenBtn").is_visible(), "收起时应有汉堡按钮"
    # 默认落在亲子口语
    assert pg.locator("#viewLab").is_visible(), "默认应落在启蒙实操台"
    assert pg.locator("#paneSpeak").is_visible(), "默认应落在亲子口语"
    assert pg.locator("#paneBook").is_hidden(), "绘本视图默认应隐藏"
    assert pg.locator("#go").count() == 1, "亲子口语取句键丢了"
    assert pg.locator(".feedbackBox").count() == 1, "反馈框丢了"
    print("手机默认：导航收起、落在亲子口语、反馈框在 ✓")

    # 展开抽屉 -> 四个一级入口
    pg.locator("#navOpenBtn").click()
    pg.wait_for_timeout(200)
    assert pg.locator("#navRail").is_visible(), "点汉堡后导航没展开"
    labels = pg.locator("#navRail [data-view]").all_inner_texts()
    joined = " ".join(labels)
    for w in ("启蒙实操台", "AI 问一问", "经验分享", "个人中心"):
        assert w in joined, f"缺一级入口: {w} ({joined})"
    print("四个一级入口齐：" + " / ".join(x.strip() for x in labels) + " ✓")

    # 二级子项切绘本（抽屉里点“绘本带读”）
    pg.locator("#labSub [data-pane='book']").click()
    pg.wait_for_timeout(300)
    assert pg.locator("#paneBook").is_visible(), "点二级子项没切到绘本"
    assert pg.locator("#paneSpeak").is_hidden(), "切绘本后亲子口语没隐藏"
    assert pg.locator("#bookCount").inner_text().strip().startswith("19"), "绘本列表没起来"
    assert pg.locator("#navRail").is_hidden(), "手机选完应自动收起抽屉"
    print("二级切换：亲子口语 → 绘本带读，抽屉自动收起 ✓")

    # 切回亲子口语，确认音频 sharecode 逻辑仍在
    pg.locator("#navOpenBtn").click(); pg.wait_for_timeout(150)
    pg.locator("#labSub [data-pane='speak']").click(); pg.wait_for_timeout(250)
    pg.locator("#go").click(); pg.wait_for_timeout(400)
    assert pg.locator(".say").count() >= 5, "切回后取句失败"
    sh = pg.evaluate("()=>typeof SHARE!=='undefined' ? SHARE : ''")
    assert sh == "E64BGTRYF7", f"sharecode 被改动: {sh}"
    print("切回亲子口语：取句正常、sharecode 保持 ✓")

    # 占位页：经验分享 / 个人中心
    for view, title in (("share", "经验分享"), ("me", "个人中心")):
        pg.locator("#navOpenBtn").click(); pg.wait_for_timeout(120)
        pg.locator(f"#navRail [data-view='{view}']").click(); pg.wait_for_timeout(200)
        v = pg.locator("#view" + view.capitalize())
        assert v.is_visible(), f"{title} 视图没显示"
        assert title in v.inner_text(), f"{title} 标题不对"
        assert "该模块正在准备中，敬请期待" in v.inner_text(), f"{title} 占位文案不对"
    # AI 问一问已是真实界面（阶段0），不再是占位
    pg.locator("#navOpenBtn").click(); pg.wait_for_timeout(120)
    pg.locator("#navRail [data-view='ai']").click(); pg.wait_for_timeout(200)
    assert pg.locator("#viewAI").is_visible(), "AI 视图没显示"
    assert pg.locator("#aiChat").count() == 1, "AI 对话区没渲染"
    assert pg.locator("#viewShare").is_hidden() and pg.locator("#viewMe").is_hidden(), "切视图没互斥"
    print("两个占位页文案 + AI 真实界面 ✓")

    # 回到 lab（选完入口抽屉自动收起）
    pg.locator("#navOpenBtn").click()
    pg.locator("#navRail [data-view='lab']").click(); pg.wait_for_timeout(200)
    assert pg.locator("#navRail").is_hidden(), "选完 lab 后抽屉应收起"
    assert pg.locator("#paneSpeak").is_visible(), "回 lab 后默认应回亲子口语"
    # 触发一次朗读（设上 activeAudio），切到绘本后应被 stopReading 清空
    pg.locator(".say").first.click(); pg.wait_for_timeout(150)
    assert pg.evaluate("()=>!!activeAudio"), "朗读没启动"
    pg.locator("#tabBook").click(); pg.wait_for_timeout(150)
    assert pg.locator("#paneBook").is_visible(), "切绘本失败"
    assert pg.evaluate("()=>!activeAudio"), "切视图没停掉朗读"

    # 320px 不横向溢出（占位页 + 实操台各查一次）
    for view in ("lab", "share"):
        pg.set_viewport_size({"width": 320, "height": 700})
        if view == "lab":
            pg.locator("#navOpenBtn").click(); pg.wait_for_timeout(100)
            pg.locator("#navRail [data-view='lab']").click(); pg.wait_for_timeout(150)
        else:
            pg.locator("#navOpenBtn").click(); pg.wait_for_timeout(100)
            pg.locator("#navRail [data-view='share']").click(); pg.wait_for_timeout(150)
        overflow = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 1, f"320px 视图 {view} 横向溢出 {overflow}px"
    print("320px：实操台与占位页均不横向溢出 ✓")

    assert not errs, f"手机页面报错: {errs[:3]}"
    pg.close()

    # ---------- 桌面：默认展开，锁定后保持收起 ----------
    pg2 = b.new_page(viewport={"width": 1280, "height": 900})
    errs2 = []
    pg2.on("pageerror", lambda e: errs2.append(str(e)))
    pg2.goto(target, wait_until="domcontentloaded", timeout=30000)
    pg2.wait_for_timeout(500)
    assert pg2.evaluate("()=>navState.collapsed") is False, "桌面应默认展开导航"
    assert pg2.locator("#navRail").is_visible(), "桌面导航应可见"
    railw = pg2.locator("#navRail").evaluate("e=>e.getBoundingClientRect().width")
    assert railw >= 190, f"桌面展开宽度不对: {railw}"
    pg2.locator("#navLock").click(); pg2.wait_for_timeout(200)
    assert pg2.evaluate("()=>navState.locked") is True, "锁定没生效"
    assert pg2.evaluate("()=>navState.collapsed") is True, "锁定应收起导航"
    railw2 = pg2.locator("#navRail").evaluate("e=>e.getBoundingClientRect().width")
    assert railw2 < railw, f"收起后应变窄栏: {railw2} vs {railw}"
    # 刷新后仍保持锁定收起
    pg2.reload(wait_until="domcontentloaded"); pg2.wait_for_timeout(400)
    assert pg2.evaluate("()=>navState.locked") is True, "刷新后锁定状态丢了"
    assert pg2.evaluate("()=>navState.collapsed") is True, "刷新后收起状态丢了"
    print("桌面：默认展开、可锁定收起、刷新保持 ✓")
    assert not errs2, f"桌面页面报错: {errs2[:3]}"
    pg2.close()

    b.close()
    print("✓ 导航外壳全部通过：手机/桌面默认态、四入口、二级切换、占位页、锁定、sharecode、窄屏，无报错")
