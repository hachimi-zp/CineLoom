"""CineLoom V15 P3-A: Whole-standee performance, pose fallback and dual-character dialogue compiler."""
from __future__ import annotations

from math import isfinite
from typing import Any, Dict, List, Optional, Tuple

from .atlas_direction import number, rows

PERFORM_ACTIONS = {"enter", "exit", "lean", "rebound", "speak", "breath", "react"}
PERFORM_MARKERS = {"none", "question", "sweat", "shock", "spark"}
DIALOGUE_SHOTS = {"two_shot", "shot", "reverse", "reaction"}

# Built-in reusable action presets decoupled from character IDs or artwork paths.
ACTION_PRESETS: Dict[str, Dict[str, Any]] = {
    "enter_pop": {"action": "enter", "duration": 0.48, "ease": "0/100"},
    "exit_fade": {"action": "exit", "duration": 0.42, "ease": "100/0"},
    "appeal_shock": {"action": "rebound", "duration": 0.68, "marker": "question", "intensity": 1.0},
    "gentle_lean": {"action": "lean", "duration": 0.85, "intensity": 0.85},
    "speak_beat": {"action": "speak", "duration": 0.62, "intensity": 0.9},
    "short_breath": {"action": "breath", "duration": 1.05, "intensity": 0.75},
    "aha_react": {"action": "react", "duration": 0.72, "marker": "spark", "intensity": 0.95},
}


def _resolve_pose(
    node: Dict[str, Any],
    pose_name: Optional[str],
    missing_poses: List[Dict[str, Any]],
    *,
    at_sec: float,
    asset_exists_fn,
) -> Tuple[str, bool]:
    """Resolve an optional semantic pose name to an existing whole-image path, falling back cleanly."""
    base_src = str(node.get("src") or "").strip()
    if not pose_name:
        return base_src, False
    pose_key = str(pose_name).strip()
    if not pose_key:
        return base_src, False
    poses = node.get("poses")
    candidate = poses.get(pose_key) if isinstance(poses, dict) else None
    if isinstance(candidate, str) and candidate.strip() and asset_exists_fn(candidate.strip()):
        return candidate.strip(), False
    missing_poses.append({
        "target": node["id"],
        "character": str(node.get("title") or node["id"]),
        "pose": pose_key,
        "fallback_src": base_src,
        "at": round(float(at_sec), 3),
    })
    return base_src, True


def _validate_perform_fields(entry: Dict[str, Any], target_id: str) -> Dict[str, Any]:
    action_name = str(entry.get("action", "speak")).strip()
    if action_name not in PERFORM_ACTIONS:
        raise ValueError(f"atlas_stage 表演动作无效: {action_name!r} ({target_id})")
    marker = str(entry.get("marker", "none") or "none").strip()
    if marker not in PERFORM_MARKERS:
        raise ValueError(f"atlas_stage 反应符号无效: {marker!r} ({target_id})")
    side = str(entry.get("side", "auto") or "auto").strip()
    if side not in ("auto", "left", "right"):
        raise ValueError(f"atlas_stage 表演朝向 side 无效: {side!r} ({target_id})")
    intensity = number(entry.get("intensity", 1.0), "intensity")
    if not 0.1 <= intensity <= 2.0:
        raise ValueError(f"atlas_stage 表演强度 intensity 应在 0.1~2.0: {intensity}")
    bubble = entry.get("bubble")
    if bubble is not None:
        if not isinstance(bubble, str):
            raise ValueError(f"atlas_stage bubble 需要字符串 ({target_id})")
        bubble = bubble.strip() or None
    out = {
        **entry,
        "action": action_name,
        "marker": marker,
        "side": side,
        "intensity": float(intensity),
    }
    if bubble is not None:
        out["bubble"] = bubble
    elif "bubble" in out:
        out.pop("bubble")
    return out


def compile_perform_action(
    raw: Dict[str, Any],
    node: Dict[str, Any],
    motions: List[Dict[str, Any]],
    to_abs_time,
    scene_end: float,
    preset_lib: Dict[str, Dict[str, Any]],
    missing_poses: List[Dict[str, Any]],
    asset_exists_fn,
) -> Dict[str, Any]:
    """Compile a reusable whole-standee `perform` action decoupled from image paths."""
    merged = dict(raw)
    preset_name = merged.get("preset")
    if preset_name is not None:
        if not isinstance(preset_name, str) or preset_name not in preset_lib:
            raise ValueError(f"atlas_stage 未知表演预设: {preset_name!r}")
        merged = {**preset_lib[preset_name], **{k: v for k, v in merged.items() if k != "preset"}}
    merged = _validate_perform_fields(merged, node["id"])
    start = to_abs_time(merged)
    length = float(merged.get("duration", 0.72))
    if not isfinite(length) or length <= 0 or start < node["enter"] - 1e-6:
        raise ValueError(f"atlas_stage 表演时段无效 {node['id']}")
    node_limit = min(scene_end, float(node.get("leave", scene_end)))
    if ("on_keyword" in raw or "on_line" in raw) and start + length > node_limit and node_limit - start >= 0.15:
        length = max(0.15, node_limit - start)
    end = start + length
    if end > node_limit + 1e-6:
        raise ValueError(f"atlas_stage 表演时段越界 {node['id']}")

    for prev in motions:
        if prev.get("type") == "perform" and prev.get("target") == node["id"]:
            if start < prev["end"] - 1e-6 and end > prev["start"] + 1e-6:
                raise ValueError(f"atlas_stage 同一立绘表演重叠 {node['id']}")

    resolved_src, fell_back = _resolve_pose(
        node, merged.get("pose"), missing_poses, at_sec=start, asset_exists_fn=asset_exists_fn
    )
    node["perform_enabled"] = True
    action = {
        **merged,
        "type": "perform",
        "target": node["id"],
        "start": start,
        "end": end,
        "resolved_src": resolved_src,
        "pose_fallback": fell_back,
    }
    return action


def compile_dialogue(
    atlas: Dict[str, Any],
    nodes: List[Dict[str, Any]],
    motions: List[Dict[str, Any]],
    to_abs_time,
    scene_start: float,
    scene_end: float,
    preset_lib: Dict[str, Dict[str, Any]],
    missing_poses: List[Dict[str, Any]],
    asset_exists_fn,
) -> Optional[Dict[str, Any]]:
    """Compile single- or dual-character dialogue turns with 180-degree axis preservation."""
    cfg = atlas.get("dialogue")
    if cfg is None:
        return None
    if not isinstance(cfg, dict):
        raise ValueError("atlas_stage dialogue 需要对象")
    by_id = {n["id"]: n for n in nodes}

    raw_cast = cfg.get("cast")
    if raw_cast is None:
        raw_cast = []
        for turn in rows(cfg, "turns"):
            for role in ("speaker", "listener"):
                rid = turn.get(role)
                if rid and rid not in raw_cast:
                    raw_cast.append(rid)
    if not isinstance(raw_cast, list) or not 1 <= len(raw_cast) <= 2:
        raise ValueError("atlas_stage dialogue.cast 需要 1~2 个立绘节点 ID")

    cast_nodes: List[Dict[str, Any]] = []
    for cid in raw_cast:
        node = by_id.get(cid)
        if not node or node.get("kind") != "character_standee":
            raise ValueError(f"atlas_stage dialogue 角色目标无效: {cid!r}")
        node["perform_enabled"] = True
        cast_nodes.append(node)

    # Canonical left-to-right axis order (180-degree rule: left never crosses to right of right).
    axis_order = [n["id"] for n in sorted(cast_nodes, key=lambda n: (n["wx"], n["id"]))]
    if len(axis_order) == 2 and abs(by_id[axis_order[0]]["wx"] - by_id[axis_order[1]]["wx"]) < 1e-3:
        raise ValueError("atlas_stage 双人对话角色 wx 坐标重合，无法建立 180° 轴线")

    turns_out: List[Dict[str, Any]] = []
    last_end = scene_start - 1e-6
    for raw in rows(cfg, "turns"):
        speaker = raw.get("speaker")
        if speaker not in raw_cast:
            raise ValueError(f"atlas_stage dialogue speaker 不在 cast 中: {speaker!r}")
        listener = raw.get("listener")
        if listener is None and len(raw_cast) == 2:
            listener = next(cid for cid in raw_cast if cid != speaker)
        if listener is not None:
            if listener not in raw_cast or listener == speaker:
                raise ValueError(f"atlas_stage dialogue listener 无效: {listener!r}")

        shot = str(raw.get("shot", "shot" if len(raw_cast) == 2 else "reaction")).strip()
        if shot not in DIALOGUE_SHOTS:
            raise ValueError(f"atlas_stage dialogue shot 无效: {shot!r}")

        start = to_abs_time(raw)
        length = number(raw.get("duration", 1.2), "dialogue.duration")
        if length <= 0:
            raise ValueError("atlas_stage dialogue 时长需为正数")
        sp_node = by_id[speaker]
        if start < sp_node["enter"] - 1e-6:
            raise ValueError(f"atlas_stage dialogue 发言早于角色入场: {speaker}")
        if ("on_keyword" in raw or "on_line" in raw) and start + length > scene_end and scene_end - start >= 0.15:
            length = max(0.15, scene_end - start)
        end = start + length
        if end > scene_end + 1e-6:
            raise ValueError(f"atlas_stage dialogue 发言时段越界: {speaker}")
        if start < last_end - 1e-6:
            raise ValueError(f"atlas_stage dialogue 连续台词重叠，避免抢焦点: {speaker}")
        last_end = end

        sp_src, sp_fb = _resolve_pose(
            sp_node, raw.get("pose"), missing_poses, at_sec=start, asset_exists_fn=asset_exists_fn
        )
        ls_src, ls_fb = (None, False)
        if listener:
            ls_src, ls_fb = _resolve_pose(
                by_id[listener], raw.get("listener_pose"), missing_poses, at_sec=start, asset_exists_fn=asset_exists_fn
            )

        action_name = str(raw.get("action", "speak" if shot != "reaction" else "react")).strip()
        if action_name not in PERFORM_ACTIONS:
            raise ValueError(f"atlas_stage dialogue action 无效: {action_name!r}")
        marker = str(raw.get("marker", "none") or "none").strip()
        if marker not in PERFORM_MARKERS:
            raise ValueError(f"atlas_stage dialogue marker 无效: {marker!r}")
        bubble = raw.get("bubble")
        if bubble is not None:
            if not isinstance(bubble, str):
                raise ValueError("atlas_stage dialogue bubble 需要字符串")
            bubble = bubble.strip() or None

        ls_action = raw.get("listener_action")
        if ls_action is not None:
            ls_action = str(ls_action).strip()
            if ls_action not in PERFORM_ACTIONS:
                raise ValueError(f"atlas_stage dialogue listener_action 无效: {ls_action!r}")

        # Keep camera yaw on the front side of the 180-degree axis line (bounded within ±14°).
        left_side = speaker == axis_order[0]
        if shot == "two_shot":
            yaw_deg = 0.0
        elif shot == "reverse":
            yaw_deg = 6.0 if left_side else -6.0
        elif shot == "reaction":
            yaw_deg = -4.0 if left_side else 4.0
        else:  # "shot"
            yaw_deg = -6.0 if left_side else 6.0

        turn = {
            "speaker": speaker,
            "listener": listener,
            "start": start,
            "end": end,
            "shot": shot,
            "action": action_name,
            "listener_action": ls_action,
            "marker": marker,
            "bubble": bubble,
            "pose": raw.get("pose"),
            "resolved_src": sp_src,
            "pose_fallback": sp_fb,
            "listener_pose": raw.get("listener_pose"),
            "listener_src": ls_src,
            "listener_pose_fallback": ls_fb,
            "side": str(raw.get("side", "auto") or "auto"),
            "intensity": float(number(raw.get("intensity", 1.0), "intensity")),
            "axis_yaw_deg": yaw_deg,
        }
        turns_out.append(turn)

        # Also check that speaker doesn't overlap an explicit `perform` action on the same standee.
        for prev in motions:
            if prev.get("type") == "perform" and prev.get("target") == speaker:
                if start < prev["end"] - 1e-6 and end > prev["start"] + 1e-6:
                    raise ValueError(f"atlas_stage dialogue 与显式 perform 动作重叠: {speaker}")

    return {
        "cast": list(raw_cast),
        "axis_order": axis_order,
        "auto_camera": bool(cfg.get("auto_camera", False)),
        "listener_dim": float(number(cfg.get("listener_dim", 0.14), "listener_dim")),
        "turns": turns_out,
    }


def compile_dialogue_camera_stops(
    dialogue: Dict[str, Any],
    nodes: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Build axis-safe shot/reverse-shot/reaction camera stops when `dialogue.auto_camera` is enabled."""
    if not dialogue or not dialogue.get("auto_camera") or not dialogue.get("turns"):
        return []
    by_id = {n["id"]: n for n in nodes}
    cast = dialogue["cast"]
    stops: List[Dict[str, Any]] = []
    for i, turn in enumerate(dialogue["turns"]):
        sp = by_id[turn["speaker"]]
        ls = by_id[turn["listener"]] if turn.get("listener") else None
        shot = turn["shot"]
        if shot == "two_shot" or not ls:
            if ls:
                cx = (sp["wx"] + ls["wx"]) * 0.5
                cy = (sp["wy"] + ls["wy"]) * 0.5 - 120.0
                zoom = 1.05
            else:
                cx = sp["wx"]
                cy = sp["wy"] - 140.0
                zoom = 1.24
            tilt = 14.0
        elif shot == "reaction":
            cx = sp["wx"] * 0.82 + ls["wx"] * 0.18
            cy = sp["wy"] - 170.0
            zoom = 1.34
            tilt = 11.0
        else:  # "shot" or "reverse" — biased toward speaker while keeping axis order intact
            cx = sp["wx"] * 0.72 + ls["wx"] * 0.28
            cy = sp["wy"] * 0.72 + ls["wy"] * 0.28 - 150.0
            zoom = 1.26
            tilt = 12.0
        stops.append({
            "t": turn["start"],
            "duration": 0.0 if i == 0 else min(0.55, max(0.24, (turn["end"] - turn["start"]) * 0.28)),
            "cam_x": round(cx, 2),
            "cam_y": round(cy, 2),
            "zoom": zoom,
            "tilt_x_deg": tilt,
            "yaw_deg": turn["axis_yaw_deg"],
            "lens": 1.45,
            "ease": "62/78",
            "move": "glide",
            "dialogue_shot": shot,
            "speaker": turn["speaker"],
            "axis_order": list(dialogue["axis_order"]),
            "_abs_start": True,
        })
    return stops
