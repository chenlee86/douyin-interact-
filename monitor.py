"""Watch one followed Douyin streamer. The default mode never types or sends."""
import argparse
import asyncio
import logging
import json
from pathlib import Path
import re
from dataclasses import dataclass

from playwright.async_api import Error as BrowserError

from douyin_chat import DouyinChat

FEED = "https://www.douyin.com/webcast/web/feed/follow/?aid=6383&scene=aweme_pc_follow_top"
FOLLOW = "https://www.douyin.com/follow"
LINK = re.compile(r"https://live\.douyin\.com/([0-9]+)/?(?:[?#].*)?")
ENDED = re.compile(r"^(?:本场)?直播已结束|^主播(?:暂未开播|已下播)|^直播结束了")
log = logging.getLogger("monitor")


@dataclass(frozen=True)
class Room:
    rid: str
    name: str
    handle: str = ""

    @property
    def url(self):
        return "https://live.douyin.com/" + self.rid


def parse_feed(payload):
    """This follow feed uses status 0 for live rooms. Never scan recommendations."""
    if not isinstance(payload, dict) or payload.get("status_code", 0) != 0:
        raise ValueError("关注页请求未成功")
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise ValueError("关注页返回格式有变化")
    result = {}
    for item in data["data"]:
        if not isinstance(item, dict):
            continue
        detail = item.get("room") or {}
        rid = str(item.get("web_rid", ""))
        name = (detail.get("owner") or {}).get("nickname")
        if str(detail.get("status")) == "0" and re.fullmatch("[0-9]+", rid) and name:
            result[rid] = Room(rid, name, str(detail["owner"].get("display_id") or detail["owner"].get("unique_id") or ""))
    return list(result.values())


def choose(rooms, target):
    link = LINK.fullmatch(target)
    if link:
        target = link[1]
    if target.startswith("https://") or target.startswith("http://"):
        raise ValueError("请用 https://live.douyin.com/数字 或完整昵称")
    if target.startswith("@"):
        matches = [r for r in rooms if r.handle and r.handle == target[1:]]
    else:
        matches = [r for r in rooms if (r.rid if target.isdigit() else r.name) == target]
    if len(matches) > 1:
        raise ValueError("发现重名，请改用房间号")
    return matches[0] if matches else None


async def followed(page):
    response = await page.request.get(FEED, headers={"Referer": FOLLOW}, timeout=12000,
                                      max_redirects=0)
    try:
        if not response.ok:
            raise ValueError(f"关注列表请求失败 HTTP {response.status}")
        return parse_feed(await response.json())
    finally:
        await response.dispose()


def same_room(page, room):
    link = LINK.fullmatch(page.url)
    return bool(link and link[1] == room.rid)


async def finished(page, room):
    return not same_room(page, room) or await page.get_by_text(ENDED).first.is_visible()


async def visit(page, room, on_live=None, check_seconds=3):
    await page.goto(room.url, wait_until="domcontentloaded", timeout=30000)
    if not same_room(page, room):
        log.warning("直播间跳转到其他地址，跳过")
        return
    await page.bring_to_front()
    log.info("已打开 %s %s", room.name, room.url)
    while not await finished(page, room):
        if on_live is not None:
            await on_live(page, room)
        else:
            await asyncio.sleep(check_seconds)
    log.info("下播或已离开指定房间")


async def watch(chat, target, interval, make_listener=None):
    page = chat.page
    while not page.is_closed():
        try:
            cookies = await page.context.cookies("https://www.douyin.com/")
            if not any(c["name"] == "sessionid" for c in cookies):
                if not await chat.ensure_login(force=True):
                    raise ValueError("需要重新扫码登录")
            rooms = await followed(page)
            if rooms and target.startswith("@") and not any(r.handle for r in rooms):
                raise ValueError("关注列表未提供抖音号，请改用数字直播间号")
            room = choose(rooms, target)
            if room:
                await visit(page, room, make_listener() if make_listener else None)
                if not page.is_closed() and same_room(page, room):
                    await page.goto(FOLLOW, wait_until="domcontentloaded")
            else:
                log.info("关注列表中有 %d 位在播，未匹配 %s，%d 秒后再查",
                         len(rooms), target, interval)
        except (BrowserError, ValueError, TypeError, AttributeError) as exc:
            if page.is_closed():
                return
            log.warning("本轮检测失败，稍后重试：%s", str(exc).splitlines()[0][:120])
        await asyncio.sleep(interval)


async def run(args):
    make_listener = None
    if args.mode != "monitor":
        from voice import prepare
        make_listener = prepare(args.mode, args.model, args.device)
    chat = DouyinChat()
    try:
        await chat.start()
        if not await chat.ensure_login():
            return
        config = Path(__file__).with_name("monitor.local.json")
        target = args.target
        if not target and config.exists():
            handle = json.loads(config.read_text(encoding="utf-8-sig")).get("douyin_id", "").strip()
            if handle:
                target = "@" + handle.lstrip("@")
        if not target:
            try:
                rooms = await followed(chat.page)
            except (ValueError, BrowserError):
                log.warning("暂时无法读取关注列表，可输入目标后等待重试")
                rooms = []
            print("关注列表里正在直播的主播：")
            for room in rooms:
                print(room.rid, room.name)
            target = (await asyncio.to_thread(input, "请输入 @抖音号、主播完整昵称或数字房间号：")).strip()
        if not target:
            raise SystemExit("未指定主播，已退出")
        choose([], target)
        if args.mode == "send" and not (target.isdigit() or LINK.fullmatch(target) or target.startswith("@")):
            raise SystemExit("自动发送请指定 @抖音号、数字房间号或直播链接，避免重名误发")
        await watch(chat, target, max(30, args.interval), make_listener)
    finally:
        await chat.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", help="已关注主播的完整昵称、数字房间号或直播间链接")
    parser.add_argument("--interval", type=int, default=60, help="开播检查间隔，至少 30 秒")
    parser.add_argument("--mode", choices=("monitor", "listen", "preview", "send"), default="monitor")
    parser.add_argument("--model", default="small", help="faster-whisper 本地目录或模型名")
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    try:
        asyncio.run(run(parser.parse_args()))
    except KeyboardInterrupt:
        pass
