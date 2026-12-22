from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from ai_first.config import ConfigError, load_config
from ai_first.render import DriftError, build, check_repository, render_repository


FRAMEWORK_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = FRAMEWORK_ROOT / "tests" / "fixtures" / "minimal"


class ConsumerTestCase(unittest.TestCase):
    def copy_fixture(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name) / "consumer"
        shutil.copytree(FIXTURE_ROOT, root)
        return temporary, root


class RenderTests(ConsumerTestCase):
    def test_render_is_deterministic(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)

        self.assertEqual(build(root, FRAMEWORK_ROOT), build(root, FRAMEWORK_ROOT))

    def test_render_is_idempotent_and_records_source_identity(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)

        changed = render_repository(root, FRAMEWORK_ROOT)
        self.assertEqual(
            changed,
            [
                ".ai-first.lock",
                ".ai-first/check.py",
                "AGENTS.md",
                "docs/agent-harness.md",
            ],
        )
        check_repository(root, FRAMEWORK_ROOT)
        self.assertEqual(render_repository(root, FRAMEWORK_ROOT), [])

        lock = json.loads((root / ".ai-first.lock").read_text(encoding="utf-8"))
        self.assertEqual(lock["framework"]["version"], "1.12.1")
        self.assertIsNone(lock["framework"]["source_revision"])
        self.assertIsNone(lock["framework"]["source_commit"])
        self.assertNotIn(str(FRAMEWORK_ROOT), json.dumps(lock))

    def test_manual_output_drift_fails(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)
        (root / "AGENTS.md").write_text("manual drift\n", encoding="utf-8")

        with self.assertRaisesRegex(DriftError, "drifted AGENTS.md"):
            check_repository(root, FRAMEWORK_ROOT)

    def test_check_and_render_handle_output_and_lock_together(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)
        agents = root / "AGENTS.md"
        lock = root / ".ai-first.lock"

        for missing, drifted in ((agents, lock), (lock, agents)):
            with self.subTest(missing=missing.name):
                missing.unlink()
                drifted.write_bytes(b"modified")
                with self.assertRaises(DriftError) as error:
                    check_repository(root, FRAMEWORK_ROOT)
                self.assertCountEqual(
                    str(error.exception).split("; "),
                    [f"missing {missing.name}", f"drifted {drifted.name}"],
                )
                self.assertEqual(render_repository(root, FRAMEWORK_ROOT), [lock.name, agents.name])
                check_repository(root, FRAMEWORK_ROOT)

    def test_overlay_drift_fails_until_rendered(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)
        overlay = root / ".ai-first" / "overlays" / "agents-project.md"
        overlay.write_text(
            overlay.read_text(encoding="utf-8") + "\n- New repository rule.\n",
            encoding="utf-8",
        )

        with self.assertRaises(DriftError):
            check_repository(root, FRAMEWORK_ROOT)
        self.assertIn("AGENTS.md", render_repository(root, FRAMEWORK_ROOT))
        check_repository(root, FRAMEWORK_ROOT)


class GeneratedGuidanceTests(ConsumerTestCase):
    def test_generated_guidance_preserves_operating_contract(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        first = build(root, FRAMEWORK_ROOT)
        self.assertIn(
            b"- Publication boundary check: `scripts/check-publication-boundary.py`.",
            first.outputs["docs/agent-harness.md"],
        )
        self.assertIn(
            b"VCS-isolated checkout",
            first.outputs["docs/agent-harness.md"],
        )
        self.assertIn(
            b"Git-backed checkout",
            first.outputs["AGENTS.md"],
        )
        self.assertIn(
            b"repository-native gate",
            first.outputs["docs/agent-harness.md"],
        )
        self.assertIn(
            b"task-local publication authorization",
            first.outputs["docs/agent-harness.md"],
        )
        self.assertIn(
            b"empty working-copy change",
            first.outputs["AGENTS.md"],
        )
        self.assertIn(
            "phase, tool 또는 context compaction".encode(),
            first.outputs["AGENTS.md"],
        )
        self.assertIn(
            b"Scope proportionality",
            first.outputs["AGENTS.md"],
        )
        self.assertIn(
            b"contract/status review",
            first.outputs["docs/agent-harness.md"],
        )
        # 중앙 문서 없이 배포되는 두 entrypoint의 리뷰 계약 누락을 탐지한다.
        self.assertIn(b"Change review:", first.outputs["AGENTS.md"])
        for output in ("AGENTS.md", "docs/agent-harness.md"):
            self.assertIn("변경 전 의도·제약·".encode(), first.outputs[output])
            self.assertIn("immutable revision과 경로".encode(), first.outputs[output])
            # 중앙 lifecycle을 읽지 않는 소비자도 두 보완 기준을 전달받는다.
            for contract in (
                "테스트 기대값은 원래 요구·계약",
                "유지할 동작",
                "교정 피드백",
                "같은 원인",
            ):
                self.assertIn(contract.encode(), first.outputs[output])
        self.assertIn(
            (
                "10. 의미 있고 검증된 결과를 하나 이상의 독립적으로 설명 가능한 local change로\n"
                "    describe하고 새 empty working-copy change를 만든 뒤 다음 logical unit으로 이동한다."
            ).encode(),
            first.outputs["docs/agent-harness.md"],
        )


class StandaloneTests(ConsumerTestCase):
    def test_generated_checker_runs_without_framework_checkout(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)

        completed = subprocess.run(
            [sys.executable, ".ai-first/check.py"],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_standalone_check_rejects_tampered_framework_metadata(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)
        lock_path = root / ".ai-first.lock"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["framework"]["source_kind"] = "release"
        lock["framework"]["source_revision"] = "v9.9.9"
        lock["framework"]["source_commit"] = "f" * 40
        lock["profiles"] = ["tampered-profile"]
        framework_input = next(iter(lock["framework_inputs"]))
        lock["framework_inputs"][framework_input] = "0" * 64
        lock_path.write_text(
            json.dumps(lock, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        completed = subprocess.run(
            [sys.executable, ".ai-first/check.py"],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertNotEqual(completed.returncode, 0)
        for message in (
            "framework.source_kind does not match .ai-first.toml",
            "framework.source_revision does not match .ai-first.toml",
            "profiles does not match .ai-first.toml",
            "framework.digest does not match framework_inputs",
        ):
            self.assertIn(message, completed.stdout)

    def test_standalone_check_rejects_invalid_development_source_commit(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)
        lock_path = root / ".ai-first.lock"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["framework"]["source_commit"] = "f" * 40
        lock_path.write_text(
            json.dumps(lock, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        completed = subprocess.run(
            [sys.executable, ".ai-first/check.py"],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn(
            "development source requires null source_revision and source_commit",
            completed.stdout,
        )


class LifecycleTests(ConsumerTestCase):
    def test_standalone_check_rejects_completed_active_work(self) -> None:
        terminal_statuses = (
            "상태: 완료\n",
            "Status: completed\n",
            "**Status:** **Done**\n",
            "- Status: Completed — Maintenance Mode\n",
            "Status: Superseded by P16\n",
            "Status: deferred; resume in a future milestone\n",
            "Status: implemented and rendered QA passed\n",
            "상태: `completed — keep`\n",
            "## Status\n\nCompleted. Canonical acceptance passed.\n",
            "## 상태\n\n완료. 후속 작업은 별도 milestone이다.\n",
        )
        for status in terminal_statuses:
            with self.subTest(status=status):
                temporary, root = self.copy_fixture()
                self.addCleanup(temporary.cleanup)
                render_repository(root, FRAMEWORK_ROOT)
                packet = root / "docs" / "todo-release" / "spec.md"
                packet.parent.mkdir(parents=True)
                packet.write_text(
                    f"# Release\n\n{status}",
                    encoding="utf-8",
                )

                completed = subprocess.run(
                    [sys.executable, ".ai-first/check.py"],
                    cwd=root,
                    text=True,
                    capture_output=True,
                    check=False,
                )

                self.assertNotEqual(completed.returncode, 0)
                self.assertIn(
                    "completed active-work packet requires artifact transfer and cleanup",
                    completed.stdout,
                )
                self.assertIn("docs/todo-release/spec.md", completed.stdout)

    def test_standalone_check_accepts_active_or_archived_work(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)
        active = root / "docs" / "todo-release" / "spec.md"
        active.parent.mkdir(parents=True)
        active.write_text("# Release\n\n상태: 진행 중\n", encoding="utf-8")
        archived = root / "docs" / "milestones" / "release" / "spec.md"
        archived.parent.mkdir(parents=True)
        archived.write_text(
            "# Release\n\n상태: 완료\n\n보존 이유: release 감사에 필요한 원본 계약.\n",
            encoding="utf-8",
        )

        completed = subprocess.run(
            [sys.executable, ".ai-first/check.py"],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_standalone_preserves_native_entries_and_skips_directory_links(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)
        docs = root / "docs"
        packet = docs / "todo-local"
        packet.mkdir(parents=True)
        evidence = packet / ".evidence"
        evidence.write_text("keep", encoding="utf-8")
        target = docs / "unrelated"
        target.mkdir()
        link = docs / "todo-link"
        link.symlink_to(target, target_is_directory=True)
        result = subprocess.run(
            [sys.executable, ".ai-first/check.py"], cwd=root,
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(link.is_symlink())
        self.assertEqual(evidence.read_text(encoding="utf-8"), "keep")

    def test_native_packet_survives_update_and_closes_without_new_schema(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        render_repository(root, FRAMEWORK_ROOT)
        packet = root / "docs" / "todo-retry"
        packet.mkdir(parents=True)
        native_files = {
            packet / "spec.md": "# Retry\n\n상태: 진행 중\n\n기존 native 계획 형식.\n",
            packet / "open-questions.md": "# 질문\n\n미결정 없음.\n",
        }
        for path, content in native_files.items():
            path.write_text(content, encoding="utf-8")
        overlay = root / ".ai-first" / "overlays" / "agents-project.md"
        overlay.write_text(
            overlay.read_text(encoding="utf-8") + "\n- Preserve the native retry contract.\n",
            encoding="utf-8",
        )

        render_repository(root, FRAMEWORK_ROOT)
        for path, content in native_files.items():
            self.assertEqual(path.read_text(encoding="utf-8"), content)
        self.assertIn(
            "Preserve the native retry contract.",
            (root / "AGENTS.md").read_text(encoding="utf-8"),
        )

        # 문서의 의미적 충분성이 아니라 native 형식과 완료 후 독립 실행을 검사한다.
        for closed in (False, True):
            with self.subTest(closed=closed):
                if closed:
                    (root / "docs" / "retry.md").write_text(
                        "# Retry contract\n\n시도 횟수를 유지한다.\n", encoding="utf-8"
                    )
                    for path in native_files:
                        path.unlink()
                    # 파일만 지운 상태는 로컬 검증에서 감지하고 직접 삭제하지 않는다.
                    residue = subprocess.run(
                        [sys.executable, ".ai-first/check.py"], cwd=root,
                        text=True, capture_output=True, check=False,
                    )
                    self.assertEqual(residue.returncode, 1)
                    self.assertIn("empty active-work directory: docs/todo-retry", residue.stdout)
                    packet.rmdir()
                self.assertEqual(render_repository(root, FRAMEWORK_ROOT), [])
                completed = subprocess.run(
                    [sys.executable, ".ai-first/check.py"], cwd=root,
                    text=True, capture_output=True, check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


class PublicationCliTests(ConsumerTestCase):
    def test_publication_checker_supports_candidate_stdin(self) -> None:
        checker = FRAMEWORK_ROOT / "scripts" / "check-publication-boundary.py"
        safe = subprocess.run(
            [sys.executable, str(checker), "--stdin", "--label", "working-diff"],
            cwd=FRAMEWORK_ROOT,
            input="Use <home>/project for local examples.\n",
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(safe.returncode, 0, safe.stdout + safe.stderr)

        unsafe = subprocess.run(
            [sys.executable, str(checker), "--stdin", "--label", "working-diff"],
            cwd=FRAMEWORK_ROOT,
            input="/" + "Users" + "/private-person/project\n",
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(unsafe.returncode, 0)
        self.assertIn("local-home-path", unsafe.stderr)


class PathSafetyTests(ConsumerTestCase):
    def test_each_path_must_stay_inside_repository(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        config = root / ".ai-first.toml"
        original = config.read_text(encoding="utf-8")
        tables = tomllib.loads(original)
        outside = Path(temporary.name) / "outside"
        outside.mkdir()
        (root / "linked").symlink_to(outside, target_is_directory=True)

        for section in ("overlay", "output", "checks"):
            for key, value in tables[section].items():
                for path, reason in (
                    ("../file", "must be a safe repository-relative path"),
                    ("linked/file", "must stay inside the repository"),
                ):
                    with self.subTest(section=section, key=key, path=path):
                        config.write_text(
                            original.replace(f'"{value}"', f'"{path}"'),
                            encoding="utf-8",
                        )
                        with self.assertRaises(ConfigError) as raised:
                            load_config(root)
                        self.assertEqual(str(raised.exception), f"{section}.{key} {reason}")

    def test_duplicate_normalized_outputs_are_rejected(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace('".ai-first.lock"', '"./AGENTS.md"'),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ConfigError, "output paths must be distinct"):
            load_config(root)

    def test_output_cannot_overwrite_overlay(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                'agents = "AGENTS.md"',
                'agents = ".ai-first/overlays/agents-project.md"',
            ),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ConfigError, "must not overwrite"):
            build(root, FRAMEWORK_ROOT)

    def test_symlinked_output_cannot_escape_repository(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        outside = Path(temporary.name) / "outside"
        outside.mkdir()
        (root / "generated").symlink_to(outside, target_is_directory=True)
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                'agents = "AGENTS.md"',
                'agents = "generated/AGENTS.md"',
            ),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ConfigError, "inside the repository"):
            build(root, FRAMEWORK_ROOT)


class SourceIdentityTests(ConsumerTestCase):
    def test_commit_source_requires_full_revision(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                'source_kind = "development"',
                'source_kind = "commit"',
            ),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ConfigError, "full lowercase source_revision"):
            build(root, FRAMEWORK_ROOT)

    def test_commit_source_rejects_other_framework_checkout(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                'source_kind = "development"',
                'source_kind = "commit"\n'
                'source_revision = "0000000000000000000000000000000000000000"',
            ),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ConfigError, "does not match source_revision"):
            build(root, FRAMEWORK_ROOT)

    def test_commit_source_records_verified_framework_revision(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        revision = "1" * 40
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                'source_kind = "development"',
                f'source_kind = "commit"\nsource_revision = "{revision}"',
            ),
            encoding="utf-8",
        )

        revision_result = subprocess.CompletedProcess(
            args=["git", "rev-parse", "HEAD"],
            returncode=0,
            stdout=f"{revision}\n",
            stderr="",
        )
        clean_result = subprocess.CompletedProcess(
            args=["git", "status"],
            returncode=0,
            stdout="",
            stderr="",
        )
        with patch(
            "ai_first.render.subprocess.run",
            side_effect=[revision_result, clean_result],
        ):
            lock = json.loads(build(root, FRAMEWORK_ROOT).lock)
        self.assertEqual(lock["framework"]["source_kind"], "commit")
        self.assertEqual(lock["framework"]["source_revision"], revision)
        self.assertEqual(lock["framework"]["source_commit"], revision)

    def test_commit_source_rejects_dirty_framework_checkout(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        revision = "1" * 40
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                'source_kind = "development"',
                f'source_kind = "commit"\nsource_revision = "{revision}"',
            ),
            encoding="utf-8",
        )
        revision_result = subprocess.CompletedProcess(
            args=["git", "rev-parse", "HEAD"],
            returncode=0,
            stdout=f"{revision}\n",
            stderr="",
        )
        dirty_result = subprocess.CompletedProcess(
            args=["git", "status"],
            returncode=0,
            stdout=" M src/ai_first/render.py\n",
            stderr="",
        )
        with patch(
            "ai_first.render.subprocess.run",
            side_effect=[revision_result, dirty_result],
        ):
            with self.assertRaisesRegex(ConfigError, "clean framework checkout"):
                build(root, FRAMEWORK_ROOT)

    def test_release_source_requires_stable_tag_revision(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                'source_kind = "development"',
                'source_kind = "release"\nsource_revision = "main"',
            ),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ConfigError, "stable vMAJOR.MINOR.PATCH"):
            build(root, FRAMEWORK_ROOT)

    def test_release_source_requires_annotated_tag_and_records_commit(self) -> None:
        temporary, root = self.copy_fixture()
        self.addCleanup(temporary.cleanup)
        revision = "2" * 40
        config = root / ".ai-first.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                'source_kind = "development"',
                'source_kind = "release"\nsource_revision = "v1.0.0"',
            ),
            encoding="utf-8",
        )
        annotated = subprocess.CompletedProcess(
            args=["git", "cat-file"],
            returncode=0,
            stdout="tag\n",
            stderr="",
        )
        tagged_commit = subprocess.CompletedProcess(
            args=["git", "rev-parse"],
            returncode=0,
            stdout=f"{revision}\n",
            stderr="",
        )
        head = subprocess.CompletedProcess(
            args=["git", "rev-parse"],
            returncode=0,
            stdout=f"{revision}\n",
            stderr="",
        )
        clean = subprocess.CompletedProcess(
            args=["git", "status"],
            returncode=0,
            stdout="",
            stderr="",
        )
        with patch(
            "ai_first.render.subprocess.run",
            side_effect=[annotated, tagged_commit, head, clean],
        ):
            lock = json.loads(build(root, FRAMEWORK_ROOT).lock)
        self.assertEqual(lock["framework"]["source_kind"], "release")
        self.assertEqual(lock["framework"]["source_revision"], "v1.0.0")
        self.assertEqual(lock["framework"]["source_commit"], revision)

        lightweight = subprocess.CompletedProcess(
            args=["git", "cat-file"],
            returncode=0,
            stdout="commit\n",
            stderr="",
        )
        with patch(
            "ai_first.render.subprocess.run",
            return_value=lightweight,
        ):
            with self.assertRaisesRegex(ConfigError, "annotated Git tag"):
                build(root, FRAMEWORK_ROOT)
