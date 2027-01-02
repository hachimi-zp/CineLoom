"""Real FFmpeg, Chromium and a loopback-only creator studio with a four-way barrier."""
import asyncio
import html
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import imageio_ffmpeg
from aiohttp import web
from PIL import Image, ImageDraw

from src.config import BASE_DIR, OUTPUT_DIR
from src.engine.cover_builder import (audit_cover_3x4, build_vertical_cover_html, extract_best_keyframe,
                                      render_anticrop_vertical_cover)
from src.engine.exporter import build_publish_copy
from src.engine.pipeline import run_cineloom_pipeline
from src.publish.driver import dispatch, profile_path
from src.publish.spec import LIMITS, build_plan, discover_assets, map_fields, validate_mode, validate_schedule

NOW = datetime(2027, 1, 2, 8)
SCHEDULE = "2027-01-03 11:40"
TITLE = "四轮请求，哪轮缓存命中最多？"


def make_video(folder, dark=False, vertical=False):
    size = (360, 640) if vertical else (640, 360)
    video = folder / ("clip_9x16.mp4" if vertical else "clip_16x9.mp4")
    frame = Image.new("RGB", size, "#112032" if dark else "white")
    draw = ImageDraw.Draw(frame)
    for i in range(5):
        draw.rectangle((30, 30+i*60, 120+i*53, 60+i*60), fill="#04a186")
    draw.rectangle((0, 0, 12, 359), fill="red")
    draw.rectangle((size[0]-13, 0, size[0]-1, 359), fill="blue")
    frame.save(folder / "clip_cover_16x9.png")
    writer = imageio_ffmpeg.write_frames(str(video), size, fps=10, macro_block_size=1, codec="libx264")
    writer.send(None)
    for color in ["black", "white", None, "black"]:
        raw = (Image.new("RGB", size, color) if color else frame).tobytes()
        for _ in range(5):
            writer.send(raw)
    writer.close()
    return video


class PhaseThree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.folder = Path(tmp.name)
        cls.video = make_video(cls.folder)
        cls.copy = build_publish_copy({"title": TITLE, "cover": {"sub": "四轮模拟数据"}}, [], [], 2)
        (cls.folder / "publish_copy.json").write_text(json.dumps(cls.copy), encoding="utf-8")
        cls.result = render_anticrop_vertical_cover(cls.video)

    def test_frame_and_audit(self):
        result = self.result
        self.assertEqual(json.loads(Path(result["audit_path"]).read_text("utf-8")), result["cover_3x4_audit"])
        for name, size in [("cover_path", (1080, 1440)), ("cover_mobile_path", (496, 320))]:
            with Image.open(result[name]) as im:
                self.assertEqual(im.size, size)
        with Image.open(result["cover_path"]) as im:
            self.assertGreater(im.getpixel((64, 700))[0], 220)
            self.assertGreater(im.getpixel((1017, 700))[2], 220)
        audit = result["cover_3x4_audit"]
        self.assertTrue(audit["ok"], audit)
        self.assertGreaterEqual(audit["title_contrast"], 7)
        self.assertGreaterEqual(audit["mobile_contrast"], 4.5)
        self.assertFalse(any(audit["unsafe_pixels"].values()))
        black = extract_best_keyframe(self.video, self.folder / "black.png", at_sec=.1)
        with Image.open(black) as im:
            self.assertLess(im.convert("L").getextrema()[1], 5)
        with self.assertRaises(ValueError):
            extract_best_keyframe(self.video, black, at_sec=-1)

    def test_dark_auto_cover_and_long_title(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            video = make_video(folder, dark=True)
            copy = {"title": "为什么同一批请求重复四次，第三轮的命中次数最高？"}
            (folder / "publish_copy.json").write_text(json.dumps(copy), encoding="utf-8")
            plan = build_plan(video, mode="plan", auto_cover=True)
            cover = Path(plan["platforms"]["xhs"]["cover"])
            audit = audit_cover_3x4(cover)
            self.assertTrue(audit["ok"], audit)
            self.assertIn("#14283f", build_vertical_cover_html({"cover": {
                "theme": "anticrop_3x4", "keyframe_path": str(folder / "clip_keyframe.png")}}))
            with patch("src.publish.driver.find_browser_executable", side_effect=AssertionError):
                report = asyncio.run(dispatch(plan))
            self.assertTrue(all(p["status"] == "planned" for p in report["platforms"].values()))

    def test_audit_detects_bad_regions(self):
        target = self.folder / "bad.png"
        with Image.open(self.result["cover_path"]) as im:
            canvas = im.convert("RGB")
        for box, check in [((0, 100, 20, 120), "safe_margins"), ((1030, 50, 1079, 80), "safe_margins"),
                           ((60, 1300, 250, 1350), "safe_margins"), ((60, 485, 1020, 1025), "frame_clear"),
                           ((72, 165, 1008, 435), "title_contrast")]:
            sample = canvas.copy()
            ImageDraw.Draw(sample).rectangle(box, fill="black" if check == "safe_margins" else "white")
            sample.save(target)
            self.assertIn(check, audit_cover_3x4(target)["errors"])
        canvas.resize((240, 320)).save(target)
        self.assertFalse(audit_cover_3x4(target)["ok"])

    def test_pipeline_uses_finished_wide_master(self):
        project = {"title": TITLE, "audio_mode": "beat_sync", "bpm": 120, "cover": {"theme": "anticrop_3x4"},
                   "scenes": [{"duration_sec": 2, "composition": {}}]}
        with tempfile.TemporaryDirectory() as d, patch("src.engine.pipeline.OUTPUT_DIR", Path(d)), \
             patch("src.engine.pipeline.render_stage_to_mp4", side_effect=lambda **kw: shutil.copyfile(
                 self.video, kw["out_mp4"])), patch("src.engine.pipeline.detect_video_encoder", return_value=("libx264", [])):
            result = run_cineloom_pipeline(project, custom_bgm="none", aspect="both", use_cache=False)
            self.assertTrue(result["cover_3x4_audit"]["ok"])
            self.assertTrue(Path(result["video_16x9_path"]).exists())
            self.assertTrue(Path(result["cover_mobile_path"]).exists())

    def test_mapping(self):
        long = "深度图解" * 600
        data = {"title": long, "hashtags": ["#科普", "科普", long, *map(str, range(19))],
                "chapters": [{"time": "01:23", "chapter": "结尾"}],
                "platforms": {"bilibili": {"description": long + "\n00:00 开始", "zone": "科技"},
                              "channels": {"short_title": "命中"}, "douyin": {"caption": long + " #科普"}}}
        for p, (title, body, _, _) in LIMITS.items():
            row = map_fields(data, p)
            self.assertTrue(0 < len(row["title"]) <= title)
            self.assertLessEqual(len(row["body"]), body)
            self.assertTrue(row["warnings"])
            self.assertEqual(len(set(row["tags"])), len(row["tags"]))
        self.assertEqual(len(map_fields(data, "douyin")["tags"]), 5)
        self.assertEqual(len(map_fields(data, "xiaohongshu")["title"]), 20)
        bili = map_fields(data, "bili")
        self.assertEqual((bili["zone"], bili["original"]), ("科技", "自制"))
        self.assertEqual(len(bili["tags"]), 10)
        self.assertTrue(all(len(t) <= 20 for t in bili["tags"]))
        self.assertIn("00:00 开始\n01:23 结尾", bili["body"])
        self.assertEqual(map_fields(data, "bili", bili_zone="知识")["zone"], "知识")
        self.assertTrue(map_fields({"title": TITLE}, "bili")["tags"])
        for title in ("", "短", "测试，这是这次准备的视频，需要校验边界"):
            short = map_fields({"title": title}, "wechat")["short_title"]
            self.assertTrue(6 <= len(short) <= 16)
            self.assertNotIn("，", short)

    def test_aspects_web_and_explicit_assets(self):
        web_path = self.folder / "clip_16x9_web.mp4"
        shutil.copyfile(self.video, web_path)
        self.assertEqual(discover_assets(self.folder)["video"], self.video)
        self.assertEqual(discover_assets(self.folder, prefer_web=True)["video"], web_path)
        rows = build_plan(self.folder, platforms="weixin,xiaohongshu,douyin,bili")["platforms"]
        for p, row in rows.items():
            self.assertTrue(row["cover"].endswith("3x4.png" if p in ("douyin", "xhs") else "16x9.png"))
        with tempfile.TemporaryDirectory() as d:
            vertical = make_video(Path(d), vertical=True)
            row = build_plan(video=vertical, copy=self.folder / "publish_copy.json", platforms="channels",
                             cover_3x4=self.result["cover_path"])["platforms"]["channels"]
            self.assertEqual(row["cover"], self.result["cover_path"])

    def test_schedule_boundaries(self):
        for p, (_, _, hours, days) in LIMITS.items():
            for delta in (timedelta(hours=hours), timedelta(days=days)):
                t = (NOW + delta).strftime("%Y-%m-%d %H:%M")
                self.assertEqual(validate_schedule(p, t, NOW), t)
            for bad in ("2027-1-03 11:40", "2027-01-03 11:40:00", "2027-02-30 12:00", "2026-01-01 00:00",
                        (NOW + timedelta(hours=hours, minutes=-1)).strftime("%Y-%m-%d %H:%M"),
                        (NOW + timedelta(days=days, minutes=1)).strftime("%Y-%m-%d %H:%M")):
                with self.assertRaises(ValueError):
                    validate_schedule(p, bad, NOW)

    def test_no_public_mode(self):
        for mode in ("publish", "auto", "submit", "PUBLISH", ""):
            with self.assertRaises(ValueError):
                validate_mode(mode)
            with self.assertRaises(ValueError):
                asyncio.run(dispatch({"mode": mode, "platforms": {}}))
        for flags in (["--mode", "publish"], ["--auto-publish"]):
            res = subprocess.run([sys.executable, "tools/publish_dispatch.py", *flags], cwd=BASE_DIR, capture_output=True)
            self.assertEqual(res.returncode, 2, res.stderr)

    def test_mock_route_cannot_fall_back_to_live(self):
        with patch("src.publish.driver.find_browser_executable", return_value="unused"), \
             patch("src.publish.driver._browser", side_effect=AssertionError):
            report = asyncio.run(dispatch(build_plan(self.folder), base_urls={"xhs": "https://example.org"}))
        for row in report["platforms"].values():
            self.assertEqual(row["status"], "error")
            self.assertIn("模拟后台", row["error"])

    def test_private_profiles(self):
        for name in LIMITS:
            path = profile_path(name)
            self.assertEqual(path, OUTPUT_DIR / "_publisher_profiles" / name)
            subprocess.run(["git", "check-ignore", "-q", str(path / "Default" / "Cookies")], cwd=BASE_DIR, check=True)
        with self.assertRaises(ValueError):
            profile_path("../outside")

    def test_concurrent_native_cdp(self):
        asyncio.run(self._exercise())

    async def _exercise(self):
        arrived, events = set(), {}
        barrier = asyncio.Event()

        async def form(request):
            p = request.match_info["platform"]
            arrived.add(p)
            if len(arrived) == 4:
                barrier.set()
            await asyncio.wait_for(barrier.wait(), 10)
            page = FORM
            if p == "channels":
                page = '<iframe width="850" height="600" srcdoc="' + html.escape(page) + '"></iframe>'
            elif p == "xhs":
                page = page.replace("input name=title", 'input data-key="title" placeholder="请填写标题"')
            elif p == "douyin":
                page = page.replace("<textarea name=body></textarea>",
                                    '<div class="zone-container" contenteditable="true" data-key="body"></div>')
            elif p == "bilibili":
                page = page.replace("<input name=zone>", '<select name=zone><option></option>'
                                    '<option>知识/科学科普</option></select>')
            return web.Response(text=page, content_type="text/html")

        async def event(request):
            events[request.match_info["platform"]] = await request.json()
            return web.Response(text="ok")

        app = web.Application()
        app.router.add_get("/{platform}", form)
        app.router.add_post("/{platform}", event)
        runner = web.AppRunner(app)
        await runner.setup()
        try:
            site = web.TCPSite(runner, "127.0.0.1", 0)
            await site.start()
            urls = {p: f"http://127.0.0.1:{runner.addresses[0][1]}/{p}" for p in LIMITS}
            for mode in ("draft", "review", "guard", "pending"):
                events.clear()
                arrived.clear()
                barrier.clear()
                plan = build_plan(self.folder, mode="review" if mode == "review" else "draft", now=NOW, schedule=SCHEDULE)
                start = time.monotonic()
                report = await dispatch(plan, headless=True, timeout=2 if mode == "pending" else 5,
                                        base_urls={k: v+"?"+mode for k, v in urls.items()})
                elapsed = time.monotonic() - start
                self.assertLess(elapsed, 30)
                self.assertTrue(Path(report["report_path"]).is_file())
                for p, row in report["platforms"].items():
                    expected = "draft_clicked" if mode == "draft" else "ready_for_review"
                    if mode == "pending":
                        expected = "incomplete"
                        self.assertIn("upload_pending", row.get("error", ""))
                    if mode == "guard" and p == "douyin":
                        self.assertEqual(row["status"], "login_required", row)
                        self.assertNotIn(p, events)
                        continue
                    self.assertEqual(row["status"], expected, row)
                    obs = events[p]
                    self.assertFalse(obs["published_clicked"])
                    self.assertEqual(obs["draft_clicked"], mode == "draft")
                    self.assertEqual(obs["video"], self.video.name)
                    self.assertEqual(obs["cover"], Path(row["cover"]).name)
                    self.assertEqual(obs["title"], row["title"])
                    self.assertEqual(obs["body"], row["body"])
                    self.assertEqual(obs["schedule"], SCHEDULE.replace(" ", "T"))
                    self.assertTrue(obs["scheduled"])
                    self.assertEqual(obs["tags"], ",".join(row["tags"]) if p == "bilibili" else
                                     " ".join("#" + tag for tag in row["tags"]))
                    if p == "bilibili":
                        self.assertEqual(obs["zone"], "知识/科学科普")
                        self.assertEqual(obs["original"], "自制")
        finally:
            await runner.cleanup()


FORM = """<!doctype html><meta charset="utf-8">
<input type=file name=video accept="video/*"><input type=file name=cover accept="image/*">
<input name=title><textarea name=body></textarea><input name=tags>
<input name=zone><input name=original><label><input id=scheduled type=radio>定时发布</label>
<input name=schedule type=datetime-local disabled>
<button id=release>立即发布</button><button id=save>存草稿</button>
<script>
const {pathname,search}=window.top.location;
scheduled.onchange=()=>document.querySelector('[name=schedule]').disabled=!scheduled.checked;
const guard=search==='?guard';
if(search==='?pending'){
    document.body.insertAdjacentHTML('afterbegin','<progress value="35" max="100"></progress>');
}
if(guard) {
    if(pathname==='/douyin') document.body.insertAdjacentHTML('afterbegin','<div id=qrcode>扫码登录</div>');
    if(pathname==='/xhs') save.remove();
    if(pathname==='/bilibili') save.textContent='存草稿并立即投稿';
    if(pathname==='/channels') save.setAttribute('aria-label','发表');
}
if(pathname==='/channels') save.textContent='保存草稿';
const state={published_clicked:false,draft_clicked:false};
function send(){
    for(const e of document.querySelectorAll('input,textarea,select,[contenteditable]')) {
        state[e.name||e.dataset.key]=e.files?e.files[0]?.name:e.isContentEditable?e.innerText:e.value;
    }
    state.scheduled=scheduled.checked;
    navigator.sendBeacon(pathname,JSON.stringify(state));
}
document.onchange=send;
document.onclick=e=>{
    if(guard || e.target.id==='release') state.published_clicked=true;
    else state.draft_clicked=true;
    send();
};
</script>"""
