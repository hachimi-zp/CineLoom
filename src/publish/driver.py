"""Private per-platform Chromium sessions. Only an exact draft button may be clicked."""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp

from ..config import OUTPUT_DIR
from ..renderer.browser import find_browser_executable
from .spec import normalize_platform, validate_mode

PROFILE_ROOT = OUTPUT_DIR / "_publisher_profiles"
REPORT_ROOT = OUTPUT_DIR / "_publisher_reports"
DRAFT_LABELS = ("存草稿", "保存草稿")
FORBIDDEN = ("发布", "立即发布", "定时发布", "立即投稿", "发表", "确认发布", "投稿", "提交",
             "publish", "submit", "post now")


def profile_path(platform):
    path = PROFILE_ROOT / normalize_platform(platform)
    if path.resolve() != path:
        raise ValueError("拒绝重定向浏览器 Profile 目录")
    return path


class DouyinAdapter:
    url = "https://creator.douyin.com/creator-micro/content/upload"
    selectors = {"title": 'input[placeholder*="作品标题"],input[placeholder*="填写标题"]',
                 "body": '[class*="zone-container"] [contenteditable=true],.zone-container[contenteditable=true]',
                 "schedule": '.semi-input-wrapper input[placeholder*="日期"]'}


class XhsAdapter:
    url = "https://creator.xiaohongshu.com/publish/publish?target=video"
    selectors = {"title": 'input[placeholder*="填写标题"],.d-text input',
                 "body": '.tiptap[contenteditable=true],#post-textarea[contenteditable=true]',
                 "schedule": '.el-date-editor input'}


class BilibiliAdapter:
    url = "https://member.bilibili.com/platform/upload/video/frame"
    selectors = {"title": '.video-title input,.title-row input,input[placeholder*="稿件标题"]',
                 "body": '.desc-v2-container .ql-editor,.desc-text textarea',
                 "tags": '.tag-input-wrp input,input[placeholder*="添加标签"]',
                 "zone": '.type-container select,input[placeholder*="分区"]'}


class ChannelsAdapter:
    url = "https://channels.weixin.qq.com/platform/post/create"
    selectors = {"title": 'input[placeholder*="短标题"],input[placeholder*="概括视频"],#short_title,[name=short_title]',
                 "body": '.input-editor[contenteditable=true],.finder-post-content [contenteditable=true]',
                 "schedule": '.weui-desktop-picker__input'}


ADAPTERS = {"douyin": DouyinAdapter, "xhs": XhsAdapter, "bilibili": BilibiliAdapter, "channels": ChannelsAdapter}
COMMON = {
    "video": 'input[type=file][name=video],input[type=file]#video,input[type=file][accept*="video"],'
             'input[type=file][accept*="mp4"],input[type=file]:not([accept]):not([name*=cover i]):not([id*=cover i])',
    "cover": 'input[type=file][name=cover],input[type=file]#cover,input[type=file][accept*="image"],'
             'input[type=file][accept*="png"],input[type=file][accept*="jpg"]',
    "title": '#title,[name=title],input[placeholder*="标题"]',
    "body": '#body,[name=body],#description,[name=description],[name=caption],#caption,'
            'textarea[placeholder*="描述"],.ql-editor[contenteditable=true],div[contenteditable=true],textarea',
    "tags": '#tags,[name=tags],#topics,[name=topics],#hashtags,[name=hashtags],input[placeholder*="话题"]',
    "schedule": '#schedule,[name=schedule],input[type=datetime-local],input[placeholder*="定时"]',
    "zone": '#zone,[name=zone],select[name=category]',
    "original": 'input[name=copyright][value="1"],input[name=original][value="1"],#original,[name=original]',
}


class _Page:
    def __init__(self, ws):
        self.ws = ws
        self.serial = 0

    async def call(self, method, **params):
        self.serial += 1
        await self.ws.send_json({"id": self.serial, "method": method, "params": params})
        while True:
            msg = await self.ws.receive_json(timeout=12)
            if msg.get("id") == self.serial:
                if "error" in msg:
                    raise RuntimeError(f"{method} {msg['error']['message']}")
                result = msg["result"]
                if "exceptionDetails" in result:
                    raise RuntimeError(f"{method} 页面已变化，请人工检查")
                return result

    async def evaluate(self, script, **args):
        expression = "(args => {" + script + "})(" + json.dumps(args) + ")"
        result = await self.call("Runtime.evaluate", expression=expression, returnByValue=True)
        return result["result"].get("value")

    async def upload(self, selector, path, origin):
        # Only use a file input in the creator origin, including same-origin creator frames.
        root = (await self.call("DOM.getDocument"))["root"]["nodeId"]
        node = await self.call("DOM.querySelector", nodeId=root, selector=selector)
        if node["nodeId"]:
            target = {"nodeId": node["nodeId"]}
        else:
            expr = """s => Array.from(document.querySelectorAll('iframe'))
                .map(f=>f.contentDocument?.querySelector(s)).find(Boolean)"""
            result = await self.call("Runtime.evaluate", expression=f"({expr})({json.dumps(selector)})")
            obj = result["result"].get("objectId")
            if not obj:
                return False
            target = {"objectId": obj}
        if await self.evaluate("return location.origin") != origin:
            raise ValueError("已离开创作者后台，停止上传")
        if "nodeId" in target:
            obj = (await self.call("DOM.resolveNode", **target))["object"]["objectId"]
        try:
            path = Path(path).resolve(strict=True)
            await self.call("DOM.setFileInputFiles", files=[str(path)], **target)
            confirmed = await self.call("Runtime.callFunctionOn", objectId=obj, returnByValue=True,
                                        functionDeclaration="function(){return this.files?.[0]?.name}")
            if confirmed["result"].get("value") != path.name:
                raise RuntimeError("文件控件未保留所选文件，请人工核对上传状态")
            return True
        finally:
            await self.call("Runtime.releaseObject", objectId=obj)


async def _connect(session, profile, proc, previous):
    # DevToolsActivePort is written by Chromium after it binds a loopback ephemeral port.
    for _ in range(120):
        if proc.poll() is not None:
            raise RuntimeError("浏览器已退出或 Profile 正在使用，请关闭对应后台窗口再试")
        try:
            marker = profile / "DevToolsActivePort"
            if marker.stat().st_mtime_ns != previous:
                port, endpoint = marker.read_text().splitlines()[:2]
                base = f"http://127.0.0.1:{int(port)}"
                async with session.get(base + "/json/version") as resp:
                    version = await resp.json()
                if urlsplit(version["webSocketDebuggerUrl"]).path == endpoint:
                    async with session.get(base + "/json/list") as resp:
                        for tab in await resp.json():
                            if tab["type"] == "page" and tab["url"] == "about:blank":
                                return tab["webSocketDebuggerUrl"]
        except (OSError, ValueError, aiohttp.ClientError, asyncio.TimeoutError):
            pass
        await asyncio.sleep(.1)
    raise TimeoutError("本地 CDP 连接超时")


@asynccontextmanager
async def _browser(exe, platform, headless, mock):
    profile = profile_path(platform)
    if mock:
        profile = profile / "_mock"
        if profile.resolve() != profile:
            raise ValueError("拒绝重定向模拟 Profile")
    profile.mkdir(parents=True, exist_ok=True)
    marker = profile / "DevToolsActivePort"
    previous = marker.stat().st_mtime_ns if marker.exists() else None
    flags = ["--headless=new", "--disable-gpu"] if headless else []
    proc = subprocess.Popen([exe, *flags, "--no-first-run", "--no-default-browser-check",
                             "--disable-background-networking", "--disable-sync", "--disable-extensions",
                             "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
                             f"--user-data-dir={profile}", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=2)) as session:
            url = await _connect(session, profile, proc, previous)
            async with session.ws_connect(url) as ws:
                page = _Page(ws)
                try:
                    yield page
                finally:
                    if headless and not ws.closed:
                        await ws.send_json({"id": -1, "method": "Browser.close"})
    finally:
        if headless:
            try:
                await asyncio.to_thread(proc.wait, timeout=4)
            except subprocess.TimeoutExpired:
                proc.terminate()
                await asyncio.to_thread(proc.wait, timeout=4)


_CONTEXT = """
const docs=[document,...Array.from(document.querySelectorAll('iframe'), f=>f.contentDocument).filter(Boolean)];
const visible=e=>e.getClientRects().length && e.checkVisibility({opacityProperty:true,visibilityProperty:true});
const all=s=>docs.flatMap(d=>Array.from(d.querySelectorAll(s)));
const login=docs.some(d=>/login|passport|signin/i.test(d.location.host+d.location.pathname+d.location.hash) ||
    /扫码登录|扫码登陆|扫码后登录|请使用.{0,14}扫码/.test(d.body?.innerText||'')) ||
    all('[class*="qrcode" i],[id*="qrcode" i],[class*="qr-code" i],img[alt*="扫码"],iframe[src*="login"]').some(visible);
if(login) return 'login_required';
if(location.origin!==args.origin) return 'wrong_origin';
const uploading=()=>all('[aria-busy=true],progress,[role=progressbar]').some(e=>visible(e) &&
    (e.getAttribute('aria-busy')==='true' ||
     Number(e.getAttribute('aria-valuenow')||e.value||0)<Number(e.getAttribute('aria-valuemax')||e.max||100))) ||
    docs.some(d=>/正在上传|上传中|上传失败|上传出错/.test(d.body?.innerText||''));
"""

_FILL = _CONTEXT + """
const find=k=>args.selectors[k].flatMap(all).find(e=>visible(e) && !e.disabled && !e.readOnly &&
    (e.isContentEditable || e.matches('input:not([type]),input[type=text],input[type=datetime-local],textarea,select') ||
     k==='original' && (e.type==='checkbox' || e.type==='radio' && ['1','自制','original'].includes(e.value))));
const values={...args.values}, pending=[];
if(args.verify && uploading()) pending.push('upload_pending');
// A native time option may reveal the picker. Never click a label or submit a form.
if(values.schedule){
    const scheduled=all('input[type=radio],input[type=checkbox]').find(e=>!e.disabled &&
        Array.from(e.labels||[]).some(label=>visible(label)&&label.innerText.trim()==='定时发布'));
    if(scheduled && !scheduled.checked){
        pending.push('schedule_option');
        if(!args.verify){
            const win=scheduled.ownerDocument.defaultView;
            Object.getOwnPropertyDescriptor(win.HTMLInputElement.prototype,'checked').set.call(scheduled,true);
            for(const event of ['input','change']) scheduled.dispatchEvent(new win.Event(event,{bubbles:true}));
        }
    }
}
if(values.tags && !find('tags') && !values.zone){
    const suffix='\\n'+values.tags;
    if(suffix.length<1000 && values.body.length+suffix.length<=1000){
        values.body+=suffix;
        delete values.tags;
    }
}
for(const [key,value] of Object.entries(values)){
    const e=find(key);
    if(!e){pending.push(key);continue}
    const win=e.ownerDocument.defaultView;
    const toggle=e.type==='checkbox'||e.type==='radio';
    let v=e.type==='datetime-local'?value.replace(' ','T'):value;
    if(e.tagName==='SELECT'){
        const opt=Array.from(e.options).find(o=>o.value===v || o.text.trim()===v ||
            (key==='zone' && o.text.trim()===v.split('/').pop()));
        if(!opt){pending.push(key);continue}
        v=opt.value;
    }
    const read=()=>toggle?e.checked:e.isContentEditable?e.innerText:e.value;
    const expected=toggle?true:v;
    if(read()===expected) continue;
    pending.push(key);
    if(args.verify) continue;
    if(e.isContentEditable) {e.innerText=v}
    else {
        const proto=e.tagName==='INPUT'?win.HTMLInputElement.prototype:
            e.tagName==='SELECT'?win.HTMLSelectElement.prototype:win.HTMLTextAreaElement.prototype;
        Object.getOwnPropertyDescriptor(proto,toggle?'checked':'value').set.call(e,expected);
    }
    for(const name of ['input','change']) e.dispatchEvent(new win.Event(name,{bubbles:true}));
}
return pending;
"""

# Keep the guard and the sole permitted click in the same synchronous evaluation.
_SAVE = _CONTEXT + """
if(args.mode!=='draft') throw Error('draft only');
if(uploading()) return 'upload_pending';
const safe=all('button,div[role=button],span[role=button],input[type=button]').filter(e=>{
    if(!visible(e)||e.disabled||e.closest('[aria-disabled=true],a, [inert]')||
       e.parentElement?.closest('button,[role=button],label') ||
       e.matches('[type=submit],[formaction],:disabled')||e.type==='submit'&&e.form) return false;
    const label=(e.tagName==='INPUT'?e.value:e.innerText||'').trim();
    const meta=[label,e.textContent,e.title,e.value,e.ariaLabel,e.getAttribute('data-action'),e.id,
                e.name,e.getAttribute('onclick')].join(' ')
        .replace(/\\s/g,'').toLowerCase();
    if(args.forbidden.some(word=>meta.includes(word.replace(/\\s/g,'')))) return false;
    return args.allowed.includes(label) && (e.tagName==='INPUT'||e.textContent.trim()===label);
});
if(safe.length!==1) return 'ready_for_review';
safe[0].click();
return 'draft_clicked';
"""


async def _drive(page, adapter, url, row, mode, login_only, timeout):
    validate_mode(mode)
    if mode == "plan":
        raise ValueError("离线演练不允许访问页面")
    origin = urlsplit(url)
    origin = f"{origin.scheme}://{origin.netloc}"
    navigation = await page.call("Page.navigate", url=url)
    if navigation.get("errorText"):
        raise RuntimeError(navigation["errorText"])
    end = time.monotonic() + timeout
    files = ["video", "cover"]
    selectors = {k: [adapter.selectors[k], s] if k in adapter.selectors else [s] for k, s in COMMON.items()}
    values = {k: row[k] for k in ("title", "body", "zone", "original", "schedule") if row.get(k)}
    if row.get("tags"):
        values["tags"] = ",".join(row["tags"]) if "zone" in row else " ".join("#" + t for t in row["tags"])
    if not login_only and not all(row.get(k) for k in ("video", "cover", "title", "body")):
        raise ValueError("预填计划缺少视频、封面、标题或正文")
    pending = []
    while time.monotonic() < end:
        state = await page.evaluate(_CONTEXT + "return document.readyState", origin=origin)
        if state == "login_required":
            await page.evaluate("document.title='请扫码登录 · '+document.title")
            return {"status": state, "message": "请在对应的浏览器窗口扫码登录，完成后关闭窗口并重新运行"}
        if state == "wrong_origin":
            raise ValueError("页面离开创作者后台，已停止操作")
        if state == "loading":
            await asyncio.sleep(.12)
            continue
        if login_only:
            return {"status": "login_opened", "message": "请检查登录状态，扫码完成后关闭窗口"}
        if files and await page.upload(COMMON[files[0]], row[files[0]], origin):
            files.pop(0)
            await asyncio.sleep(.15)
            continue
        if "video" not in files:
            params = dict(origin=origin, selectors=selectors, values=values)
            pending = await page.evaluate(_FILL, **params)
            if isinstance(pending, str):
                continue
            await asyncio.sleep(.25)
            pending = await page.evaluate(_FILL, **params, verify=True)
            if not files and pending == []:
                if mode == "review":
                    return {"status": "ready_for_review", "message": "请人工复核所有字段和上传状态"}
                status = await page.evaluate(_SAVE, mode=mode, origin=origin, allowed=DRAFT_LABELS, forbidden=FORBIDDEN)
                if status == "upload_pending":
                    pending = ["upload_pending"]
                    continue
                if status == "ready_for_review":
                    return {"status": status, "message": "没有唯一安全的草稿按钮，请人工复核"}
                if status == "draft_clicked":
                    return {"status": status, "message": "已点击草稿按钮，请在后台确认保存结果"}
                return {"status": status}
        await asyncio.sleep(.2)
    missing = files + (pending if isinstance(pending, list) else [pending])
    return {"status": "incomplete", "error": "未确认以下字段或上传进度，已停下 " + ", ".join(missing)}


def write_report(report):
    REPORT_ROOT.mkdir(parents=True, exist_ok=True)
    name = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:8] + ".json"
    path = REPORT_ROOT / name
    report["report_path"] = str(path)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


async def dispatch(plan, *, base_urls=None, headless=False, timeout=45):
    mode = validate_mode(plan.get("mode"))
    login_only = plan.get("login_only", False)
    if login_only and mode == "plan":
        raise ValueError("离线演练不能用于登录")
    started = time.monotonic()
    exe = find_browser_executable() if mode != "plan" else None
    rows = plan["platforms"]
    if base_urls is None:
        local = {p: os.getenv(f"CINELOOM_{p.upper()}_URL") for p in ADAPTERS}
        if any(local.values()):
            base_urls = local

    async def run(platform, row):
        start = time.monotonic()
        result = {**row, "warnings": list(row.get("warnings", []))}
        try:
            adapter = ADAPTERS[platform]
            override = (base_urls or {}).get(platform)
            if mode != "plan" and base_urls is not None and not override:
                raise ValueError("未指定模拟后台地址")
            if override:
                parts = urlsplit(override)
                if parts.scheme not in ("http", "https") or parts.hostname not in ("127.0.0.1", "localhost", "::1"):
                    raise ValueError("模拟后台仅允许本机回环地址")
            if mode == "plan":
                result["status"] = "planned"
            else:
                async with _browser(exe, platform, headless, bool(override)) as page:
                    result.update(await _drive(page, adapter, override or adapter.url, row, mode, login_only, timeout))
        except Exception as exc:
            result.update(status="error", error=f"{type(exc).__name__} {exc}")
        result["elapsed_sec"] = round(time.monotonic() - start, 3)
        return result

    results = await asyncio.gather(*(run(p, row) for p, row in rows.items()))
    return write_report({"mode": mode, "login_only": login_only, "platforms": dict(zip(rows, results)),
                         "elapsed_sec": round(time.monotonic() - started, 3)})
