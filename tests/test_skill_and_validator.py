"""测试剧本静态校验器、Agent Skill 目录规范与 CLI 原语。"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest

from src.config import BASE_DIR, PRESETS_DIR
from src.engine.validator import validate_project


class TestValidatorAndSkill(unittest.TestCase):
    def test_builtin_presets_pass_validation(self):
        for fname in ("sushi_dingfengbo_hybrid.json", "v4_tagore_living.json"):
            proj = json.loads((PRESETS_DIR / fname).read_text(encoding="utf-8"))
            rep = validate_project(proj)
            self.assertTrue(rep.ok, f"{fname} 校验失败: {rep.errors}")
            self.assertEqual(rep.missing_assets, [])
            self.assertLessEqual(rep.est_duration_sec, 60.0)

    def test_validator_catches_missing_assets_and_unmatched_keywords(self):
        bad_proj = {
            "title": "测试错误剧本",
            "cover": {"hero_asset": "silhouettes/nonexistent_hero.svg"},
            "scenes": [
                {
                    "scene_id": "hybrid",
                    "chapter": "测试幕",
                    "composition": {
                        "sky": {"preset": "moonlit_night"},
                        "assets": [{"src": "silhouettes/missing_prop.svg"}],
                        "cues": [{"on_keyword": "不存在的词", "action": "lightning_flash"}],
                    },
                    "lines": ["这里建议收藏一下，下一期你想听什么？"],
                }
            ],
        }
        rep = validate_project(bad_proj)
        self.assertFalse(rep.ok)
        self.assertIn("silhouettes/nonexistent_hero.svg", rep.missing_assets)
        self.assertIn("silhouettes/missing_prop.svg", rep.missing_assets)
        self.assertTrue(any("不存在的词" in w for w in rep.warnings))
        self.assertTrue(any("建议收藏" in w for w in rep.warnings))

    def test_cli_list_assets_and_validate_json(self):
        res_assets = subprocess.run(
            [sys.executable, str(BASE_DIR / "cineloom.py"), "--list-assets", "--json"],
            capture_output=True, text=True, check=True,
        )
        data = json.loads(res_assets.stdout)
        self.assertGreaterEqual(len(data["silhouettes"]), 8)
        self.assertIn("lightning_flash", data["cue_actions"])
        self.assertIn("dolly_in", data["camera_presets"])

        res_val = subprocess.run(
            [
                sys.executable,
                str(BASE_DIR / "cineloom.py"),
                "--script", str(PRESETS_DIR / "sushi_dingfengbo_hybrid.json"),
                "--validate", "--json",
            ],
            capture_output=True, text=True, check=True,
        )
        vdata = json.loads(res_val.stdout)
        self.assertTrue(vdata["ok"])
        self.assertEqual(vdata["scene_count"], 6)

    def test_agent_skill_structure_and_frontmatter(self):
        skills_root = BASE_DIR / ".agents" / "skills"
        skill_dirs = sorted(p.name for p in skills_root.iterdir() if p.is_dir())
        self.assertEqual(skill_dirs, ["cineloom-video"])
        skill_dir = skills_root / "cineloom-video"
        skill_md = skill_dir / "SKILL.md"
        self.assertTrue(skill_md.exists())
        text = skill_md.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn("name: cineloom-video", text)
        self.assertIn("description:", text)
        self.assertTrue((skill_dir / "agents" / "openai.yaml").exists())
        self.assertTrue((skill_dir / "references" / "production_recipe.md").exists())
        self.assertTrue((skill_dir / "references" / "visual_benchmark.jpg").exists())
        self.assertTrue((skill_dir / "references" / "cover_benchmark.png").exists())


if __name__ == "__main__":
    unittest.main()
