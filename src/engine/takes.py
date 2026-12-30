"""V14 shot grammar. A take owns a scene and uses its local clock."""
from .atlas_direction import number, rows

SHOTS = "shoulder reverse pov rack wipe reaction pullback follow".split()
PACE = {"hook": (.6, 1.5), "talk": (1.5, 3), "explain": (3, 6), "beat": (.3, 1.2)}
ACTIONS = """breathe nod tilt wave point present raise show chin fold read tap
shock question sigh proud give receive flip write freeze peek slam retreat""".split()
LAYOUTS = {"solo": 1, "duo": 2, "slash": 2, "lead": 3, "strip": 3, "inset": 2, "burst": 1}
BUBBLES = "say think whisper yell aside".split()
FX = "shock sweat deadpan shine tension idea".split()


def compile_take(atlas, duration, continuity):
    take = atlas.get("take")
    if take is None:
        continuity.clear()
        return
    if not isinstance(take, dict):
        raise ValueError("take 需要对象")
    cast = rows(take, "cast")
    papers = rows(take, "papers")
    if not cast and not papers and not take.get("title"):
        raise ValueError("镜头没有主体")
    if take.get("title") is not None and (not isinstance(take["title"], list)
            or len(take["title"]) != 2 or not all(isinstance(v, str) and v for v in take["title"])):
        raise ValueError("片名需要两行")
    if take.get("badge") is not None:
        badge = take["badge"]
        if not isinstance(badge, dict) or not isinstance(badge.get("text"), str) or not (
                0 <= number(badge.get("at", 0), "badge.at") < duration):
            raise ValueError("印章内容或时间无效")
    shot = take.get("shot", "auto")
    if shot == "auto":
        if len(papers) > 1 or take.get("title"):
            shot = "pullback"
        elif papers:
            shot = "follow" if "circle" in papers[0] else "pov"
        elif any(m.get("fx") == "shock" for m in cast):
            shot = "reaction"
        elif len(cast) == 2 and "layout" not in take:
            shot = "shoulder"
        else:
            shot = "reverse"
        if shot == continuity.get("last") == continuity.get("previous"):
            shot = "pullback" if shot != "pullback" else "reverse"
    if shot not in SHOTS:
        raise ValueError(f"未知镜头 {shot}")
    pace = take.get("pace", "talk")
    if pace not in PACE:
        raise ValueError("未知节奏")
    lo, hi = PACE[pace]
    take["pace_hint"] = "short" if duration < lo else "long" if duration > hi else "ok"
    take["shot"] = shot
    take["duration"] = duration
    if take.get("turn") not in (None, "page", "paper"):
        raise ValueError("未知转场")
    if take.get("reset_axis"):
        continuity.clear()
    if shot == continuity.get("last") == continuity.get("previous") and not take.get("repeat"):
        raise ValueError("连续三次同运镜，明确需要时设 repeat")
    continuity["previous"], continuity["last"] = continuity.get("last"), shot
    layout = take.setdefault("layout", "solo" if shot == "shoulder" else
                             {2:"duo", 3:"strip"}.get(len(cast), "solo"))
    if layout not in LAYOUTS or len(cast) > (2 if shot == "shoulder" else LAYOUTS[layout]):
        raise ValueError("分格人数与版式不匹配")
    if shot == "shoulder" and len(cast) != 2:
        raise ValueError("越肩镜头需要两人")
    for i, m in enumerate(cast):
        if not all(isinstance(m.get(k), str) and m[k].strip() for k in ("name", "src")):
            raise ValueError("角色需要 name 与 src")
        if not .45 <= number(m.get("zoom", 1), "zoom") <= 1.5:
            raise ValueError("人物缩放越界")
        side = m.get("side", "left" if i == 0 else "right")
        if side not in ("left", "right", "center"):
            raise ValueError("未知角色方向")
        if side != "center" and continuity.setdefault(m["name"], side) != side:
            raise ValueError(f"{m['name']} 越轴，新空间可设 reset_axis")
        m["side"] = side
        if m.get("fx") and m["fx"] not in FX:
            raise ValueError("未知漫画情绪")
        if m.get("action", "breathe") not in ACTIONS:
            raise ValueError("未知角色动作")
        end = 0
        for cue in rows(m, "beats"):
            t, d = number(cue.get("t"), "t"), number(cue.get("duration"), "duration")
            if cue.get("action") not in ACTIONS or t < end or d <= 0 or t+d > duration+.001:
                raise ValueError("动作越界、重叠或无效")
            end = t+d
    end = 0
    caps = []
    for line in rows(take, "lines"):
        a, b = number(line.get("start"), "start"), number(line.get("end"), "end")
        text = line.get("text")
        who = line.get("speaker")
        if who is not None and (type(who) is not int or not 0 <= who < len(cast)):
            raise ValueError("发言人不存在")
        if line.get("style", "say") not in BUBBLES or not isinstance(text, str) or not text.strip():
            raise ValueError("气泡内容无效")
        if a < end or b-a < .25 or b > duration+.001:
            raise ValueError("对白重叠或越界")
        if len(text.replace("|","")) > 32 or text.count("|") > 2:
            raise ValueError("请拆分长对白")
        if who is not None and (layout == "strip" or (layout in ("lead", "inset") and who)
                                or (shot == "shoulder" and who)):
            line["caption"] = True
        if not line.get("caption") and who is not None and "|" not in text and len(text) > 9:
            width = (len(text)+2)//3 if len(text) > 16 else (len(text)+1)//2
            line["text"] = "|".join(text[i:i+width] for i in range(0,len(text),width))
        caps.append(dict(start=a, end=b, text=text.replace("|", "")))
        end = b
    if caps:
        atlas["timed_captions"] = caps
    for paper in papers:
        for key in ("circle", "stamp", "reveal"):
            if key in paper:
                number(paper[key], key)
        if not paper.get("bind") and not isinstance(paper.get("reply"), str):
            raise ValueError("试卷需要 reply 或 bind")
        if paper.get("bind"):
            data = next((e for e in atlas.get("experiments", []) if e["id"] == paper["bind"]), None)
            if not data or data.get("rule") != "last_choice":
                raise ValueError("试卷需要本幕 last_choice 实验")
            from .atlas_direction import add_results
            result = {}
            add_results(result, {"experiments":[data]})
            paper.update(result[paper["bind"]])
    if len(papers) > 2:
        raise ValueError("最多两张试卷")
