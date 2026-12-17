#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从飞书知识库抓取「英语带读&拓展」全部文档，存成本地快照 books_raw.json。

    python3 fetch_books.py

依赖 lark-cli 已登录（--as user）。抓取是只读操作，不改飞书任何内容。
知识库：光酱的英语启蒙宝藏库 -> 四、术 -> 英语带读&拓展
快照存本地是为了：页面构建不联网、改稿后能 diff、换机器不用重新授权。
"""
import json
import pathlib
import subprocess

WORK = pathlib.Path(__file__).resolve().parent
OUT = WORK / "books_raw.json"

SPACE_ID = "7582061527587523537"
PARENT_NODE = "JRBbwhqDmioeTskR4e5cCpNQnFh"  # 英语带读&拓展


def run(*args):
    r = subprocess.run(["lark-cli", *args], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        raise SystemExit(f"lark-cli 返回异常: {r.stdout[:300]} {r.stderr[:300]}")


def main():
    nodes = run("wiki", "+node-list", "--space-id", SPACE_ID,
                "--parent-node-token", PARENT_NODE, "--as", "user", "--format", "json")
    docs = []
    for n in nodes["data"]["nodes"]:
        d = run("docs", "+fetch", "--doc", n["obj_token"], "--doc-format", "markdown",
                "--as", "user", "--format", "json")
        doc = d["data"]["document"]
        docs.append({
            "node_token": n["node_token"],
            "obj_token": n["obj_token"],
            "title": n["title"],
            "revision_id": doc["revision_id"],
            "md": doc["content"],
        })
        print(f"  {n['title']}  rev={doc['revision_id']}  {len(doc['content'])} 字符")
    OUT.write_text(json.dumps({"space_id": SPACE_ID, "parent": PARENT_NODE, "docs": docs},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"共 {len(docs)} 篇 -> {OUT}")


if __name__ == "__main__":
    main()
