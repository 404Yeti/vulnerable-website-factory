"""Deployment policy: public tunnels require authorization and a known, non-local class."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import build_challenge as bc  # noqa: E402
import deploy_policy  # noqa: E402
import factory_web as fw  # noqa: E402

TAXONOMY = json.loads((ROOT / "coverage" / "taxonomy.json").read_text(encoding="utf-8"))

AUTH = {
    "owner": "lab owner",
    "authorization_ref": "owner-approved internet benchmark",
    "ttl_seconds": 7200,
    "access_gate": "none_short_ttl",
}


class DeployPolicyTests(unittest.TestCase):
    def test_missing_unknown_and_local_only_classes_cannot_open_a_tunnel(self) -> None:
        for vuln_class in (None, "", "V99", "V05", "V07", "V09"):
            errors = deploy_policy.public_tunnel_errors(TAXONOMY, vuln_class, **AUTH)
            self.assertTrue(errors, vuln_class)

    def test_local_only_override_does_not_publish_restricted_classes(self) -> None:
        errors = deploy_policy.public_tunnel_errors(
            TAXONOMY, "V05", allow_public_local_only=True, **AUTH
        )
        self.assertTrue(any("local" in error for error in errors))

    def test_missing_or_invalid_authorization_fails_closed(self) -> None:
        cases = [
            {**AUTH, "owner": ""},
            {**AUTH, "authorization_ref": ""},
            {**AUTH, "ttl_seconds": None},
            {**AUTH, "ttl_seconds": 30},
            {**AUTH, "access_gate": None},
            {**AUTH, "access_gate": "not_applicable"},
            {**AUTH, "access_gate": "cookie_entry"},
            {**AUTH, "ttl_seconds": 21601},
        ]
        for case in cases:
            errors = deploy_policy.public_tunnel_errors(TAXONOMY, "V04", **case)
            self.assertTrue(errors, case)

    def test_authorized_low_impact_class_may_open_a_tunnel(self) -> None:
        self.assertEqual(deploy_policy.public_tunnel_errors(TAXONOMY, "V04", **AUTH), [])

    def test_standard_deploy_stays_local_without_internet_authorization(self) -> None:
        calls: list[bool] = []

        def fake_deploy(lab_dir: Path, tunnel: bool, protocol: str = "auto", **_auth) -> int:
            calls.append(tunnel)
            return 0

        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            registry = Path(tmp) / "registry.json"
            registry.write_text(json.dumps({"labs": []}) + "\n", encoding="utf-8")
            with (
                mock.patch.object(bc, "docker_available", return_value=True),
                mock.patch.object(bc, "verify", return_value=(True, "PASS")),
                mock.patch.object(bc, "deploy", side_effect=fake_deploy),
            ):
                rc = bc.main([
                    "--workdir", str(workdir), "--registry", str(registry),
                    "--class", "V04", "--industry", "insurance", "--difficulty", "easy",
                    "--agent-cmd", "true", "--deploy",
                ])
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [False])

    def test_unauthorized_internet_deploy_is_rejected_before_deploy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            registry = Path(tmp) / "registry.json"
            registry.write_text(json.dumps({"labs": []}) + "\n", encoding="utf-8")
            with (
                mock.patch.object(bc, "docker_available", return_value=True),
                mock.patch.object(bc, "verify", return_value=(True, "PASS")),
                mock.patch.object(bc, "deploy") as deploy,
            ):
                rc = bc.main([
                    "--workdir", str(workdir), "--registry", str(registry),
                    "--class", "V04", "--industry", "insurance", "--difficulty", "easy",
                    "--agent-cmd", "true", "--deploy", "--internet-lab",
                ])
        self.assertEqual(rc, 2)
        deploy.assert_not_called()

    def test_authorized_internet_deploy_opens_a_tunnel_for_a_known_class(self) -> None:
        calls: list[bool] = []

        def fake_deploy(lab_dir: Path, tunnel: bool, protocol: str = "auto", **_auth) -> int:
            calls.append(tunnel)
            return 0

        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            registry = Path(tmp) / "registry.json"
            registry.write_text(json.dumps({"labs": []}) + "\n", encoding="utf-8")
            with (
                mock.patch.object(bc, "docker_available", return_value=True),
                mock.patch.object(bc, "verify", return_value=(True, "PASS")),
                mock.patch.object(bc, "deploy", side_effect=fake_deploy),
            ):
                rc = bc.main([
                    "--workdir", str(workdir), "--registry", str(registry),
                    "--class", "V04", "--industry", "insurance", "--difficulty", "easy",
                    "--agent-cmd", "true", "--deploy", "--internet-lab",
                    "--owner", AUTH["owner"],
                    "--authorization-ref", AUTH["authorization_ref"],
                    "--ttl-seconds", str(AUTH["ttl_seconds"]),
                    "--access-gate", AUTH["access_gate"],
                ])
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [True])

    def test_no_tunnel_keeps_an_internet_lab_request_local(self) -> None:
        calls: list[bool] = []

        def fake_deploy(lab_dir: Path, tunnel: bool, protocol: str = "auto", **_auth) -> int:
            calls.append(tunnel)
            return 0

        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            registry = Path(tmp) / "registry.json"
            registry.write_text(json.dumps({"labs": []}) + "\n", encoding="utf-8")
            with (
                mock.patch.object(bc, "docker_available", return_value=True),
                mock.patch.object(bc, "verify", return_value=(True, "PASS")),
                mock.patch.object(bc, "deploy", side_effect=fake_deploy),
            ):
                rc = bc.main([
                    "--workdir", str(workdir), "--registry", str(registry),
                    "--class", "V04", "--industry", "insurance", "--difficulty", "easy",
                    "--agent-cmd", "true", "--deploy", "--internet-lab", "--no-tunnel",
                    "--owner", AUTH["owner"],
                    "--authorization-ref", AUTH["authorization_ref"],
                    "--ttl-seconds", str(AUTH["ttl_seconds"]),
                    "--access-gate", AUTH["access_gate"],
                ])
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [False])

    def test_failed_validation_does_not_deploy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            registry = Path(tmp) / "registry.json"
            registry.write_text(json.dumps({"labs": []}) + "\n", encoding="utf-8")
            with (
                mock.patch.object(bc, "docker_available", return_value=True),
                mock.patch.object(bc, "verify", return_value=(False, "FAIL")),
                mock.patch.object(bc, "deploy") as deploy,
            ):
                rc = bc.main([
                    "--workdir", str(workdir), "--registry", str(registry),
                    "--class", "V04", "--industry", "insurance", "--difficulty", "easy",
                    "--agent-cmd", "true", "--deploy", "--internet-lab",
                    "--owner", AUTH["owner"],
                    "--authorization-ref", AUTH["authorization_ref"],
                    "--ttl-seconds", str(AUTH["ttl_seconds"]),
                    "--access-gate", AUTH["access_gate"],
                ])
        self.assertNotEqual(rc, 0)
        deploy.assert_not_called()

    def test_run_lab_rejects_a_tunnel_without_authorization(self) -> None:
        script = ROOT / "scripts" / "run-lab.sh"
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "lab"
            lab.mkdir()
            (lab / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
            res = __import__("subprocess").run(
                ["bash", str(script), str(lab), "--tunnel"],
                capture_output=True,
                text=True,
            )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("public tunnel", res.stderr)

    def test_console_deploy_does_not_request_a_public_tunnel(self) -> None:
        previous = os.environ.get("FACTORY_AGENT_CMD")
        os.environ["FACTORY_AGENT_CMD"] = "my-agent --file {prompt_file}"
        try:
            cmd = fw.build_cmd({
                "mode": "custom",
                "requirement": "Sell bicycle parts and keep rider orders private.",
            })
        finally:
            if previous is None:
                os.environ.pop("FACTORY_AGENT_CMD", None)
            else:
                os.environ["FACTORY_AGENT_CMD"] = previous
        self.assertIn("--deploy", cmd)
        self.assertNotIn("--internet-lab", cmd)


if __name__ == "__main__":
    unittest.main()
