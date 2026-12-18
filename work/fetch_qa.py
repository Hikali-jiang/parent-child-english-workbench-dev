#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从飞书知识库抓取「道」「法」两个模块全部文档，存本地快照 qa_raw.json。

    python3 fetch_qa.py

只读操作，不改飞书任何内容。
知识库：光酱的英语启蒙宝藏库 -> 一、道 / 二、法
快照存本地：页面构建不联网、改稿后能 diff、提炼底稿可离线重跑。
"""
import json
import pathlib
import subprocess

WORK = pathlib.Path(__file__).resolve().parent
OUT = WORK / "qa_raw.json"

SPACE_ID = "7582061527587523537"
SECTIONS = [
    ("dao", "道 · 认知与理念", "X2MgwPBQUiy6HbkZFYpcgByKn7c"),
    ("fa", "法 · 路径与方法", "TXUjw5iiQiAzNGkDr8gcSTFfnwc"),
]


def run(*args):
    r = subprocess.run(["lark-cli", *args], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        raise SystemExit(f"lark-cli 返回异常: {r.stdout[:300]} {r.stderr[:300]}")


def main():
    out = []
    for key, label, parent in SECTIONS:
        nodes = run("wiki", "+node-list", "--space-id", SPACE_ID,
                    "--parent-node-token", parent, "--as", "user",
                    "--page-all", "--page-limit", "5", "--format", "json")
        for n in nodes["data"]["nodes"]:
            d = run("docs", "+fetch", "--doc", n["obj_token"], "--doc-format", "markdown",
                    "--as", "user", "--format", "json")
            doc = d["data"]["document"]
            out.append({
                "sec": key,
                "sec_label": label,
                "node_token": n["node_token"],
                "obj_token": n["obj_token"],
                "title": n["title"],
                "revision_id": doc["revision_id"],
                "md": doc["content"],
            })
            print(f"  [{label}] {n['title']}  rev={doc['revision_id']}  {len(doc['content'])} 字符")
    OUT.write_text(json.dumps({"space_id": SPACE_ID, "docs": out},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"共 {len(out)} 篇 -> {OUT}")


if __name__ == "__main__":
    main()
