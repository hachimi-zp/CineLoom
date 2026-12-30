# CineLoom 全量功能清单（代码真相源盘点）

> **盘点基线**：仓库 `main`（V14.0.0），扫描时间 `2026-12-30`。
> **盘点原则**：完全以当前仓库源码为唯一真相源，忽略过往对话记忆与旧交接文档中的规划陈述。  
> **状态口径**：`已实现`（已接通 CLI/Web/管线且可用）｜`实验中`（已有代码与测试/样片但偏专题或独立工具）｜`未接通入口`（代码存在但未挂入主 CLI 或 Web UI）｜`已废弃`（仅留向下兼容垫片，无活跃调用方）。

---

## 一、核心入口、注册表与扫描目录清单

### 1.1 核心入口文件

| 入口文件 | 角色 | 启动方式 |
| :--- | :--- | :--- |
| `cineloom.py` | 统一命令行总入口（校验、快拍、审片、渲染、批量、资产导入、AI 生成、节拍检测） | `.venv/bin/python cineloom.py ...` |
| `app.py` + `web/index.html` | 本地 Flask Web 导演台（默认端口 `5188`） | `./start_studio.sh` / `启动工作台.bat` / `.venv/bin/python app.py` |
| `src/engine/comic.py` | 四格漫画编排与漫画页导出，支持主 CLI 和独立入口 | `.venv/bin/python -m src.engine.comic ...` |
| `src/config.py` | 全局目录常量、画幅、TTS 音色、对齐模式、天光/转场/运镜/情绪元数据注册表 | 模块导入 |
| `src/engine/stage_builder.py` | 单文件 HTML 舞台汇编器（内联 `web/stage/` 全部 32 个 JS + `stage.css` 及离线资产） | 渲染与预览调用 |
| `src/engine/pipeline.py` | 端到端出片编排器（配音/卡拍 → 对齐 → 口型 → 微音效 → 封面 → MP4 → 发布包） | `cineloom.py` 与 `app.py` 调用 |

### 1.2 CLI 命令参数注册表（`cineloom.py:build_parser`）

| 类别 | 参数 |
| :--- | :--- |
| **版本与漫画** | `--version`、`--comic 故事.json 剧本.json [--voice-dir 目录] [--page-dir 目录]` |
| **资产与体检** | `--list-assets`, `--validate`, `--audit-svg`, `--fix-svg`, `--json` |
| **预览与审片** | `--snapshot`, `--review`, `--debug-motion`, `--scene`, `--cover-only` |
| **渲染与缓存** | `--profile {master,draft,preview}`, `--script`, `--aspect {16:9,9:16,both}`, `--fps {24,30,60}`, `--shutter-angle`, `--shutter-samples {3..8}`, `--workers`, `--no-gpu`, `--no-cache`, `--only-scenes`, `--clear-cache`, `--out-name` |
| **批量与系列** | `--batch`, `--series-kit` |
| **配音与音频** | `--tts {auto,seed_audio,doubao,edge}`, `--speaker`, `--resource-id`, `--voice`, `--rate`, `--audio`, `--align {auto,native,whisper_api,whisper_local,vad,proportional}`, `--bgm-file`, `--bgm-start`, `--bgm-volume`, `--detect-beats`, `--target-dur`, `--no-micro-sfx`, `--no-duck`, `--no-loudnorm`, `--no-export-pack` |
| **AI 脚本与素材入库** | `--generate`, `--style-note`, `--generate-only`, `--dump-prompt`, `--silhouettize`, `--cutout-mode`, `--out-asset`, `--import-character`, `--char-colors`, `--posterize-anime`, `--bust-crop`, `--char-palette`, `--character-prompt`, `--rig-vtracer`, `--rig-sheet`, `--rig-mode {hd,flat,cel,raw}`, `--rig-colors`, `--split-head`, `--pack-char`, `--pack-pose` |

### 1.3 Flask Web API 路由表（`app.py`）

| 路由 | 方法 | 处理函数 | Web UI 接入 |
| :--- | :--- | :--- | :--- |
| `/` | GET | `index` | 主页面 (`web/index.html`) |
| `/api/assets`, `/api/meta` | GET | `api_assets`, `api_meta` | 已接入 |
| `/api/micro-sfx/<kind>`, `/api/bgm/<name>` | GET | `api_micro_sfx`, `api_bgm` | 已接入 |
| `/api/preview-stage`, `/api/preview-audio`, `/api/preview-cover` | POST | `api_preview_stage`, `api_preview_audio`, `api_preview_cover` | 已接入 |
| `/api/validate`, `/api/director-review`, `/api/clear-cache` | POST | `api_validate`, `api_director_review`, `api_clear_cache` | 已接入 |
| `/api/audit-svgs` | GET | `api_audit_svgs` | 剪影资产库 → 全库 SVG 体检 |
| `/api/import-json`, `/api/director-prompt`, `/api/generate-script` | POST | `api_import_json`, `api_director_prompt`, `api_generate_script` | 已接入 |
| `/api/upload-silhouette`, `/api/import-character`, `/api/upload-sfx`, `/api/upload-voice`, `/api/upload-bgm` | POST | 对应上传与入库接口 | 已接入 |
| `/api/analyze_bgm`, `/api/detect_beats` | POST | `api_detect_beats`（双路由绑定同一函数） | 已接入 |
| `/api/render`, `/api/batch-render`, `/api/jobs/<job_id>`, `/api/history`, `/api/open-folder` | POST/GET | 渲染任务队列、历史记录与打开目录 | 已接入 |
| `/files/<path:rel_path>`, `/assets/<path:rel_path>` | GET | `serve_output_file`, `serve_asset_file` | 静态产物与素材服务 |

### 1.4 本次扫描目录清单

- **已扫描目录**：根目录入口脚本、`src/`（全部 37 个文件，含 `src/engine/`、`src/audio/`、`src/renderer/`）、`web/stage/`（全部 32 个 JS 与 `stage.css`）、`web/index.html`（API 调用点扫描）、`tools/space/`、`stories/`、`episodes/`、`assets/`（目录与文件类型统计）、`presets/`（文件清单统计）、`docs/`（标题与重点文档对比）、`.agents/skills/`、`tests/`（测试文件清单）。

---

## 二、按模块全量功能清单

### 模块 1：空间图谱与 V11–V14 导演引擎（核心主力）

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| V14 镜头语法与漫画表演系统 (`atlas_stage.take`) | 支持 8 种镜头（越肩 `shoulder` / 正反打 `reverse` / 主观 `pov` / 移焦 `rack` / 遮挡 `wipe` / 反应 `reaction` / 拉远 `pullback` / 跟随 `follow` + `auto` 防越轴）、7 种漫画分格版式、5 种对白气泡、6 种漫画情绪、字幕避让与双卷对比判分 | 已实现 | `src/engine/takes.py:compile_take,SHOTS,ACTIONS,LAYOUTS,BUBBLES,FX`, `web/stage/takes.js:CineTakes`, `presets/v14_gaokao_open.json` |
| V14 高考开场 20 秒样片复现脚本 | 按原无损配音/配乐一键复现 8 幕 20 秒 1080p60 样片（`output/gaokao14/`） | 已实现 | `tools/render_gaokao_open.py` |
| 真 3D 针孔透视空间图谱 (`atlas_stage`) | 连续同 `world` 场景共享桌面坐标系，支持 `model_card`、`card`、`voxel_stack`、`gpu_prop`、`memory_module`、`bracket_node`、`leaderboard`、`prompt_showcase`、`character_standee`、时间轴与 4 种连线 | 已实现 | `src/engine/spatial_atlas.py:compile_atlases`, `web/stage/spatial_atlas.js:CineSpatialAtlas` |
| 亮白三拍动态开场 (`kinetic_trilogy`) | 全屏三段式开场：悬浮白框打字+波纹 → 12 卡放射视差 → 居中计数锁屏（支持自定义 `count`/`unit`/`kicker`/`wave_models`） | 已实现 | `web/stage/spatial_atlas.js:CineSpatialAtlas` (`prompt_showcase` / `kinetic_trilogy`) |
| 口播同步动作与连线脉冲 | 支持 `read`（抬卡转正+景深虚化）、`explode`（体素分层/显卡三层拆解）、`resize`（跨幕体素高度缩放）、`gesture`（立绘挥手/点头/说话）及连线 `flow` 脉冲、卡面 `bit_groups` | 已实现 | `src/engine/spatial_atlas.py:_compile_actions`, `web/stage/spatial_atlas.js:CineSpatialAtlas` |
| 摄影棚材质与电影机位光学 | `finish: "studio"` 开启纸面颗粒/压边/金属高光/接触阴影；机位支持 `lens`、`orbit_node`、`arc`、`dolly` 及 V12 `move`（`glide`/`sweep`/`rebound`/`dive`/`orbit`/`follow`）与 `arrive_on` 关键词落点 | 已实现 | `src/engine/spatial_atlas.py:compile_atlases`, `web/stage/spatial_atlas.js:CineSpatialAtlas` |
| 桌面 6 套主题与 7 种实验室道具 (`lab_prop`) | 主题 `atlas_light`/`paper_studio`/`slate_lab`/`engineering`/`blueprint`/`night_desk`；实验室道具 `tokens`/`library`/`multimodal`/`distill`/`reasoning`/`puzzle`/`agent` | 已实现 | `web/stage/lab_props.js:CineLab`, `web/stage/spatial_atlas.js`, `presets/v12_lab.json` |
| 透视卡面投影 MG 图层 (`nodes[].graphics`) | 在 `card`/`model_card` 纸面局部坐标绘制 `text`/`number`/`stamp`/`box`/`bar`/`circle`/`underline`/`strike`/`check`/`answer`，随卡片一起透视与抬卡 | 已实现 | `src/engine/spatial_atlas.py`, `web/stage/spatial_atlas.js`, `presets/v12_card_graphics.json` |
| V13 跨幕固定 ID 道具接力 (`prop_cues`) | 以固定 ID 跨幕继承 `plane`/`pencil` 的位置、朝向与可见性，支持 `flight.prop_id` 无缝续飞与 `retire` 退场 | 已实现 | `src/engine/atlas_direction.py:compile_props`, `web/stage/atlas_direction.js:CineDirection` |
| V13 统一实验判分绑定 (`experiments` + `graphics.bind`) | 编译期执行确定性 `last_choice` / `measurement` 计算并绑定到文本、圈注、印章、数字与进度条（无 `eval`/无外网） | 已实现 | `src/engine/atlas_direction.py:add_results,bind_layer`, `presets/v13_gaokao.json` |
| V13 漫画反应分格 (`panels`) | 在图谱中插入 `left`/`right`/`center` 漫画速度线分格，支持 `nod`/`bounce`/`lean`/`shock` 与非重叠校验 | 已实现 | `src/engine/atlas_direction.py:compile_panels`, `web/stage/atlas_direction.js:CineDirection` |
| 旅程专用 3D 道具集 (`journey_prop`) | 9 种叙事道具（`keyboard`/`earth`/`servers`/`tokens`/`attention`/`decode`/`stream`/`timing`/`letter`）与纸飞机跨幕飞行 | 已实现 | `web/stage/journey.js:CineJourney`, `src/engine/spatial_atlas.py`, `presets/v11_prompt_journey.json` |

### 模块 2：V10 动效内核、2.5D 混合舞台与共享空间白板

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| AE 双数字贝塞尔与速度分析 | 解析 `X/Y` 与 `cubic-bezier(...)`，混合牛顿-二分求根与实时速度采样，内置 `ae_snap`/`ae_charge`/`ae_glide`/`ae_cue_out`/`ae_drop_in` | 已实现 | `web/stage/core.js:CineCore`, `src/engine/validator.py:valid_ease` |
| 180° 快门自适应动态模糊与峰值切镜 | 24/30/60fps、`0°–360°` 快门多子帧累积（静止帧走单次采样快路径）、`whip_pan_left`/`whip_pan_right`/`zoom_match`/`slide_match_up` 与 `--debug-motion` 速度曲线 HUD | 已实现 | `web/stage/runtime.js:CineStageRuntime,__renderShutterAt`, `src/config.py:MOMENTUM_TRANSITIONS` |
| V10 共享空间白板 (`spatial_board`) | 70/20/10 配色（`paper_studio`/`slate_lab`）的 2.5D/3D 倾斜共享白板，含 `card`/`timeline_node`/`bar_3d`/`curve_plot`/`character_standee` | 已实现 | `src/engine/spatial_board.py:compile_boards`, `web/stage/spatial_board.js:CineSpatialBoard` |
| 2.5D 混合剪影舞台与经典 6 场景 | 支持 10 套天光、7 种运镜、视差图层、轨迹关键帧、关键词踩点 `cues`、景深/颗粒后处理及 6 套经典程序化场景 | 已实现 | `web/stage/hybrid_engine.js:CineHybridEngine`, `web/stage/presets_classic.js:CineClassicScenes` |
| MG 信息图、电影特效与故事组件 | 信息图（`big_stat`/`callout`/`scroll_card`/`stroke_paths`/`crowd_sim`/`compare`）、电影特效（`sunburst_rays`/`volumetric_beams`/`diagonal_split`/`formula_write`/`editorial_quote`/`flash_card`）、故事组件（`fractal_tree`/`quill_manuscript`/`wave_zeros`/`portrait_parade`） | 已实现 | `web/stage/infographic_engine.js:CineInfographicEngine`, `web/stage/cinema_fx.js:CineCinemaFx`, `web/stage/story_primitives.js:CineStoryPrimitives` |
| V4 兼容转发层 | 将旧版 `v4_living_engine` 符号转发到重构后的 `src.engine`/`src.audio` | 已废弃 | `src/v4_living_engine.py`（全仓无活跃导入） |

### 模块 3：原创专题舞台与 Three.js 离线 3D 空间引擎

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 离线 Three.js GLB 空间信息图 (`space`) | 内嵌裁剪版 Three.js + GLTFLoader，支持本地无扩展 GLB 2.0 模型按部件拆解/复原、3D 柱图/树图/卡片/立牌与 3D 空间动效声 | 已实现 | `src/engine/space.py:validate_space,check_glb`, `web/stage/space.js:CineSpace`, `web/stage/space3d.min.js`, `src/audio/motion_fx.py`, `tools/space/` |
| 对话舞台与四格漫画 (`dialogue_stage`) | 支持双人/单人对话、气泡、30Hz 干声驱动口型、四格漫回顾与 3:4 漫画整页导出 | 已实现 | `web/stage/dialogue.js:CineDialogue`, `web/stage/comic.js:CineComic`, `src/engine/comic.py:compile_story,export_pages`（独立 CLI `python -m src.engine.comic`） |
| 采样温度专题舞台 (`temperature` / `temperature_v3`) | 扭蛋机/分支叙事与 V3 导演精修镜头解释采样温度 | 已实现 | `web/stage/temperature.js:CineTemperature`, `web/stage/temperature_v3.js:CineTemperatureV3` |
| 丝网版画舞台与分层木偶 (`print_stage`) | 丝网版画排版与 6 套分层插画木偶动作驱动 | 已实现 | `web/stage/print_stage.js:CinePrint`, `web/stage/puppet.js:CinePuppet` |
| 10 套 AI 科普/辩论专题竖屏舞台 | 赛博电影 (`cyber_stage`)、推理显微镜 (`micro_stage`)、谣言击碎 (`shatter_stage`)、幻觉实验室 (`hallucination_stage`)、竞技场能力卡 (`arena_stage`)、中文房间 (`room_stage`)、AGI 升空 (`agi_stage`)、AI 辩论 (`debate_stage`)、深夜聊天 (`chat_stage`)、感官棱镜 (`prism_stage`) | 已实现（各用独立预设格式） | `web/stage/cyber_cinema.js`, `llm_micro.js`, `myth_shatter.js`, `hallucination_lab.js`, `arena_cards.js`, `chinese_room.js`, `agi_ladder.js`, `debate_ring.js`, `midnight_chat.js`, `sensory_prism.js` |

### 模块 4：角色立绘、骨骼驱动与视觉资产管线

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 日常立绘库与专用分层动态立绘 | `assets/character_packs/jp_daily/` 含 15 位 AI 娘共 34 张 PNG；其中 `claude_casual_coat.png`、`gpt_school_smile.png` 及 V14 新增 `gemini_casual_wave.png` 在 `portrait_motion.js` 支持分层手臂/头发/音量唇动与 24 种动作复用（眼睛保留原画，不自动改眼/眨眼），其余立绘走立牌呼吸与视差 | 已实现 | `web/stage/portrait_motion.js:CinePortrait`, `web/stage/takes.js:CineTakes`, `assets/character_packs/jp_daily/` |
| 程序化矢量角色引擎 | 零素材时的纯矢量人物回退绘制 | 已实现 | `web/stage/actor_engine.js:CineActorEngine` |
| V7.1 HD 分层自动抠图、VTracer 矢量化与三视图切分 | 支持 `hd`/`flat`/`cel`/`raw` 绑骨、颈部拆头 `--split-head`、三视图自动切分为 Multi-Pose 角色包及头身比例自动缩放 | 已实现 | `src/engine/vtracer_rig.py:rig_image_with_vtracer,rig_turnaround_sheet_to_pack,import_character_pack_pose` |
| V7.0 扁平角色 SVG 导入与静图去底剪影化 | 将二次元原图/普通照片转为 2~6 色分层矢量 SVG 或纯黑剪影/保色抠图资产入库，并可输出标准重绘提示词 | 已实现 | `src/engine/character_svg.py:convert_image_to_character_svg`, `src/engine/image_cutout.py:convert_image_to_asset` |
| 分层 SVG 骨骼提取与安全/质量体检 | 解析 `<g data-pivot>` 与命名部件，执行 SVG 安全、viewBox 与骨骼审计并支持 `--fix-svg` 自动修复 | 已实现 | `src/engine/svg_rig.py:extract_svg_rig_spec`, `src/engine/svg_audit.py:audit_silhouettes_dir,normalize_svg_text` |

### 模块 5：音频、配音、对齐与演播室混音

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 多引擎连贯配音合成 | 支持火山方舟 `Doubao-Seed-Audio-1.5`（含 `reference_audio` 音色参考）、豆包 V3/V1、零密钥 Edge-TTS 及外置 `.mp3/.wav/.flac` 干声 | 已实现 | `src/audio/tts.py:synthesize_continuous_voice`, `src/config.py:SEED_AUDIO_STYLES,DOUBAO_RECOMMENDED_SPEAKERS,EDGE_VOICES` |
| 三级时间轴强制对齐与无口播字幕 | 自适应链路：原生词边界 DP 对齐 → Whisper API → 本地 faster-whisper → 零依赖 NumPy VAD 气口吸附 → 字数比例回退；支持 `atlas_captions` 无口播字幕保留 | 已实现 | `src/audio/aligner.py:align_lines_to_audio,align_lines_with_numpy_vad`, `src/engine/timeline.py:build_voice_and_timeline,atlas_captions` |
| 30Hz 干声嘴型同步 | 从音频能量提取 30Hz 帧级口型开合度并绑定到对话与 `gesture` 场景 | 已实现 | `src/audio/lip_sync.py:mouth_levels,attach_lips` |
| 节拍检测与高燃卡拍电音 BGM | NumPy 频谱通量 BPM/鼓点检测、推荐剪辑窗与 124 BPM 程序化电子卡拍 BGM 合成 | 已实现 | `src/audio/beat_sync.py:detect_audio_beats,synth_pv_electronic_bgm,resolve_beat_scene_durations` |
| 情绪驱动原声与 Foley 音景合成 | 按分幕情绪合成弦乐/钢琴/雷雨环境音及内置 5 种 Foley WAV 包 | 已实现 | `src/audio/soundscape.py:synth_cinematic_soundscape,generate_builtin_foley_pack` |
| 48kHz 毫秒级微音效与 3D 空间动效声 | 8 种程序化微音效 + 本地 SFX 峰值对齐自动轨道 + `space` 舞台运动音效 | 已实现 | `src/audio/micro_sfx.py:synthesize,collect_events,render_track`, `src/audio/motion_fx.py:motion_track` |
| FFmpeg 演播室混音 | 支持 BGM 人声侧链闪避（`--no-duck` 可关）、金句高潮厅堂混响、`-14 LUFS` 响度标准化（`--no-loudnorm` 可关） | 已实现 | `src/renderer/video.py` |

### 模块 6：渲染内核、增量缓存、审片与发布导出

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 视频分档导出 | CLI 与导演台单片、批量支持 draft 540p/24、preview 720p/30、master 1080p。固定布局视口，按档位调整像素密度。 | 已实现 | `src/config.py:video_settings`、`src/engine/pipeline.py`、`src/renderer/video.py` |
| 图谱原生草稿与自适应快门 | 全图谱视频草稿使用原生 540p 画布与 1× 纹理，投影沿用设计尺寸。按缓动速度与相机位移调整采样，转场、强制模糊保留原采样数。用 `CINELOOM_ADAPTIVE_BLUR=0` 固定采样上限对应的次数。 | 已实现 | `web/stage/{runtime,spatial_atlas}.js` |
| 静帧复用和漫画遮挡 | 同幕、同字幕、同机位且可证明可见图层静止时复用上一帧，每帧仍按原时间戳输出。完全不透明的漫画背景遮挡下跳过场景绘制。 | 已实现 | `web/stage/spatial_atlas.js:holdKey,render`、`web/stage/runtime.js:exportFrame` |
| 图谱 WebCodecs 直编 | macOS 自动模式下全图谱工程优先浏览器 AVC 编码，按幕输出 Annex B 后由 FFmpeg 封装。编码失败整片改用 libx264。常规路径支持画布 JPEG 或网页截图。编码器、采样策略纳入分幕缓存。[高考篇实测](../episodes/gaokao/README.md#渲染基准) | 已实现 | `src/engine/pipeline.py`、`src/renderer/{video,scene_cache}.py`、`web/stage/runtime.js` |
| 自动并发 | 每次启动导出时按可用内存、CPU 使用率、核数和总帧数决定 1–4 路，手动指定优先。 | 已实现 | `src/renderer/video.py:resolve_worker_count`、`psutil` |
| 图谱卡片纹理 | 投影剔除后再生成纹理，带动画图层的空白卡片复用纸底和阴影。每个舞台最多保留 16,777,216 像素卡片纹理，超限淘汰最久未使用项。 | 已实现 | `web/stage/spatial_atlas.js` |
| 无头 Chromium 多进程并发 CDP 渲染 | 常驻浏览器池 + 多路并发分片管道送 FFmpeg，自动探测硬件 H.264 编码（如 macOS `h264_videotoolbox`）与 `--no-gpu` 开关 | 已实现 | `src/renderer/video.py`, `src/renderer/browser.py:find_browser_executable` |
| 单幕内容哈希增量缓存 + V13 保守可见性裁剪 | 按引擎代码指纹 + 场景可见节点/资产/字幕求 SHA-256 键，`--only-scenes` 局部重渲无损 `concat`；V13 `outside_card` 避免改幕外静止卡引发全片重渲 | 已实现 | `src/renderer/scene_cache.py:compute_scene_cache_entries,parse_only_scenes`, `src/renderer/visibility.py:outside_card` |
| 极速关键帧快拍与 V12/V13 自动审片 | `--snapshot` 按幕拍关键帧与 3:4 封面；`--review` 自动覆盖落稳、读卡、拆解、飞行中段/交接前后、漫画分格与道具落点，输出 `review.json` 及投影/笔杆遮挡预警 | 已实现 | `src/renderer/snapshot.py`, `src/engine/director_review.py:review_shots,review_project,source_complete` |
| 静态剧本与动效对比度校验器 | 校验结构、缺失资产、SVG 合法性、关键词命中、AE 曲线语法、70/20/10 对比度、`atlas_stage` 动作/道具/分格边界 | 已实现 | `src/engine/validator.py:validate_project` |
| 3:4 电影封面与多平台发布包 | 14 套封面主题（`spatial_poster`/`comic_poster`/`dialogue_poster`/`cyber_poster` 等）+ `.srt` 外挂字幕 + `publish_copy.md`/`.json`（抖音/小红书/B站章节空降） | 已实现 | `src/engine/cover_builder.py:build_vertical_cover_html`, `src/engine/exporter.py:export_srt_subtitles,export_publish_pack` |
| AI 导演剧本生成与批量队列 / 系列母版 | LLM 一键生成 V6 剧本与定制 SVG（或 `--dump-prompt` 零密钥导出）；`--batch` + `--series-kit` 批量套用系列栏目标与期号 | 已实现 | `src/engine/generator.py:generate_project_with_llm,build_director_prompt`, `src/engine/batch.py:run_batch_queue,apply_series_kit` |

### 模块 7：本地 Web 导演台、Agent Skills 与工具脚本

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 本地 Web 导演台 | 实时预览 iframe 拖拽素材、动效曲线可视化编辑、微音效试听、静态角色换图、审片点跳转、单幕局部重渲、批量渲染队列与历史记录 | 已实现 | `app.py`, `web/index.html` |
| 项目内 Agent Skills（3 套） | `cineloom-director`（通用导演流）、`ai-motion-craft`（AE 曲线/180° 模糊/避坑日志）、`v11-spatial-atlas-doc`（V11 长片规范与视觉基准） | 已实现 | `.agents/skills/*/SKILL.md` |
| Three.js 离线运行库与教学模型构建脚本 | 打包 `web/stage/space3d.min.js` 及生成 `assets/models/` 下教学 GLB 的独立 Node 脚本 | 实验中（离线维护工具，非主运行链路） | `tools/space/vendor.mjs`, `tools/space/chip.mjs`, `tools/space/package.json` |
| 高考篇完整归档工程 | 含无损配音/原创配乐 `.flac`、字幕、台词、交互式 HTML 判分演示与复现文档 | 已实现 | `episodes/gaokao/` |

---

## 三、未深入读取范围与文档-代码差异项

### 3.1 本次未深入逐行读取的目录或文件（防止漏扫）

- `tests/`（44 个测试文件、共 222 项用例）：仅列出文件清单并运行过全量测试通过，未逐行审阅全部历史测试断言。
- `presets/`（37 份剧本 JSON）：仅核对文件名清单与核心代表预设，未逐份展开阅读全部 37 个 JSON 内部字段。
- `web/index.html`（3066 行）：仅扫描了全部 `/api/*` 请求端点与核心交互绑定，未逐行审查前端样式与所有表单边界校验逻辑。
- `web/stage/space3d.min.js`（3550 行）：压缩打包后的 Three.js 运行库，未人工展开阅读源码。
- `web/stage/` 中 10 套专题竖屏舞台 JS 的内部绘图细节：已确认导出对象与 `stage_builder.py`/`hybrid_engine.js` 接线关系，未逐行审阅每个 canvas 动画参数。
- `assets/` 下的二进制图片/音频/GLB 文件与 `tools/space/package-lock.json`：仅做目录分类与数量统计。

### 3.2 文档与代码差异清单

#### A. 仍需区分的能力

- 导演台可拖拽平面素材。完整三维物体拖拽和时间轴编辑仍属后续规划。
- `jp_daily` 已收录 15 位角色的 34 张立绘。旧交接记录中的补图任务已完成。
- 草稿和预览是 MP4 导出档位，沿用设计分辨率计算空间图谱可见性。关键帧审片与实时编辑保持原规格。

#### B. 入口核对

- 包版本、导演台元数据与命令行显示对应 V14.0.0。通过 `python cineloom.py --version` 检查。
- 四格漫画已接入主 CLI。SVG 体检可在网页查看结果，修复仍需显式运行 CLI。
- [高考篇](../episodes/gaokao/README.md)提供 V13 分镜和音轨。[当前交接](HANDOFF.md)记录本轮验收。
- **`tools/space/` 离线构建工具链**：仓库实际包含打包 Three.js 与生成教学 GLB 的 Node 工具（`vendor.mjs`、`chip.mjs`），多数概览文档未登记其存在。
- **`src/v4_living_engine.py` 兼容层与空资产目录**：`src/v4_living_engine.py` 已无任何业务引用；`assets/bgm/`、`assets/characters/`、`assets/voices/` 仅在启动时自动创建，Git 仓库内目前为 0 文件。
