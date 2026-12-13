import asyncio
import base64
import unittest
from unittest.mock import AsyncMock, Mock, patch

import numpy as np
import test_monitor
from monitor import Room, choose, parse_feed
from voice import CAPTURE, Listener, Mention, Phrases, send, answer_text, transcribe


class Detection(unittest.TestCase):
    def test_da(self):
        for words in ("D A，你在吗", "DA你在吗", "Ｄ，Ａ，你在吗", "d.a，你在吗", "喂，D-A，你在吗"):
            self.assertEqual(Mention().feed(words, 0), "DA，你在吗", words)
        for words in ("D", "A", "A你在吗", "D你在吗", "AI 你在吗", "DJ 你好", "A股",
                      "昨天DA也来了", "DA的朋友", "DATA你好", "DA", "选D，A你在吗", "大家好"):
            self.assertIsNone(Mention().feed(words, 0), words)

    def test_parts(self):
        m = Mention()
        self.assertIsNone(m.feed("D", 0))
        self.assertIsNone(m.feed("A", 1))
        self.assertEqual(m.feed("听得见吗", 2), "DA，听得见吗")
        m.feed("D", 5)
        self.assertIsNone(m.feed("A你在吗", 9))
        m.feed("DA", 10)
        self.assertIsNone(m.feed("你在吗", 16))

    def test_handle(self):
        payload = {"data":{"data":[{"web_rid":"123","room":{"owner":{
            "display_id":"987","nickname":"主播"},"status":0}}]}}
        rooms = parse_feed(payload)
        self.assertEqual(choose(rooms, "@987").rid, "123")
        self.assertIsNone(choose(rooms, "987"))

    def test_phrases(self):
        def frame(v):
            return base64.b64encode(np.full(4096, v, dtype="<i2").tobytes())
        p = Phrases()
        self.assertEqual(list(p.feed([frame(0),frame(500),frame(0)])), [])
        self.assertEqual(len(list(p.feed([frame(0)]))[0]), 3 * 4096)

    def test_chinese_retry(self):
        model = Mock()
        model.transcribe.side_effect = [([Mock(text="吉耶你在嗎")], None),
                                        ([Mock(text="D A，你在吗")], None),
                                        ([Mock(text="D，你在吗")], None)]
        pcm = np.zeros(32000)
        self.assertEqual(transcribe(model, pcm), "D A，你在吗")
        self.assertEqual(transcribe(model, pcm), "D，你在吗")
        self.assertEqual(model.transcribe.call_count, 3)

    def test_refusal(self):
        for bad in ("SKIP", "https://example.com", "a\nb", "嗯"*26):
            self.assertFalse(answer_text({"choices":[{"message":{"content":bad}}]}))


class Modes(unittest.IsolatedAsyncioTestCase):
    @patch("voice.send", new_callable=AsyncMock)
    @patch("voice.ask", new_callable=AsyncMock, return_value="在啊")
    async def test_modes(self, ask, submit):
        for mode in ("listen","preview","send"):
            bot = Listener(mode, None, "dummy", "")
            for words in ("D你在吗","A你在吗","DA，你在吗","DA，你在吗"):
                await bot.handle(words, None, None)
        self.assertEqual(ask.await_count, 2)
        submit.assert_awaited_once_with(None, None, "在啊")


class Browser(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = test_monitor.MonitorTest.asyncSetUp

    async def test_capture_and_post(self):
        room = Room("123", "主播")
        await self.page.route("**/*",lambda r:r.fulfill(content_type="text/html; charset=utf-8",body="""
        <video autoplay width="400"></video><textarea placeholder="说点什么"></textarea>
        <script>
        let ctx=new AudioContext(), o=ctx.createOscillator(), dest=ctx.createMediaStreamDestination();
        o.connect(dest);o.start();
        let c=document.createElement('canvas'), d=c.getContext('2d');
        setInterval(()=>d.fillRect(0,0,2,2),50);
        let stream=c.captureStream(20);stream.addTrack(dest.stream.getAudioTracks()[0]);
        document.querySelector('video').srcObject=stream;
        window.sent=0;document.onkeydown=e=>{if(e.key==='Enter')sent++}
        </script>"""))
        await self.page.goto(room.url)
        await self.page.wait_for_function("document.querySelector('video').videoWidth>0", timeout=5000)
        await self.page.evaluate(CAPTURE)
        await asyncio.sleep(1)
        self.assertTrue(await self.page.evaluate(CAPTURE))
        self.assertFalse(await send(self.page, Room("99","其他人"), "你好"))
        self.assertTrue(await send(self.page,room,"在啊"))
        self.assertFalse(await send(self.page,room,"不要覆盖草稿"))
        self.assertEqual(await self.page.evaluate("sent"), 1)
