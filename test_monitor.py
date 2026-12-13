import shutil
import unittest
from playwright.async_api import async_playwright
from monitor import Room, choose, parse_feed, visit, followed, FEED


def entry(rid, name, status=0):
    return {"room": {"owner": {"nickname": name}, "status": status}, "web_rid": rid}


class Matching(unittest.TestCase):
    def test_selection(self):
        rooms = parse_feed({"data": {"data": [entry(12, "甲"), entry(13, "乙", "0"),
                                              entry(14, "丙", 4), entry("x", "丙")]}})
        self.assertEqual(choose(rooms, "乙"), Room("13", "乙"))
        self.assertEqual(choose(rooms, "https://live.douyin.com/12?x=1"), rooms[0])
        self.assertIsNone(choose(rooms, "丙"))
        self.assertIsNone(choose(rooms, "甲乙"))
        with self.assertRaises(ValueError):
            choose(rooms + [Room("55", "甲")], "甲")
        with self.assertRaises(ValueError):
            parse_feed({"status_code": 8})


class MonitorTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        p = await async_playwright().start()
        self.addAsyncCleanup(p.stop)
        b = await p.chromium.launch(executable_path=shutil.which("chromium"),
                                    args=["--autoplay-policy=no-user-gesture-required"])
        self.addAsyncCleanup(b.close)
        self.page = await b.new_page()

    async def test_offline_live_end(self):
        from unittest.mock import AsyncMock, Mock
        response = AsyncMock(ok=True)
        response.json.side_effect = [{"data": {"data": [entry(11, "其他人")]}},
                                     {"data": {"data": [entry(12, "主播")]}}]
        proxy = Mock()
        proxy.request.get = AsyncMock(return_value=response)
        self.assertIsNone(choose(await followed(proxy), "主播"))
        room = choose(await followed(proxy), "主播")
        self.assertEqual(proxy.request.get.call_args.args[0], FEED)
        await self.page.route("**/*", lambda r: r.fulfill(content_type="text/html; charset=utf-8",
            body="<p>直播中</p><script>setTimeout(()=>document.querySelector('p').innerText='直播已结束',150)</script>"))
        import asyncio
        await asyncio.wait_for(visit(self.page, room, check_seconds=0.05), timeout=5)
        self.assertEqual(self.page.url, "https://live.douyin.com/12")
        self.assertTrue(await self.page.get_by_text("直播已结束").is_visible())
