"""Exercise source cleanup against live snapshots, using local Git remotes."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import publish_pages_snapshot as pages


RUNTIME = {
    "static/cam_metadata.json": "live CAM",
    "static/rap_pwat.png": "live RAP",
    "static/leg_pwat.png": "live legend",
    "static/hrrr_tle_manifest.json": "live HRRR",
    "static/rrfs_tle_manifest.json": "live RRFS",
    "static/hrrr_rrfs_tle_manifest.json": "live blend",
    "static/nwm_metadata.json": "live NWM",
    "static/glm_manifest.json": "live GLM",
    "static/lightningcast_manifest.json": "live LightningCast",
    "static/mrms_crest_unitq_max24h.png": "live FLASH",
    "static/mrms_ffd_max24h_metadata.json": "live FFD",
    "static/ffd_contours.txt": "live contours",
    "wpc_data.geojson": "live WPC",
}
KEEP = {
    "index.html": "dashboard",
    "app.js": "browser code",
    "style.css": "browser style",
    ".nojekyll": "",
    "robots.txt": "User-agent: *",
    "review/vendor/us-states.json": "state border fallback",
    "tools/rfc_ffg_display.js": "RFC FFG browser helper",
    "static/nldas3_static_metadata.json": "soil geography",
    "static/nrcs_hsg.png": "hydrologic soils",
    "static/nlcd_impervious.png": "impervious surface",
    "static/future_runtime_product.json": "future browser input",
}
EXCLUDE = {
    "tools/helper.py": "source tool",
    "tools/nested/fixture.json": "test fixture",
    "docs/lineage.md": "provenance",
    "review/archive/map.png": "review image",
    "review/vendor/leaflet-1.9.4.js": "offline review dependency",
    "fetch_wpc.py": "source generator",
    "README.md": "source documentation",
    "requirements.txt": "source dependencies",
    "cam_spc_members.json": "source configuration",
    ".gitignore": "source ignore rules",
    "static/mrms_rala/mrms_rala_manifest.json": "retired radar",
    "static/nldas_rsm_metadata.json": "retired NLDAS-2",
    "__pycache__/fetch_wpc.cpython-311.pyc": "compiled Python",
    ".cache/model/forecast.npz": "local numeric cache",
    "tools/__pycache__/helper.pyc": "compiled helper",
    "run.log": "local output",
}


def write(root, files):
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)


def init_repo(root):
    pages.git(root, "init", "-q")
    pages.git(root, "config", "user.name", "Snapshot Test")
    pages.git(root, "config", "user.email", "snapshot-test@example.invalid")


def commit(root, message):
    pages.git(root, "add", "-A")
    pages.git(root, "commit", "-qm", message)
    return pages.git(root, "rev-parse", "HEAD").stdout.strip()


class PagesSnapshotTests(unittest.TestCase):
    def test_actual_dashboard_dependencies_are_deployable(self):
        root = Path(__file__).resolve().parents[1]
        required = pages.browser_dependencies((root / "index.html").read_text())
        self.assertIn("tools/rfc_ffg_display.js", required)
        self.assertIn("app.js", required)
        self.assertIn("style.css", required)
        for path in required:
            self.assertTrue((root / path).is_file(), path)
            self.assertTrue(pages.is_pages_deployable(path), path)
        pages.validate_browser_dependencies(root)

    def test_missing_browser_dependency_stops_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, {"index.html": '<script src="tools/rfc_ffg_display.js?v=h5-v1"></script>'})
            with self.assertRaisesRegex(ValueError, "tools/rfc_ffg_display.js"):
                pages.validate_browser_dependencies(root)
            write(root, {"tools/rfc_ffg_display.js": "RFC display helper"})
            pages.prune_deployment_files(root)
            pages.validate_browser_dependencies(root)

    def test_source_deletions_preserve_live_owned_products(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, live = Path(tmp) / "source", Path(tmp) / "live"
            source.mkdir(); live.mkdir(); init_repo(source)
            write(source, {**KEEP, **EXCLUDE, **dict.fromkeys(RUNTIME, "frozen bootstrap")})
            before = commit(source, "old source")
            for name in RUNTIME:
                (source / name).unlink()
            (source / "static/nldas_rsm_metadata.json").unlink()
            (source / "app.js").write_text("updated browser code")
            after = commit(source, "remove obsolete source snapshots")
            write(live, {**KEEP, **EXCLUDE, **RUNTIME})
            changes = pages.changed_paths(source, before, after)
            self.assertFalse(set(changes) & set(RUNTIME))
            pages.overlay_specs(source, live, changes)
            pages.prune_deployment_files(live)
            for name, content in RUNTIME.items():
                self.assertEqual((live / name).read_text(), content, name)
            self.assertEqual((live / "app.js").read_text(), "updated browser code")
            for name in EXCLUDE:
                self.assertFalse((live / name).exists(), name)

    def test_recursive_pruning_retains_browser_and_static_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, {**KEEP, **EXCLUDE, **RUNTIME})
            removed, byte_count = pages.prune_deployment_files(root)
            self.assertEqual(set(removed), set(EXCLUDE))
            self.assertEqual(byte_count, sum(len(v.encode()) for v in EXCLUDE.values()))
            for name, content in {**KEEP, **RUNTIME}.items():
                self.assertEqual((root / name).read_text(), content, name)
            self.assertEqual(pages.prune_deployment_files(root), ([], 0))

    def test_full_source_refresh_preserves_fresher_live_products(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, live = Path(tmp) / "source", Path(tmp) / "live"
            source.mkdir(); live.mkdir()
            write(source, {**KEEP, "static/cam_metadata.json": "older source copy"})
            write(live, {**RUNTIME, "old_browser.js": "obsolete browser file",
                         "static/new_live_product.png": "future generated product"})
            pages.copy_full_source(source, live, preserve_runtime=True)
            for name, content in RUNTIME.items():
                self.assertEqual((live / name).read_text(), content, name)
            self.assertFalse((live / "old_browser.js").exists())
            self.assertEqual((live / "static/new_live_product.png").read_text(), "future generated product")
            self.assertEqual((source / "static/cam_metadata.json").read_text(), "older source copy")

    def test_empty_remote_does_not_invent_runtime_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, live = Path(tmp) / "source", Path(tmp) / "live"
            source.mkdir(); live.mkdir(); write(source, KEEP)
            pages.copy_full_source(source, live, preserve_runtime=True)
            self.assertFalse((live / "wpc_data.geojson").exists())
            self.assertTrue((live / "index.html").exists())

    def test_publication_prunes_every_overlay_and_retains_root_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, remote = Path(tmp) / "source", Path(tmp) / "remote.git"
            source.mkdir(); init_repo(source)
            subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
            pages.git(source, "remote", "add", "origin", str(remote))
            write(source, {**KEEP, **EXCLUDE, **RUNTIME})
            with patch.object(pages, "authenticated_remote", return_value=str(remote)):
                first = pages.publish(source, "pages-live", [], "initial site", True)
                for name in RUNTIME:
                    (source / name).unlink()
                second = pages.publish(source, "pages-live", [], "source refresh", True)
                self.assertEqual(first, second)
                # A future workflow attempting to republish a retired file
                # cannot reintroduce it into the served snapshot.
                third = pages.publish(source, "pages-live", ["static/nldas_rsm_metadata.json"], "retired output", False)
                self.assertEqual(first, third)
                names = pages.git(remote, "ls-tree", "-r", "--name-only", first).stdout.splitlines()
                self.assertEqual(set(names), set(KEEP) | set(RUNTIME))
                self.assertEqual(len(pages.git(remote, "rev-list", "--parents", "-n", "1", first).stdout.split()), 1)
                # The shared helper also publishes operational data branches;
                # Pages-specific exclusions must not apply there.
                other = pages.publish(source, "surface-data", ["tools/nested/fixture.json"], "data package", False)
                self.assertEqual(pages.git(remote, "show", f"{other}:tools/nested/fixture.json").stdout, "test fixture")


if __name__ == "__main__":
    unittest.main(verbosity=2)
