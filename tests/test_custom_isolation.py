"""Each Custom build owns its directory, containers and state; others are never removed."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
TESTS = ROOT / "tests"
for entry in (str(SCRIPTS), str(TESTS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import build_challenge as bc  # noqa: E402
import compose_app  # noqa: E402
import composed_generate  # noqa: E402
import plan_app  # noqa: E402
from test_factory_modes import shop_spec, write_agent  # noqa: E402
from test_run_lab import RunLabTest, _make_exec  # noqa: E402


class ConsecutiveCustomBuildTests(unittest.TestCase):
    def test_consecutive_builds_get_separate_directories_names_and_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, textwrap.dedent(f"""
                import json, sys
                from pathlib import Path
                (Path(sys.argv[1]) / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """))
            deployed: list[Path] = []
            images: list[str] = []

            def fake_image(lab, image):
                images.append(image)
                return 0.1

            def fake_deploy(lab, tunnel, protocol="auto", **_auth):
                deployed.append(Path(lab))
                return 0

            with mock.patch.object(composed_generate, "build_image", side_effect=fake_image), \
                    mock.patch.object(composed_generate, "functional_check", return_value=(True, "PASS")), \
                    mock.patch.object(composed_generate, "deploy_lab", side_effect=fake_deploy):
                for _ in range(3):
                    rc = bc.main([
                        "--workdir", str(workdir), "--mode", "composed",
                        "--requirement", "Sell bicycle parts and keep rider orders private.",
                        "--agent-cmd", command, "--deploy",
                    ])
                    self.assertEqual(rc, 0)

            self.assertEqual(len({lab.name for lab in deployed}), 3)
            self.assertEqual(len(set(images)), 3)
            for lab in deployed:
                self.assertTrue((lab / "Dockerfile").is_file(), lab)
                record = json.loads((lab / "artifacts" / "generation.json").read_text(encoding="utf-8"))
                self.assertEqual(record["lab"], str(lab))

    def test_functional_check_removes_only_the_container_and_image_it_created(self) -> None:
        calls: list[list[str]] = []

        def fake_run(cmd, **_kw):
            calls.append(list(cmd))
            return subprocess.CompletedProcess(cmd, 0, "", "")

        with mock.patch.object(composed_generate.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(composed_generate, "_wait"), \
                mock.patch.object(composed_generate, "_playwright_python", return_value="python3"):
            composed_generate.functional_check(Path("lab"), Path("spec"), "vwf-composed-x1", Path("out"))
        self.assertEqual(calls[0][:2], ["docker", "run"], "nothing may be removed before our container exists")
        self.assertIn(["docker", "rm", "-f", "vwf-composed-x1"], calls)
        self.assertIn(["docker", "rmi", "-f", "vwf-composed-x1"], calls)


class ComposedImageTests(unittest.TestCase):
    def test_composed_dockerfile_does_not_select_slots_it_does_not_have(self) -> None:
        # select-variant.js rejects an empty slot directory, which fails the image build.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = shop_spec()
            plan_app.write_presentation(spec, root / "presentation")
            spec["presentation"] = str(root / "presentation")
            spec_path = root / "spec.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            lab = compose_app.compose(spec_path, root / "lab")
            slot_files = list((lab / "src").glob("slots/*.js"))
            dockerfile = (lab / "Dockerfile").read_text(encoding="utf-8")
            self.assertTrue(slot_files or "select-variant" not in dockerfile, dockerfile)


class ResourceOwnershipTests(RunLabTest):
    """run-lab.sh replaces only containers that belong to the same lab directory."""

    def _lab(self, tmp: Path, *, existing: str, compose: bool = False):
        bin_dir, docker_log = self._setup_mock_bin(tmp)
        _make_exec(
            bin_dir / "docker",
            "#!/usr/bin/env bash\n"
            f'printf "ARGS:%s\\n" "$*" >> "{docker_log}"\n'
            f'if [ "$1" = ps ]; then printf "%s" "{existing}"; fi\n'
            "exit 0\n",
        )
        lab = tmp / "mylab"
        lab.mkdir()
        (lab / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
        if compose:
            (lab / "compose.yaml").write_text("services: {}\n", encoding="utf-8")
        return bin_dir, docker_log, lab

    def _go(self, lab: Path, bin_dir: Path):
        return self._run([str(lab), "--port", "45140"], path_override=str(bin_dir))

    def assert_refused(self, res, docker_log: Path) -> None:
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("refusing to replace", res.stderr)
        self.assertNotIn("== run-lab ==", res.stdout)
        log = docker_log.read_text(encoding="utf-8")
        for verb in ("ARGS:rm ", "ARGS:run ", "ARGS:build ", "ARGS:compose "):
            self.assertNotIn(verb, log)

    def test_container_of_another_lab_is_not_removed(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            bin_dir, log, lab = self._lab(Path(d), existing="/somewhere/else|mylab")
            self.assert_refused(self._go(lab, bin_dir), log)

    def test_unrelated_unlabelled_container_is_not_removed(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            bin_dir, log, lab = self._lab(Path(d), existing="|")
            self.assert_refused(self._go(lab, bin_dir), log)

    def test_compose_project_of_another_lab_is_not_taken_over(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            bin_dir, log, lab = self._lab(Path(d), existing="/somewhere/else", compose=True)
            self.assert_refused(self._go(lab, bin_dir), log)

    def test_redeploying_the_same_lab_replaces_its_own_container(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d).resolve()
            bin_dir, log, lab = self._lab(tmp, existing=f"{tmp / 'mylab'}|mylab")
            res = self._go(lab, bin_dir)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn(f"--label vwf.lab-dir={lab}", log.read_text(encoding="utf-8"))

    def test_compose_runs_from_the_physical_lab_directory(self) -> None:
        # Compose records its working directory; ownership compares it with the physical path.
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d).resolve()
            bin_dir, log, lab = self._lab(tmp, existing="", compose=True)
            _make_exec(
                bin_dir / "docker",
                "#!/usr/bin/env bash\n"
                f'[ "$1" = compose ] && printf "PWD:%s\\n" "$PWD" >> "{log}"\n'
                "exit 0\n",
            )
            (tmp / "link").symlink_to(lab)
            res = self._go(tmp / "link", bin_dir)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn(f"PWD:{lab}\n", log.read_text(encoding="utf-8"))

    def test_container_from_the_previous_release_is_replaced_when_state_matches(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d).resolve()
            bin_dir, _log, lab = self._lab(tmp, existing="|mylab")
            self.state_dir.mkdir(parents=True)
            (self.state_dir / "mylab.json").write_text(
                json.dumps({"name": "mylab", "lab_dir": str(lab)}), encoding="utf-8")
            res = self._go(lab, bin_dir)
            self.assertEqual(res.returncode, 0, res.stderr)


# Do not collect the imported base class's tests a second time.
for _name in [n for n in vars(RunLabTest) if n.startswith("test_")]:
    setattr(ResourceOwnershipTests, _name, None)
del RunLabTest


if __name__ == "__main__":
    unittest.main()
