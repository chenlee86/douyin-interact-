import os, sys, subprocess, asyncio, re
from pathlib import Path

def check():
    print("Python",sys.version, "虚拟环境",sys.prefix != sys.base_prefix)
    if sys.prefix == sys.base_prefix: raise RuntimeError("请安装虚拟环境")
    print("FFmpeg",subprocess.check_output(["ffmpeg","-version"]).splitlines()[0].decode())
    subprocess.run([sys.executable,"-m","pip","check"],check=True)
    import douyin_chat, douyin_interact, llm_engine, websockets, httpx, local_asr, inspect
    assert "additional_headers" in inspect.signature(websockets.connect).parameters
    print("依赖正常，WebSocket",websockets.__version__)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chromium")
        print("浏览器正常",browser.version)
        browser.close()
    from dotenv import dotenv_values
    if not Path(".env").exists(): raise RuntimeError("缺少 .env")
    cfg = dotenv_values(".env")
    keys = ["LLM_MODEL","LLM_BASE_URL","LLM_API_KEY","LLM_PROVIDER","DRY_RUN","ASR_BACKEND"]
    if douyin_interact.LOCAL:
        print("识别设备",local_asr.gpu().model.device)
    else:
        keys.extend(["VOLC_APP_ID","VOLC_ACCESS_TOKEN","VOLC_RESOURCE_ID"])
    missing = [k for k in keys if not cfg.get(k)]
    if missing: raise RuntimeError("缺少配置 "+", ".join(missing))
    print("配置齐全，直播间可在启动时输入。")

def start():
    os.environ["DRY_RUN"]="true"
    if sys.argv[1] == "quick":
        os.environ["ASR_BACKEND"] = "cuda"
        os.environ.setdefault("ZHIBO_ASR","online")
    import douyin_interact as app
    quick = sys.argv[1]=="quick"
    arg = sys.argv[2].strip() if quick else input("回车轮询两间并自动回复，1 或 2 单选，preview 仅预览：").strip()
    app.AUTO_REPLY_ROOMS = frozenset()
    quick = arg.lower() != "preview"
    if not quick:
        quick = False
        arg = ""
    if not arg:
        if quick:
            app.AUTO_REPLY_ROOMS = frozenset(app.ROOMS)
            os.environ["DRY_RUN"]="false"
        print("单窗口轮询两个房间，识别正在直播的一间。Ctrl+C 停止。")
        sys.argv=[sys.argv[0],"--both"]
        app.main()
        return
    room = {"1":app.ROOMS[0],"2":app.ROOMS[1]}.get(arg,arg)
    match = re.fullmatch(r"(?:https?://live\.douyin\.com/)?([0-9]+)/?(?:[?#].*)?",room)
    if not match: raise RuntimeError("请输入 live.douyin.com 数字直播间链接")
    if quick and match[1] in app.ROOMS:
        app.AUTO_REPLY_ROOMS = frozenset([match[1]])
        os.environ["DRY_RUN"]="false"
        print("公开自动回复已开启，限本房间点名 SPICA，包含固定回复和 LLM 回复。Ctrl+C 停止。")
    else:
        print("仅预览，不发送。按 Ctrl+C 停止。")
    sys.argv=[sys.argv[0],match[1]]
    app.main()

try:
    if sys.argv[1]=="check": check()
    elif sys.argv[1] in ("start","quick"): start()
    else:
        from huggingface_hub import snapshot_download
        from local_asr import MODEL, REPO
        snapshot_download(REPO, local_dir=MODEL, allow_patterns=["*.json","*.jinja","model.safetensors"])
except KeyboardInterrupt:
    print("已停止")
except Exception as e:
    print("执行失败",type(e).__name__,str(e) if isinstance(e,RuntimeError) else "请检查网络、FFmpeg 和依赖安装")
    sys.exit(1)
