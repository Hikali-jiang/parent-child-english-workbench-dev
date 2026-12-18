#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量生成带读生词发音（美式女声、慢速），输出到 audio/words/。

    python3 build_audio.py [--limit N]

用 edge-tts（微软 Edge 在线 TTS，个人使用免费）。一次性构建，页面运行时零请求。
声音与现有 3859 条整句音频不是同一来源，但带读模块此前无音频，内部不冲突。
语速 -20%：家长听完要自己念一遍，常速没用。
音频文件名 = words.json 里的 audio_id，避开撇号和连字符带来的路径问题。
"""
import asyncio
import json
import pathlib
import sys

import edge_tts

WORK = pathlib.Path(__file__).resolve().parent
MANIFEST = WORK / "audio_manifest.json"
OUT = WORK.parent / "audio" / "words"
VOICE = "en-US-JennyNeural"      # 美式女声，温和，适合低幼
RATE = "-20%"
CONCURRENCY = 6
RETRY = 3


async def one(word, fname, sem):
    path = OUT / fname
    if path.exists() and path.stat().st_size > 1000:
        return True
    async with sem:
        for attempt in range(RETRY):
            try:
                comm = edge_tts.Communicate(word, VOICE, rate=RATE)
                await comm.save(str(path))
                if path.exists() and path.stat().st_size > 1000:
                    return True
            except Exception as e:
                if attempt == RETRY - 1:
                    print(f"FAIL {word}: {str(e)[:80]}", flush=True)
                    if path.exists():
                        path.unlink()
                    return False
                await asyncio.sleep(1.5 * (attempt + 1))
    return False


async def main(limit=None):
    OUT.mkdir(parents=True, exist_ok=True)
    items = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if limit:
        items = dict(list(items.items())[:limit])
    sem = asyncio.Semaphore(CONCURRENCY)
    tasks = [asyncio.create_task(one(w, f, sem)) for w, f in items.items()]
    done = 0
    for fut in asyncio.as_completed(tasks):
        if await fut:
            done += 1
    print(f"生成 {done}/{len(items)} 个 -> {OUT}", flush=True)


if __name__ == "__main__":
    lim = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else None
    asyncio.run(main(lim))
