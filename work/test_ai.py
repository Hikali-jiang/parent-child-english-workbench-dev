#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 问一问（阶段 0）专项回归。

用法: python3 test_ai.py [页面路径或URL]
覆盖：进入视图 -> 推荐问题 -> 每日3次限额 -> 卡片命中带出处 -> 句子类回工作台
      -> 诊断类引导付费咨询 -> 未命中兜底 -> 限额用完引导知识库 -> 切天恢复
      -> 320px 不溢出 -> 无报错。不依赖云端，本地底稿模式。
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

    def goto_ai():
        if pg.locator("#navOpenBtn").is_visible():
            pg.locator("#navOpenBtn").click(); pg.wait_for_timeout(120)
        pg.locator("#navRail [data-view='ai']").click(); pg.wait_for_timeout(200)

    # 1. 进入 AI 视图
    goto_ai()
    assert pg.locator("#viewAI").is_visible(), "AI 视图没显示"
    assert pg.locator("#aiChat").count() == 1, "缺对话区"
    assert pg.locator("#aiForm").count() == 1, "缺输入框"
    assert "今日还可免费问 3 次" in pg.locator("#aiQuota").inner_text(), "初始次数不对"
    assert pg.locator("#aiSuggested button").count() >= 3, "推荐问题没渲染"
    print("进入视图：对话区/输入/推荐问题/次数都在 ✓")

    # 2. 卡片命中：敏感期问题 -> 出处
    pg.locator("#aiInput").fill("孩子四五岁了才开始，是不是太晚了？")
    pg.locator("#aiSend").click(); pg.wait_for_timeout(250)
    assert pg.locator(".aiMsg.me").count() == 1, "我的问题没显示"
    ans = pg.locator(".aiMsg.ai").last.inner_text()
    assert "敏感期" in ans and "出处" in ans, f"卡片命中/出处不对: {ans}"
    assert "今日还可免费问 2 次" in pg.locator("#aiQuota").inner_text(), "扣次不对"
    print("卡片命中：回答+出处、扣1次 ✓")

    # 3. 句子类 -> 引导工作台
    pg.locator("#aiInput").fill("给我几句吃饭时的英语怎么说")
    pg.locator("#aiSend").click(); pg.wait_for_timeout(250)
    ans = pg.locator(".aiMsg.ai").last.inner_text()
    assert "亲子口语" in ans and "取句" in ans, f"句子类没引导: {ans}"
    print("句子类：引导回亲子口语取句 ✓")

    # 4. 诊断类 -> 付费咨询
    pg.locator("#aiInput").fill("帮我规划一下我家孩子的启蒙方案")
    pg.locator("#aiSend").click(); pg.wait_for_timeout(250)
    ans = pg.locator(".aiMsg.ai").last.inner_text()
    assert "付费咨询" in ans and "光酱本人" in ans, f"诊断类没引导付费: {ans}"
    print("诊断类：引导付费咨询+光酱本人 ✓")

    # 5. 已用满3次 -> 限额话术（引导知识库），不再扣次
    assert "今日 3 次已用完" in pg.locator("#aiQuota").inner_text(), "次数应已用完"
    assert pg.locator("#aiInput").is_disabled(), "用完后输入框应禁用"
    before = pg.locator(".aiMsg.ai").count()
    # 直接调函数验证兜底话术内容
    quota = pg.evaluate("()=>QA.quota.replace('{wiki}', QA.wiki)")
    assert "3 次" in quota and "知识库" in quota and "feishu" in quota, f"限额话术不对: {quota}"
    print("限额用完：输入框禁用、话术引导知识库 ✓")

    # 6. 切天恢复：把存储日期改成昨天，次数应回满
    pg.evaluate("()=>{ localStorage.setItem('aiq.v1', JSON.stringify({d:'2000-01-01', n:99})); }")
    pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(500)
    goto_ai()
    assert "今日还可免费问 3 次" in pg.locator("#aiQuota").inner_text(), "切天没恢复"
    print("切天恢复：次数回满 3 ✓")

    # 7. 未命中兜底
    pg.locator("#aiInput").fill("今天天气怎么样呀")
    pg.locator("#aiSend").click(); pg.wait_for_timeout(250)
    ans = pg.locator(".aiMsg.ai").last.inner_text()
    assert "联系光酱" in ans, f"兜底话术不对: {ans}"
    print("未命中：兜底引导联系光酱 ✓")

    # 8. 320px 不溢出
    pg.set_viewport_size({"width": 320, "height": 700})
    pg.wait_for_timeout(200)
    overflow = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert overflow <= 1, f"320px 横向溢出 {overflow}px"
    print("320px：不横向溢出 ✓")

    assert not errs, f"页面报错: {errs[:3]}"
    b.close()
    print("✓ AI 阶段0 全部通过：限额/命中/路由/兜底/切天/窄屏，无报错、不依赖云端")
