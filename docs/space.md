# V11 空间信息图

[GPU 示例](../presets/space_gpu.json) 在一张画布上放置图卡、任务树、柱图和本地 GLB 模型。每一幕只切换标题和对白。相机按全片秒数移动，分幕并行渲染也能回到同一个空间位置。

## 复现样片

项目根目录中使用已安装 CineLoom 依赖的 Python 和本机 Chrome。运行不需要 npm 或 CDN。增量包中的 gpu.wav 是 20.5 秒中文合成干声，不含音效。省略 --audio 会保留动作音效，但没有口播。

```bash
python cineloom.py --script presets/space_gpu.json --validate
python cineloom.py --script presets/space_gpu.json --snapshot --aspect both --out-name atlas_check
python cineloom.py --script presets/space_gpu.json --aspect both --audio gpu.wav --bgm-file none --fps 30 --workers 3 --out-name space_gpu
```

导演台打开 space_gpu.json 后，选择空间信息图镜头，在共享画布编辑器里调全片参数。在每幕中修改 title 和 line，重新录制配音时对齐 duration_sec。音画试听和导出都按同一套时间点生成音效。整条视频采用 dialogue 模式，关闭默认转场，避免相机连续移动时叠加淡化。字幕跟随每幕起止时间。

## 与 V10 一起使用

在导演台「动效与声音」里选择带秒数的相机目标，曲线会写到对应的 `space.keys[].ease`。未指定曲线时沿用原有平滑插值。节点菜单会跳到相机靠近该节点的时刻。镜头快速移动、模型拆解和节点入场可启用 180° 快门。使用 `--snapshot --debug-motion` 查看当前速度和采样数。

全片动作音效共用 `micro_sfx.wav`。取消勾选「微音效」或传入 `--no-micro-sfx` 可以全部静音，保留人声和配乐。只关闭 `space.sound.enabled` 可单独移除空间动作音效。口型始终取自混音前的干声。

## 画布

- space.keys 使用全片秒数 t，严格递增。x 和 z 是地面坐标。yaw 为绕目标的水平角，tilt 为偏离垂直俯视的角度，范围 0 到 80 度。zoom 范围 0.03 到 4。目的关键帧可加 via 数组，四个数字依次为两组贝塞尔控制点 x、z。镜头在关键帧处缓入缓出，远处面板自动虚化。全景时降低虚化强度。
- space.nodes 每项包含唯一 id、kind、x、z、at 和 label。at 表示入场秒数。面板宽 804、深 590，放置时建议预留至少 100 个单位的间距。
- space.links 每项依次填起点 id、终点 id、开始秒数。可以从同一节点分出多条连线。
- scenes 中的 composition.space_stage 使用 layout 为 spatial 的布局。项目中也能混用旧舞台。空间渲染只在配置 space 时加载本地 Three.js 包。

| kind | 示例用途 | 结构 |
| --- | --- | --- |
| cards | 三张错峰翻转的图卡 | items 是三条文字，插图为程序绘制的日景示意 |
| tree | 根节点向四个叶节点分配任务 | root 是根节点文字，items 是四条文字 |
| bars | 三组立体柱图 | items 是三条文字，values 是三个正数 |
| model | 产品旋转、拆解和复位 | open 和 close 为开始拆解和复原的秒数，spin 为每秒弧度，spread 为层距倍率 |

## 模型和声音

space.model 是 assets 下的相对路径。支持内嵌资源、无需扩展的静态 GLB 2.0 三角网格。使用低面数模型、单色材质和独立的根级部件。根级节点 extras.explode 数值控制纵向分离，负值向下，零保持中心，正值向上。缺省按根节点顺序分层。样例为原创教学示意，八步到两步假设任务等长且没有调度成本。

Three.js 负责解析、层级、矩阵和透视。Canvas 软件光栅化使用深度缓冲、平面光照、近似高光和柔和接触阴影。当前没有纹理采样、骨骼动画、物理投影或任意复杂 CAD 的性能保证。示例模型可由 [chip.mjs](../tools/space/chip.mjs) 重新生成。

space.sound.enabled 关闭后不改变原始音轨。gain 在 0 到 1 之间。标题、卡片、任务树、相机移动、立柱及模型开合触发短促的合成音效，时间来自剧本。相同采样点、相同种类只触发一次。混音前保留峰值余量。修改声音不会导致视频分幕缓存失效。

## 维护离线依赖

下列步骤仅供更新或重建资源时使用。依赖版本由 package-lock.json 锁定。[Three.js 许可](../tools/space/THREE-LICENSE.txt) 随项目分发。

```bash
cd tools/space
npm ci --ignore-scripts
node_modules/.bin/esbuild vendor.mjs --bundle --minify --global-name=Space3D --outfile=../../web/stage/space3d.min.js
node chip.mjs ../../assets/models/compute.glb
```

## 角色立牌

[双人示例](../presets/space_presenters.json) 沿用 GPU 样片的干声和时间线。将节点 kind 设成 portraits，images 填一至三张 assets 下的本地 PNG、JPEG 或 WebP 相对路径，items 按顺序填写相同数量的角色名。建议选用 2:3 透明立绘，卡框取上半身。角色按 at 起每隔 0.32 秒弹出。底座定位在世界坐标，卡面跟随镜头保持可读，保留原画眼睛。换图会使共享画布的渲染缓存失效。示例图的署名和许可见[日常立绘说明](../assets/character_packs/jp_daily/README.md)。
