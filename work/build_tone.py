#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 tone_config.json：云服务 publicConfig + 光酱语气指引，注入页面。

    python3 build_tone.py

publicConfig 来自 workbuddy_cloud_service 激活「练习版」应用后的返回值。
endpoint / publishableKey 是前端可持有的公开值（publishableKey 本身无权限，
服务端按 Origin 校验）；不要在此放任何密钥。换应用/重新激活后要更新这里。
"""
import json
import pathlib

from tone_guide import TONE_PROMPT, GUARD_PROMPT

WORK = pathlib.Path(__file__).resolve().parent
OUT = WORK / "tone_config.json"

# 来自 activate 结果（applicationId wbapp_roCmyAz7jQLLJk0pP0kZxZ / 练习版）
PUBLIC_CONFIG = {
    "resourceId": "wbcs_GWM6j2lmxh8s5bCtqKl9KR",
    "endpoint": "https://parent-english-practice-71144.app.workbuddy.host",
    "oauthRelayBaseUrl": "https://www.workbuddy.cn/v2/as/genie-baas/oauth",
    "publishableKey": "wbpk_roCmyAz7jQLLJk0pP0kZxZ_UcTz7ztskwSYGKAUVMzohHhhN0wPhrvW",
}


def main():
    data = {
        "publicConfig": PUBLIC_CONFIG,
        "tone": TONE_PROMPT,
        "guard": GUARD_PROMPT,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                   encoding="utf-8")
    print(f"-> {OUT}  {OUT.stat().st_size/1024:.1f}KB")
    print("endpoint:", PUBLIC_CONFIG["endpoint"])
    print("语气指引:", len(TONE_PROMPT), "字  硬边界:", len(GUARD_PROMPT), "字")


if __name__ == "__main__":
    main()
