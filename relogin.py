import asyncio
from douyin_chat import DouyinChat

async def main():
    for verify in (False, True):
        chat = DouyinChat()
        try:
            await chat.start()
            if verify:
                await chat.page.goto("https://www.douyin.com/",wait_until="domcontentloaded")
                await asyncio.sleep(5)
                ok = any(c["name"]=="sessionid" for c in await chat._context.cookies())
                print("重启后检测到会话，请核对头像" if ok else "重启未恢复会话")
                return ok
            if not await chat.ensure_login(force=True):
                return False
        finally:
            await chat.close()

if __name__ == "__main__":
    raise SystemExit(0 if asyncio.run(main()) else 1)
