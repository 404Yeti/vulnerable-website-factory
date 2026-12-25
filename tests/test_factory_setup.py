"""Tests for the agent-connection wizard (scripts/factory_setup.py)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import factory_setup as fs  # noqa: E402


class ProviderTableTest(unittest.TestCase):
    def test_order_matches_providers(self) -> None:
        self.assertEqual(set(fs.ORDER), set(fs.PROVIDERS))

    def test_every_provider_has_required_fields(self) -> None:
        for pid, p in fs.PROVIDERS.items():
            for key in ("label", "bin", "install", "login", "login_note", "template", "docs"):
                self.assertIn(key, p, f"{pid} missing {key}")
            self.assertTrue(p["label"])

    def test_known_providers_have_a_default_command(self) -> None:
        for pid in ("claude", "codex", "cursor", "gemini"):
            cmd = fs.render_command(pid)
            self.assertIn("{prompt_file}", cmd, f"{pid} template should use the prompt file")

    def test_custom_has_no_default_command(self) -> None:
        self.assertEqual(fs.render_command("custom"), "")

    def test_unknown_provider_raises(self) -> None:
        with self.assertRaises(ValueError):
            fs.render_command("nope")
        with self.assertRaises(ValueError):
            fs.compose_env("nope", "x")

    def test_install_provider_custom_is_noop(self) -> None:
        # 'custom' has no install command; install_provider must not run anything and just
        # report the (absent) binary state.
        self.assertFalse(fs.install_provider("custom"))


class EnvFileTest(unittest.TestCase):
    def test_write_then_read_roundtrip(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "agent.env"
            cmd = 'codex exec --full-auto "$(cat {prompt_file})"'
            fs.write_agent_env(fs.compose_env("codex", cmd), path)
            got = fs.read_agent_env(path)
            self.assertEqual(got["FACTORY_AGENT_PROVIDER"], "codex")
            self.assertEqual(got["FACTORY_AGENT_CMD"], cmd)

    def test_read_missing_file_is_empty(self) -> None:
        self.assertEqual(fs.read_agent_env(Path("/no/such/agent.env")), {})

    def test_load_does_not_override_existing(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "agent.env"
            fs.write_agent_env({"FACTORY_AGENT_CMD": "saved-cmd"}, path)
            env = {"FACTORY_AGENT_CMD": "explicit-cmd"}
            applied = fs.load_agent_env(path, env)
            self.assertEqual(env["FACTORY_AGENT_CMD"], "explicit-cmd")
            self.assertNotIn("FACTORY_AGENT_CMD", applied)

    def test_load_applies_when_absent(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "agent.env"
            fs.write_agent_env({"FACTORY_AGENT_CMD": "saved-cmd"}, path)
            env: dict[str, str] = {}
            applied = fs.load_agent_env(path, env)
            self.assertEqual(env["FACTORY_AGENT_CMD"], "saved-cmd")
            self.assertEqual(applied["FACTORY_AGENT_CMD"], "saved-cmd")


class MainTest(unittest.TestCase):
    def _redirect(self, d: str) -> Path:
        path = Path(d) / ".factory" / "agent.env"
        fs.ENV_FILE = path
        return path

    def test_provider_no_login_writes_env(self) -> None:
        import tempfile
        saved = fs.ENV_FILE
        try:
            with tempfile.TemporaryDirectory() as d:
                path = self._redirect(d)
                rc = fs.main(["--provider", "codex", "--no-login"])
                self.assertEqual(rc, 0)
                got = fs.read_agent_env(path)
                self.assertEqual(got["FACTORY_AGENT_PROVIDER"], "codex")
                self.assertEqual(got["FACTORY_AGENT_CMD"], fs.render_command("codex"))
        finally:
            fs.ENV_FILE = saved

    def test_custom_command_override(self) -> None:
        import tempfile
        saved = fs.ENV_FILE
        try:
            with tempfile.TemporaryDirectory() as d:
                path = self._redirect(d)
                rc = fs.main(["--provider", "custom", "--no-login", "--command", "my-agent {slug}"])
                self.assertEqual(rc, 0)
                self.assertEqual(fs.read_agent_env(path)["FACTORY_AGENT_CMD"], "my-agent {slug}")
        finally:
            fs.ENV_FILE = saved

    def test_status_runs(self) -> None:
        import tempfile
        saved = fs.ENV_FILE
        try:
            with tempfile.TemporaryDirectory() as d:
                self._redirect(d)
                self.assertEqual(fs.main(["--status"]), 0)
        finally:
            fs.ENV_FILE = saved


if __name__ == "__main__":
    unittest.main()
