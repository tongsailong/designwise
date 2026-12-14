#!/usr/bin/env python3
"""test_asset_manifest.py — asset_manifest.py 的行为测试（纯本地，无网络）。

覆盖：登记（含 sha256 / 变体 / 消费者）、缺文件拒绝、重复 id 更新而非追加、
verify 的通过 / hash 不符 / 缺字段 / 缺文件 / 缺变体 / temp 拦截 / 消费者告警与
严格模式、list 过滤、用法错误退出码。

运行：python3 scripts/test_asset_manifest.py
"""

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asset_manifest as am  # noqa: E402

# 最小合法 PNG（1x1 透明），不依赖 Pillow。
PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082"
)


def _has_pil():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


class ManifestTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.manifest = os.path.join(self.root, "asset-manifest.json")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, data=PNG_1PX):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path) or self.root, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = am.main(list(argv))
            except SystemExit as exc:
                # 与 Python 语义一致：字符串参数打印到 stderr 并以 1 退出。
                if isinstance(exc.code, str):
                    err.write(exc.code + "\n")
                    code = 1
                else:
                    code = exc.code if isinstance(exc.code, int) else 2
        return code, out.getvalue(), err.getvalue()

    def register(self, *extra, **kw):
        argv = ["register", "--manifest", self.manifest]
        argv += ["--file", kw.pop("file", "assets/images/hero.png"),
                 "--id", kw.pop("id", "hero-home"),
                 "--type", kw.pop("type", "illustration"),
                 "--source", kw.pop("source", "generated"),
                 "--license", kw.pop("license", "project-owned")]
        for key, value in kw.items():
            flag = "--" + key.replace("_", "-")
            if isinstance(value, list):
                for item in value:
                    argv += [flag, item]
            elif value is not None:
                argv += [flag, str(value)]
        return self.run_cli(*(argv + list(extra)))

    def load(self):
        with open(self.manifest, encoding="utf-8") as fh:
            return json.load(fh)


class RegisterTests(ManifestTestBase):
    def generation_meta(self, rel="assets/images/hero.png", sha=None, **overrides):
        data = {
            "schema": "designwise-image-meta/v1",
            "generated_at": "2026-11-18T10:00:00+08:00",
            "endpoint": "/images/generations",
            "request": {
                "model": "gpt-image-2.6-sunburst",
                "profile": "premium",
                "complexity": "high",
                "quality": "xhigh",
                "size": "1024x1536",
                "output_format": "png",
                "compression": None,
                "background": "opaque",
                "prompt_sha256": "a" * 64,
                "refs": [],
            },
            "response": {"usage": {"output_tokens": 123}},
            "assets": [{
                "file": rel,
                "sha256": sha or hashlib.sha256(PNG_1PX).hexdigest(),
                "bytes": len(PNG_1PX),
                "width": 1,
                "height": 1,
                "format": "png",
            }],
        }
        data.update(overrides)
        path = os.path.join(self.root, "generation.meta.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return path

    def test_01_register_computes_sha256_and_metadata(self):
        path = self.write("assets/images/hero.png")
        self.write("assets/images/hero@2x.png")
        code, out, _ = self.register(
            consumer=["prototype/index.html", "android:home"],
            variant=["assets/images/hero@2x.png"],
            model="gpt-image-2.5",
            prompt_file="concept-prompts.md",
            task="homepage redesign",
        )
        self.assertEqual(code, 0, out)
        self.assertIn("registered hero-home", out)
        data = self.load()
        self.assertEqual(data["task"], "homepage redesign")
        entry = data["assets"][0]
        self.assertEqual(entry["id"], "hero-home")
        self.assertEqual(entry["status"], "final")
        self.assertEqual(entry["consumers"], ["prototype/index.html", "android:home"])
        self.assertEqual(entry["provenance"]["model"], "gpt-image-2.5")
        self.assertEqual(entry["provenance"]["prompt_file"], "concept-prompts.md")
        self.assertEqual(len(entry["sha256"]), 64)
        self.assertEqual(entry["variants"][0]["file"], "assets/images/hero@2x.png")
        self.assertEqual(len(entry["variants"][0]["sha256"]), 64)
        self.assertTrue(os.path.isfile(path))

    def test_02_register_rejects_missing_file(self):
        code, _, err = self.register(file="assets/images/missing.png")
        self.assertEqual(code, 1)
        self.assertIn("file not found", err)
        self.assertFalse(os.path.exists(self.manifest))

    def test_03_register_rejects_missing_variant(self):
        self.write("assets/images/hero.png")
        code, _, err = self.register(variant=["assets/images/hero@2x.png"])
        self.assertEqual(code, 1)
        self.assertIn("variant not found", err)

    def test_04_same_id_updates_instead_of_appending(self):
        self.write("assets/images/hero.png")
        self.assertEqual(self.register()[0], 0)
        self.write("assets/images/hero.png", PNG_1PX + b"\x00")
        code, out, _ = self.register(model="gpt-image-2.5")
        self.assertEqual(code, 0)
        self.assertIn("updated hero-home", out)
        self.assertEqual(len(self.load()["assets"]), 1)

    def test_05_second_asset_is_added(self):
        self.write("assets/images/hero.png")
        self.write("assets/images/empty.png")
        self.assertEqual(self.register()[0], 0)
        self.assertEqual(self.register(id="empty-state", file="assets/images/empty.png")[0], 0)
        ids = [a["id"] for a in self.load()["assets"]]
        self.assertEqual(sorted(ids), ["empty-state", "hero-home"])

    def test_06_register_ingests_generation_meta(self):
        self.write("assets/images/hero.png")
        meta = self.generation_meta()
        code, out, _ = self.register(meta=meta)
        self.assertEqual(code, 0, out)
        prov = self.load()["assets"][0]["provenance"]
        self.assertEqual(prov["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(prov["api"], "/images/generations")
        self.assertEqual(prov["profile"], "premium")
        self.assertEqual(prov["complexity"], "high")
        self.assertEqual(prov["quality"], "xhigh")
        self.assertEqual(prov["requested_size"], "1024x1536")
        self.assertEqual(prov["output_format"], "png")
        self.assertEqual(prov["background"], "opaque")
        self.assertEqual(prov["created_at"], "2026-11-18T10:00:00+08:00")
        self.assertEqual(prov["prompt_sha256"], "a" * 64)
        self.assertEqual(prov["usage"], {"output_tokens": 123})
        self.assertEqual(prov["purpose"], None)

    def test_07_register_rejects_meta_sha_mismatch(self):
        self.write("assets/images/hero.png")
        meta = self.generation_meta(sha="b" * 64)
        code, _, err = self.register(meta=meta)
        self.assertEqual(code, 1)
        self.assertIn("does not match", err)

    def test_08_register_rejects_meta_with_credential_fields(self):
        self.write("assets/images/hero.png")
        meta = self.generation_meta()
        with open(meta, encoding="utf-8") as fh:
            data = json.load(fh)
        data["request"]["api_key"] = "should-never-be-here"
        with open(meta, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, _, err = self.register(meta=meta)
        self.assertEqual(code, 1)
        self.assertIn("credential-like", err)
        self.assertNotIn("should-never-be-here", err)

    def test_08b_register_rejects_failed_generation_meta(self):
        """失败/未完成的生成记录不能登记成成功素材。"""
        self.write("assets/images/hero.png")
        for status in ("failed", "requested"):
            with self.subTest(status=status):
                meta = self.generation_meta()
                with open(meta, encoding="utf-8") as fh:
                    data = json.load(fh)
                data["status"] = status
                with open(meta, "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
                code, _, err = self.register(meta=meta)
                self.assertEqual(code, 1)
                self.assertIn("status", err)

    def test_08c_register_ingests_prompt_file_from_meta(self):
        """meta 的 request.prompt_file 直接进入 provenance，避免手填漏项。"""
        self.write("assets/images/hero.png")
        meta = self.generation_meta()
        with open(meta, encoding="utf-8") as fh:
            data = json.load(fh)
        data["request"]["prompt_file"] = "assets/prompts/hero.md"
        with open(meta, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, out, _ = self.register(meta=meta)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load()["assets"][0]["provenance"]["prompt_file"],
                         "assets/prompts/hero.md")

    def test_09_explicit_args_override_meta_fields(self):
        self.write("assets/images/hero.png")
        meta = self.generation_meta()
        code, out, _ = self.register(meta=meta, quality="max", purpose="hero")
        self.assertEqual(code, 0, out)
        prov = self.load()["assets"][0]["provenance"]
        self.assertEqual(prov["quality"], "max")
        self.assertEqual(prov["purpose"], "hero")

    def test_10_re_register_preserves_documented_metadata(self):
        # crop / visual_identity / 变体主题 / prompt_file 在重登记时不得被静默清空。
        self.write("assets/images/hero.png")
        self.write("assets/images/hero-dark.webp")
        crop = '{"focus": [0.5, 0.35], "safe_area": "center 60%"}'
        vi = '{"file": "docs/design/visual-identity.md", "version": "v1",'
        vi += ' "campaign": "launch", "invariants_used": ["I1"]}'
        code, _, err = self.register(
            crop=crop, visual_identity=vi,
            variant=["assets/images/hero-dark.webp"],
            prompt_file="assets/prompts/hero.md")
        self.assertEqual(code, 0, err)
        entry = self.load()["assets"][0]
        self.assertEqual(entry["crop"]["focus"], [0.5, 0.35])
        self.assertEqual(entry["provenance"]["prompt_file"], "assets/prompts/hero.md")
        self.assertEqual(self.load()["visual_identity"]["campaign"], "launch")
        # 转换出的暗色变体由人手写主题；重登记不带这些参数时仍应保留。
        data = self.load()
        data["assets"][0]["variants"][0]["theme"] = "dark"
        with open(self.manifest, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, _, err = self.register(variant=["assets/images/hero-dark.webp"])
        self.assertEqual(code, 0, err)
        entry = self.load()["assets"][0]
        self.assertEqual(entry["crop"]["focus"], [0.5, 0.35], "crop 被重登记清空")
        self.assertEqual(entry["variants"][0]["theme"], "dark", "变体主题被清空")
        self.assertEqual(entry["provenance"]["prompt_file"], "assets/prompts/hero.md")
        self.assertEqual(self.load()["visual_identity"]["campaign"], "launch")

    def test_11_invalid_crop_json_is_usage_error(self):
        self.write("assets/images/hero.png")
        code, _, err = self.register(crop="not-json")
        self.assertEqual(code, 1)
        self.assertIn("--crop is not valid JSON", err)
        self.assertFalse(os.path.exists(self.manifest))

    def test_12_slot_and_routing_round_trip(self):
        # 槽位契约与路由决策是 2.3 的可选登记字段：写入后按原形状读回。
        self.write("assets/images/hero.png")
        self.write("slots.json", b"{}")
        slot = '{"id": "current-cover", "contract": "slots.json", "min_retained": 0.5}'
        routing = '{"decision": "gpt-image", "reason": "complex night city scene"}'
        code, _, err = self.register(slot=slot, routing=routing)
        self.assertEqual(code, 0, err)
        entry = self.load()["assets"][0]
        self.assertEqual(entry["slot"]["id"], "current-cover")
        self.assertEqual(entry["slot"]["min_retained"], 0.5)
        self.assertEqual(entry["routing"]["decision"], "gpt-image")
        self.assertIn("night city", entry["routing"]["reason"])

    def test_13_re_register_preserves_slot_and_routing(self):
        # 重登记不带这两个参数时不得静默清空。
        self.write("assets/images/hero.png")
        code, _, err = self.register(
            slot='{"id": "current-cover"}',
            routing='{"decision": "native-vector", "reason": "44dp medallion"}')
        self.assertEqual(code, 0, err)
        code, _, err = self.register()
        self.assertEqual(code, 0, err)
        entry = self.load()["assets"][0]
        self.assertEqual(entry["slot"]["id"], "current-cover", "slot 被重登记清空")
        self.assertEqual(entry["routing"]["decision"], "native-vector")

    def test_14_slot_must_be_json_object(self):
        self.write("assets/images/hero.png")
        code, _, err = self.register(slot='["current-cover"]')
        self.assertEqual(code, 1)
        self.assertIn("--slot must be a JSON object", err)


class VerifyTests(ManifestTestBase):
    def test_01_clean_manifest_passes(self):
        self.write("assets/images/hero.png")
        self.write("prototype/index.html", b"<html></html>")
        self.register(consumer=["prototype/index.html"])
        code, out, err = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out + err)
        self.assertIn('"hashes_checked": 1', out)
        self.assertIn("OK:", err)

    def test_02_hash_mismatch_fails(self):
        path = self.write("assets/images/hero.png")
        self.register()
        with open(path, "wb") as fh:
            fh.write(PNG_1PX + b"tampered")
        code, out, err = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("sha256 mismatch", out)
        self.assertIn("FAIL:", err)

    def test_03_missing_file_fails(self):
        self.write("assets/images/hero.png")
        self.register()
        os.remove(os.path.join(self.root, "assets/images/hero.png"))
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("file missing", out)

    def test_04_missing_variant_fails(self):
        self.write("assets/images/hero.png")
        self.write("assets/images/hero@2x.png")
        self.register(variant=["assets/images/hero@2x.png"])
        os.remove(os.path.join(self.root, "assets/images/hero@2x.png"))
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("variant missing", out)

    def test_05_temp_status_blocks_unless_allowed(self):
        self.write("assets/images/hero.png")
        self.register(status="temp")
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("status=temp cannot ship", out)

        code, out, err = self.run_cli("verify", "--manifest", self.manifest, "--allow-temp")
        self.assertEqual(code, 0, out + err)

    def test_06_missing_required_field_fails(self):
        self.write("assets/images/hero.png")
        self.register()
        data = self.load()
        data["assets"][0]["license"] = ""
        with open(self.manifest, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("missing fields license", out)

    def test_07_duplicate_id_fails(self):
        self.write("assets/images/hero.png")
        self.register()
        data = self.load()
        data["assets"].append(dict(data["assets"][0]))
        with open(self.manifest, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("duplicate id", out)

    def test_08_invalid_status_fails(self):
        self.write("assets/images/hero.png")
        self.register()
        data = self.load()
        data["assets"][0]["status"] = "draft"
        with open(self.manifest, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("invalid status", out)

    def test_09_missing_consumer_is_warning_by_default(self):
        self.write("assets/images/hero.png")
        self.register(consumer=["prototype/gone.html"])
        code, out, err = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out + err)
        self.assertIn("consumer not found", out)
        self.assertIn("OK:", err)

    def test_10_strict_consumers_makes_it_an_error(self):
        self.write("assets/images/hero.png")
        self.register(consumer=["prototype/gone.html"])
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest, "--strict-consumers")
        self.assertEqual(code, 1)
        self.assertIn("consumer not found", out)

    def test_11_platform_consumer_scheme_is_not_a_path(self):
        self.write("assets/images/hero.png")
        self.register(consumer=["android:home", "ios:HomeView", "web:landing", "native:card"])
        code, out, err = self.run_cli("verify", "--manifest", self.manifest,
                                      "--strict-consumers")
        self.assertEqual(code, 0, out + err)

    def test_12_missing_manifest_fails(self):
        code, _, err = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("manifest not found", err)

    def test_13_empty_manifest_passes(self):
        with open(self.manifest, "w", encoding="utf-8") as fh:
            json.dump({"version": 1, "task": "", "updated_at": "", "assets": []}, fh)
        code, out, err = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out + err)
        self.assertIn('"assets": 0', out)

    def test_14_missing_generated_provenance_warns_or_fails_strict(self):
        self.write("assets/images/hero.png")
        self.register()
        code, out, err = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out + err)
        self.assertIn("no provenance.model", out)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest,
                                    "--strict-provenance")
        self.assertEqual(code, 1)
        self.assertIn("no provenance.model", out)

    def test_15_output_format_mismatch_fails(self):
        self.write("assets/images/hero.png")
        self.register(output_format="webp")
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("does not match actual png", out)

    def test_17_strict_provenance_requires_prompt_file(self):
        self.write("assets/images/hero.png")
        self.register(model="gpt-image-2.5")
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out)
        self.assertIn("no provenance.prompt_file", out)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest,
                                    "--strict-provenance")
        self.assertEqual(code, 1, out)
        self.assertIn("no provenance.prompt_file", out)

    def test_16_manifest_with_credential_field_fails(self):
        self.write("assets/images/hero.png")
        self.register()
        data = self.load()
        data["assets"][0]["provenance"]["api_key"] = "leaked"
        with open(self.manifest, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("credential-like field", out)
        self.assertNotIn("leaked", out)

    def test_18_unknown_routing_decision_fails(self):
        self.write("assets/images/hero.png")
        self.register(routing='{"decision": "vibes", "reason": "looks nice"}')
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("routing.decision", out)

    def test_19_routing_without_reason_fails(self):
        # 路由必须写清为什么走这条路，否则「AI 画坏了才换原生」无法复盘。
        self.write("assets/images/hero.png")
        self.register(routing='{"decision": "native-vector"}')
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("routing.reason is required", out)

    def test_20_slot_contract_file_must_exist(self):
        self.write("assets/images/hero.png")
        self.register(slot='{"id": "current-cover", "contract": "missing-slots.json"}')
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("slot contract not found", out)

    def test_21_slot_without_id_fails(self):
        self.write("assets/images/hero.png")
        self.register(slot='{"contract": "slots.json"}')
        self.write("slots.json", b"{}")
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("slot must be an object with an id", out)

    def test_22_slot_with_non_file_contract_passes(self):
        # contract 允许是设计简报里的片段名，不强制落成文件。
        self.write("assets/images/hero.png")
        self.register(slot='{"id": "current-cover", "contract": "design-brief §2"}')
        code, out, err = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out + err)


class ListTests(ManifestTestBase):
    def setUp(self):
        super().setUp()
        self.write("assets/images/hero.png")
        self.write("assets/icons/mark.png")
        self.register()
        self.register(id="brand-mark", file="assets/icons/mark.png", type="icon",
                      source="vector", consumer=["android:home"])

    def test_01_list_all(self):
        code, out, _ = self.run_cli("list", "--manifest", self.manifest)
        self.assertEqual(code, 0)
        self.assertIn("hero-home", out)
        self.assertIn("brand-mark", out)

    def test_02_filter_by_type(self):
        code, out, _ = self.run_cli("list", "--manifest", self.manifest, "--type", "icon")
        self.assertEqual(code, 0)
        self.assertIn("brand-mark", out)
        self.assertNotIn("hero-home", out)

    def test_03_filter_by_consumer(self):
        code, out, _ = self.run_cli("list", "--manifest", self.manifest,
                                    "--consumer", "android:home")
        self.assertEqual(code, 0)
        self.assertIn("brand-mark", out)
        self.assertNotIn("hero-home", out)

    def test_04_json_output(self):
        code, out, _ = self.run_cli("list", "--manifest", self.manifest, "--json")
        self.assertEqual(code, 0)
        rows = json.loads(out)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["id"], "hero-home")


class UsageTests(ManifestTestBase):
    def test_01_missing_subcommand_is_usage_error(self):
        code, _, err = self.run_cli()
        self.assertEqual(code, 2)

    def test_02_invalid_manifest_shape_is_rejected(self):
        with open(self.manifest, "w", encoding="utf-8") as fh:
            json.dump(["not", "an", "object"], fh)
        code, _, err = self.run_cli("list", "--manifest", self.manifest)
        self.assertEqual(code, 2)
        self.assertIn("invalid manifest", err)

    def test_03_truncated_manifest_is_usage_error_not_traceback(self):
        with open(self.manifest, "w", encoding="utf-8") as fh:
            fh.write('{"assets": [')
        code, _, err = self.run_cli("list", "--manifest", self.manifest)
        self.assertEqual(code, 2)
        self.assertIn("invalid manifest", err)

    @unittest.skipUnless(_has_pil(), "需要 Pillow 才能识别损坏图片")
    def test_04_corrupt_image_fails_verify(self):
        path = self.write("assets/images/broken.png", b"not-a-real-png")
        code, _, _ = self.register(file="assets/images/broken.png")
        self.assertEqual(code, 0)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("asset unreadable", out)


class VectorAssetTests(ManifestTestBase):
    """矢量主资产：source=vector 合法，但内容必须像矢量，且不能削弱栅格校验。"""

    VECTOR_XML = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<vector xmlns:android="http://schemas.android.com/apk/res/android" '
        'android:width="24dp" android:height="24dp" '
        'android:viewportWidth="24" android:viewportHeight="24">'
        '<path android:fillColor="#FFFFFFFF" android:pathData="M0,0h24v24h-24z"/></vector>\n'
    )
    SVG = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
        '<path fill="#fff" d="M0 0h24v24H0z"/></svg>\n'
    )

    def test_01_vector_xml_is_a_valid_main_asset(self):
        self.write("assets/icons/ic_notification.xml", self.VECTOR_XML.encode())
        code, _, err = self.register(
            file="assets/icons/ic_notification.xml", id="notif",
            type="notification-small-icon", source="vector")
        self.assertEqual(code, 0, err)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out)
        entry = self.load()["assets"][0]
        self.assertEqual(entry["sha256"], hashlib.sha256(self.VECTOR_XML.encode()).hexdigest())
        self.assertEqual(am.asset_meta(Path(entry["file"] if os.path.isabs(entry["file"])
                                           else os.path.join(self.root, entry["file"])))["format"], "xml")

    def test_02_svg_is_a_valid_main_asset(self):
        self.write("assets/icons/mark.svg", self.SVG.encode())
        code, _, err = self.register(
            file="assets/icons/mark.svg", id="mark",
            type="icon", source="vector")
        self.assertEqual(code, 0, err)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out)
        svg_path = os.path.join(self.root, "assets/icons/mark.svg")
        self.assertEqual(am.asset_meta(Path(svg_path))["format"], "svg")

    def test_03_fake_vector_is_rejected(self):
        self.write("assets/icons/fake.svg", b"this is not a vector\n")
        code, _, _ = self.register(
            file="assets/icons/fake.svg", id="fake", type="icon", source="vector")
        self.assertEqual(code, 0)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("no <svg>/<vector> root", out)

    def test_04_unsupported_extension_is_rejected(self):
        self.write("assets/icons/spec.pdf", b"%PDF-1.4\n")
        code, _, _ = self.register(
            file="assets/icons/spec.pdf", id="spec", type="icon", source="vector")
        self.assertEqual(code, 0)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("unsupported asset format", out)

    def test_05_vector_output_format_mismatch_fails(self):
        self.write("assets/icons/mark.svg", self.SVG.encode())
        code, _, _ = self.register(
            file="assets/icons/mark.svg", id="mark", type="icon", source="vector",
            output_format="png")
        self.assertEqual(code, 0)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 1)
        self.assertIn("does not match actual svg", out)

    def test_06_vector_variant_records_format(self):
        self.write("assets/icons/ic.xml", self.VECTOR_XML.encode())
        self.write("assets/icons/ic.svg", self.SVG.encode())
        code, _, err = self.register(
            file="assets/icons/ic.svg", id="ic", type="icon", source="vector",
            variant=["assets/icons/ic.xml"])
        self.assertEqual(code, 0, err)
        variant = self.load()["assets"][0]["variants"][0]
        self.assertEqual(variant["format"], "xml")

    def test_07_svg_output_format_is_accepted(self):
        """--output-format 必须能记录 svg：脚本已支持矢量，清单不能把它挡在 argparse 层。"""
        self.write("assets/icons/mark.svg", self.SVG.encode())
        code, _, err = self.register(
            file="assets/icons/mark.svg", id="mark", type="icon", source="vector",
            output_format="svg")
        self.assertEqual(code, 0, err)
        code, out, _ = self.run_cli("verify", "--manifest", self.manifest)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load()["assets"][0]["provenance"]["output_format"], "svg")


if __name__ == "__main__":
    unittest.main(verbosity=2)
