"""Unit tests for scripts/verify_release.py and scripts/hil_smoke.py."""

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from rubberotter.simulator import VirtualRubberOtter

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_script(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


verify_release = _load_script("verify_release", "scripts/verify_release.py")
hil_smoke = _load_script("hil_smoke", "scripts/hil_smoke.py")
check_version_sync = _load_script("check_version_sync", "scripts/check_version_sync.py")
generate_release_manifest = _load_script("generate_release_manifest", "scripts/generate_release_manifest.py")


class TestReleaseAndHilScripts(unittest.TestCase):
    def test_verify_checksums_valid_and_tampered_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            hex_file = base / "firmware-pro_micro_hid.hex"
            hex_file.write_bytes(b":00000001FF\n")
            digest = hashlib.sha256(hex_file.read_bytes()).hexdigest()

            chk = base / "SHA256SUMS-firmware.txt"
            chk.write_text(f"{digest}  firmware-pro_micro_hid.hex\n", encoding="utf-8")
            self.assertEqual(verify_release.verify_checksums(chk, base), [])

            # Tampered artifact
            hex_file.write_bytes(b":00000001AA\n")
            errs = verify_release.verify_checksums(chk, base)
            self.assertEqual(len(errs), 1)
            self.assertIn("Checksum mismatch", errs[0])

            # Missing artifact
            hex_file.unlink()
            errs = verify_release.verify_checksums(chk, base)
            self.assertEqual(len(errs), 1)
            self.assertIn("Missing artifact", errs[0])

            # Malformed line & empty file
            chk.write_text("malformed_only_one_token\n", encoding="utf-8")
            self.assertIn("Malformed", verify_release.verify_checksums(chk, base)[0])
            chk.write_text("# comment only\n\n", encoding="utf-8")
            self.assertIn("No checksum entries", verify_release.verify_checksums(chk, base)[0])

    def test_hil_smoke_suite_pass_and_misbehaving_device_fail(self):
        report = hil_smoke.run_hil_suite(VirtualRubberOtter(safe_mode_default=True))
        self.assertTrue(report["passed"])
        self.assertEqual(len(report["checks"]), 5)

        # Misbehaving device that allows HID while passive must fail HIL check
        class UnsafeDevice:
            connection_type = "mock"
            connection_target = "mock://unsafe"

            def connect(self):
                pass

            def disconnect(self):
                pass

            def send(self, cmd):
                return {"success": True, "code": 0}

        bad_report = hil_smoke.run_hil_suite(UnsafeDevice())
        self.assertFalse(bad_report["passed"])
        failed_names = [c["name"] for c in bad_report["checks"] if not c["passed"]]
        self.assertIn("passive_blocks_hid", failed_names)

    def test_hil_smoke_require_physical_confirm_mode(self):
        hardened = VirtualRubberOtter(safe_mode_default=True, require_physical_confirm=True)
        report = hil_smoke.run_hil_suite(hardened, require_physical_confirm=True)
        self.assertTrue(report["passed"])
        self.assertEqual(len(report["checks"]), 5)

        soft_dev = VirtualRubberOtter(safe_mode_default=True, require_physical_confirm=False)
        bad_report = hil_smoke.run_hil_suite(soft_dev, require_physical_confirm=True)
        self.assertFalse(bad_report["passed"])
        failed_names = [c["name"] for c in bad_report["checks"] if not c["passed"]]
        self.assertIn("software_arm_blocked", failed_names)

    def test_check_version_sync_passes(self):
        self.assertEqual(check_version_sync.check_version_sync(REPO_ROOT), [])

    def test_release_docs_are_configured_for_automatic_version_updates(self):
        config = json.loads((REPO_ROOT / "release-please-config.json").read_text(encoding="utf-8"))
        extra_files = config["packages"]["."]["extra-files"]
        generic_paths = {
            entry["path"] for entry in extra_files if entry.get("type") == "generic"
        }
        self.assertIn("SECURITY.md", generic_paths)
        self.assertIn("docs/ecosystem-compatibility.md", generic_paths)

    def test_generate_release_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp)
            (assets / "firmware-pro_micro_hid.hex").write_bytes(b":00000001FF\n")
            (assets / "SHA256SUMS-firmware.txt").write_text("abc  firmware-pro_micro_hid.hex\n", encoding="utf-8")
            (assets / "SHA256SUMS-firmware.txt.sigstore.json").write_text("{}", encoding="utf-8")
            (assets / "rubberotter-sbom.spdx.json").write_text("{}", encoding="utf-8")
            manifest = generate_release_manifest.build_release_manifest(
                repo_root=REPO_ROOT, assets_dir=assets, tag_name="rubber-otter-v1.6.0"
            )
            self.assertEqual(manifest["schema_version"], 1)
            self.assertEqual(manifest["supply_chain"]["firmware_hex_count"], 1)
            self.assertTrue(manifest["supply_chain"]["has_cosign_bundle"])
            self.assertTrue(manifest["supply_chain"]["has_spdx_sbom"])
            self.assertEqual(len(manifest["artifacts"]), 4)

    def test_github_actions_pinned_to_full_commit_sha(self):
        import re

        wf_dir = REPO_ROOT / ".github" / "workflows"
        sha_re = re.compile(r"uses:\s+[^@\s]+@[0-9a-f]{40}\b")
        for wf in sorted(wf_dir.glob("*.yml")):
            for lineno, line in enumerate(wf.read_text(encoding="utf-8").splitlines(), start=1):
                if "uses:" in line and not line.lstrip().startswith("#"):
                    self.assertRegex(
                        line,
                        sha_re,
                        f"Unpinned GitHub Action in {wf.name}:{lineno}: {line.strip()}",
                    )


if __name__ == "__main__":
    unittest.main()
