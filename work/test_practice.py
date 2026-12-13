#!/usr/bin/env python3
"""P0 练习模式端到端回归。

用法: python3 test_practice.py [页面路径或URL]
走完整流程：取句 → 开始练习 → 遮住 → 揭晓 → 自评打勾/再来 → 完成 → 统计落盘。
音频真实播放依赖线上域名，这里只验证交互状态机与统计，不依赖音频加载成功。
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
    pg.wait_for_timeout(800)

    # 1) 取句
    pg.locator("#go").click()
    pg.wait_for_timeout(500)
    n = pg.locator(".card").count()
    assert n == 5, f"应出5句, 实为{n}"
    assert pg.locator("#practiceStart").count() == 1, "缺开始练习按钮"
    assert pg.locator("#practice").is_hidden(), "练习面板初始应隐藏"

    # 2) 开始练习
    pg.locator("#practiceStart").click()
    pg.wait_for_timeout(300)
    assert pg.locator("#practice").is_visible(), "点开始后练习面板应显示"
    assert pg.locator(".pEn.mask").count() == 1, "英文应处于遮住态"
    total = pg.locator("#pProgress").inner_text()
    assert "1 / 5" in total, f"进度应为1/5, 实为{total}"

    # 3) 走完 5 句：前3句点"会了"，后2句点"再来一次"
    for i in range(5):
        assert pg.locator(".pEn.mask").count() == 1, f"第{i+1}句应遮住"
        pg.locator("#pActsSlot button").first.click()   # 揭晓
        pg.wait_for_timeout(120)
        assert pg.locator(".pEn.mask").count() == 0, "揭晓后英文应可见"
        if i < 3:
            pg.locator("#pActsSlot button.yes").click()  # 会了
        else:
            pg.locator("#pActsSlot button:not(.yes)").first.click()  # 再来
        pg.wait_for_timeout(120)

    # 4) 完成态
    assert "会了 3 / 5" in pg.locator("#pStage").inner_text(), "完成统计不对"
    assert "2 句标了「再来」" in pg.locator("#pStage").inner_text(), "再来提示不对"

    # 5) 统计落盘
    rec = pg.evaluate("JSON.parse(localStorage.getItem('practice.v1'))")
    days = rec["days"]
    k = list(days.keys())[0]
    assert days[k]["sessions"] == 1, f"session计数不对: {days[k]}"
    assert days[k]["known"] == 3 and days[k]["again"] == 2, f"known/again不对: {days[k]}"
    print(f"统计落盘: {k} -> {days[k]}")

    # 6) 只练「再来」的分支
    pg.locator("#pActsSlot button.yes").click()  # 只练再来的2句
    pg.wait_for_timeout(200)
    assert "1 / 2" in pg.locator("#pProgress").inner_text(), "应只剩2句"
    for i in range(2):
        pg.locator("#pActsSlot button").first.click()
        pg.wait_for_timeout(100)
        pg.locator("#pActsSlot button.yes").click()
        pg.wait_for_timeout(100)
    assert "会了 2 / 2" in pg.locator("#pStage").inner_text(), "重练完成不对"

    # 7) 结束后收起
    pg.locator("#pActsSlot button").first.click()
    pg.wait_for_timeout(200)
    assert pg.locator("#practice").is_hidden(), "结束后应收起"
    assert not errs, f"页面报错: {errs[:3]}"
    print("✓ 练习全流程通过：遮住→揭晓→自评→统计→只练再来→收起，无报错")
    b.close()
