"""Release and installation invariants; these do not evaluate model responses."""
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package_skill", ROOT / "scripts/package_skill.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.package = self.root / module.NAME
        shutil.copytree(ROOT / "skills" / module.NAME, self.package)

    def test_archive_exactly_matches_public_files(self):
        manifest = module.build(self.package, self.root / "out")
        with zipfile.ZipFile(self.root / "out" / (module.NAME + ".zip")) as archive:
            self.assertEqual(set(archive.namelist()), {module.NAME + "/" + p for p in module.FILES})
            for relative in module.FILES:
                self.assertEqual(archive.read(module.NAME + "/" + relative), (self.package / relative).read_bytes())
        self.assertEqual(manifest["behavioral_evaluation"], "not_run")

    def test_disclaimer_is_identical_in_all_distribution_forms(self):
        expected = (self.package / "DISCLAIMER.md").read_bytes()
        self.assertEqual(expected, (ROOT / "DISCLAIMER.md").read_bytes())
        output = self.root / "out"
        module.build(self.package, output)
        for filename in (module.NAME + ".zip", module.COMPATIBLE_ARCHIVE):
            with zipfile.ZipFile(output / filename) as archive:
                self.assertEqual(archive.read(module.NAME + "/DISCLAIMER.md"), expected)
        prompt = (output / (module.NAME + ".prompt.md")).read_text(encoding="utf-8")
        self.assertIn(expected.decode("utf-8").strip(), prompt)

    def test_missing_disclaimer_prevents_publication(self):
        (self.package / "DISCLAIMER.md").unlink()
        with self.assertRaises(ValueError):
            module.build(self.package, self.root / "out")
        self.assertFalse((self.root / "out").exists())

    def test_private_file_cannot_enter_release(self):
        (self.package / "personal-preferences.md").write_text("private sentinel", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unexpected"):
            module.build(self.package, self.root / "out")
        self.assertFalse((self.root / "out").exists())

    def test_compatible_archive_has_required_root_fields_and_unchanged_body(self):
        output = self.root / "out"
        manifest = module.build(self.package, output)
        with zipfile.ZipFile(output / module.COMPATIBLE_ARCHIVE) as archive:
            self.assertEqual(set(archive.namelist()), {module.NAME + "/" + p for p in module.FILES})
            entry = archive.read(module.NAME + "/SKILL.md").decode("utf-8")
            # Parse directly as the reported importer would, without our validator.
            fields = module.yaml.safe_load(entry.split("---\n", 2)[1])
            for key in ("version", "display_name", "display_name_en", "description_zh", "description_en"):
                self.assertIsInstance(fields[key], str)
                self.assertTrue(fields[key].strip())
            expected_version = module.parse_entry((self.package / "SKILL.md").read_text(encoding="utf-8"))[0]["metadata"]["version"]
            self.assertEqual(fields["version"], expected_version)
            self.assertEqual(fields["display_name"], "如何与 Ta 相处")
            original_body = (self.package / "SKILL.md").read_text(encoding="utf-8").partition("\n---\n")[2]
            self.assertEqual(entry.partition("\n---\n")[2], original_body)
            for relative in module.FILES:
                data = archive.read(module.NAME + "/" + relative)
                self.assertEqual(hashlib.sha256(data).hexdigest(), manifest["variants"]["compatible"]["files"][relative])
                if relative != "SKILL.md":
                    self.assertEqual(data, (self.package / relative).read_bytes())

    def test_root_import_can_be_read_without_a_wrapper_directory(self):
        output = self.root / "out"
        manifest = module.build(self.package, output)
        with zipfile.ZipFile(output / module.IMPORT_ARCHIVE) as archive:
            self.assertEqual(set(archive.namelist()), set(module.FILES))
            metadata = module.yaml.safe_load(archive.read("SKILL.md").decode("utf-8").split("---\n", 2)[1])
            for key in ("version", "display_name", "display_name_en", "description_zh", "description_en"):
                self.assertIsInstance(metadata[key], str)
                self.assertTrue(metadata[key].strip())
            for relative, digest in manifest["variants"]["root_import"]["files"].items():
                self.assertEqual(hashlib.sha256(archive.read(relative)).hexdigest(), digest)
            with zipfile.ZipFile(output / module.COMPATIBLE_ARCHIVE) as wrapped:
                for relative in module.FILES:
                    self.assertEqual(archive.read(relative), wrapped.read(module.NAME + "/" + relative))
            self.assertEqual(archive.read("DISCLAIMER.md"), (ROOT / "DISCLAIMER.md").read_bytes())

    def test_root_import_relative_links_resolve_after_extraction(self):
        output = self.root / "out"
        module.build(self.package, output)
        extracted = self.root / "extracted"
        with zipfile.ZipFile(output / module.IMPORT_ARCHIVE) as archive:
            archive.extractall(extracted)
        module.validate(extracted)
        module.validate_compatible_entry((extracted / "SKILL.md").read_text(encoding="utf-8"))

    def test_each_missing_importer_field_is_rejected(self):
        original, body = module.parse_entry(module.compatible_entry(self.package).decode("utf-8"))
        for key in module.IMPORTER_FIELDS:
            with self.subTest(key=key):
                fields = dict(original)
                del fields[key]
                entry = "---\n" + module.yaml.safe_dump(fields, allow_unicode=True) + "---\n" + body
                with self.assertRaisesRegex(ValueError, key):
                    module.validate_compatible_entry(entry)

    def test_invalid_importer_values_are_rejected(self):
        original, body = module.parse_entry(module.compatible_entry(self.package).decode("utf-8"))
        for key, value in (("version", 1), ("version", "bad"), ("version", "9.0.0"), ("display_name", " "), ("description_en", []), ("description_zh", "different")):
            with self.subTest(key=key, value=value):
                fields = dict(original)
                fields[key] = value
                entry = "---\n" + module.yaml.safe_dump(fields, allow_unicode=True) + "---\n" + body
                with self.assertRaises(ValueError):
                    module.validate_compatible_entry(entry)

    def test_standard_entry_does_not_acquire_importer_specific_fields(self):
        output = self.root / "out"
        module.build(self.package, output)
        with zipfile.ZipFile(output / (module.NAME + ".zip")) as archive:
            entry = archive.read(module.NAME + "/SKILL.md").decode("utf-8")
            metadata, body = module.parse_entry(entry)
            self.assertFalse(set(module.IMPORTER_FIELDS) & set(metadata))
            self.assertEqual(entry.encode("utf-8"), (self.package / "SKILL.md").read_bytes())

    def test_broken_reference_is_rejected(self):
        (self.package / "references/partner.md").unlink()
        with self.assertRaises(ValueError):
            module.validate(self.package)

    def test_filled_preference_template_is_rejected(self):
        path = self.package / "assets/personal-preferences.template.md"
        path.write_text(path.read_text(encoding="utf-8").replace("- 用户已确认：", "- 用户已确认：private sentinel", 1), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "must stay blank"):
            module.build(self.package, self.root / "out")

    def test_reference_cannot_escape_package(self):
        path = self.package / "SKILL.md"
        with path.open("a", encoding="utf-8") as stream:
            stream.write("\n[external](../../secret.md)\n")
        with self.assertRaisesRegex(ValueError, "escaping"):
            module.validate(self.package)

    def test_legacy_dependencies_are_rejected(self):
        with (self.package / "references/family.md").open("a", encoding="utf-8") as stream:
            stream.write("\nmuse.skill_search\n")
        with self.assertRaisesRegex(ValueError, "Legacy"):
            module.validate(self.package)

    def test_complete_prompt_contains_all_modules(self):
        # Place distinct content at multiple positions, not just a module heading.
        for relative in module.FILES:
            if relative.startswith("references/"):
                path = self.package / relative
                lines = path.read_text(encoding="utf-8").splitlines()
                lines.insert(1, f"Beginning sentinel: {relative}")
                lines.insert(len(lines) // 2, f"Middle sentinel: {relative}")
                lines.append(f"End sentinel: {relative}")
                path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        module.build(self.package, self.root / "out")
        prompt = (self.root / "out" / (module.NAME + ".prompt.md")).read_text(encoding="utf-8")
        for relative in module.FILES:
            if relative == "agents/openai.yaml":
                continue
            source = (self.package / relative).read_text(encoding="utf-8")
            if relative == "SKILL.md":
                source = source.partition("\n---\n")[2]
            for line in source.splitlines():
                if line.strip() and "](" not in line:
                    self.assertIn(line, prompt, f"Lost content from {relative}")
        self.assertNotIn("](references/", prompt)
        self.assertIn("默认不持久保存", prompt)

    def test_missing_frontmatter_terminator_is_rejected_before_publishing(self):
        path = self.package / "SKILL.md"
        path.write_text(path.read_text(encoding="utf-8").replace("\n---\n", "\n", 1), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "frontmatter"):
            module.build(self.package, self.root / "out")
        self.assertFalse((self.root / "out").exists())

    def test_invalid_yaml_and_metadata_types_are_rejected(self):
        path = self.package / "SKILL.md"
        original = path.read_text(encoding="utf-8")
        current_version = module.parse_entry(original)[0]["metadata"]["version"]
        variants = (
            original.replace("metadata:\n", "metadata: [\n"),
            original.replace("metadata:\n", "name: other\nmetadata:\n"),
            original.replace("description: ", "description: \nignored: ", 1),
            original.replace('version: "' + current_version + '"', 'version: 12'),
        )
        for variant in variants:
            with self.subTest(variant=variant[:80]):
                path.write_text(variant, encoding="utf-8")
                with self.assertRaises(ValueError):
                    module.validate(self.package)

    def test_valid_yaml_order_and_quoted_values_are_supported(self):
        path = self.package / "SKILL.md"
        body = path.read_text(encoding="utf-8").partition("\n---\n")[2]
        path.write_text('---\ndescription: "Test: quoted description"\nname: "getting-along-with-ta"\nmetadata:\n  version: "0.1.0"\n---\n' + body, encoding="utf-8")
        module.validate(self.package)
        module.build(self.package, self.root / "out")

    def test_invalid_ui_yaml_and_policy_are_rejected(self):
        path = self.package / "agents/openai.yaml"
        original = path.read_text(encoding="utf-8")
        for variant in ("interface: [", original.replace("true", '"true"')):
            path.write_text(variant, encoding="utf-8")
            with self.assertRaises(ValueError):
                module.validate(self.package)

    def test_manifest_hashes_match_actual_artifacts(self):
        output = self.root / "out"
        module.build(self.package, output)
        manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        for name, digest in manifest["artifacts"].items():
            self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), digest)
        for name, digest in manifest["files"].items():
            self.assertEqual(hashlib.sha256((self.package / name).read_bytes()).hexdigest(), digest)

    def test_failed_build_retains_previous_release(self):
        output = self.root / "out"
        module.build(self.package, output)
        before = {p.name: p.read_bytes() for p in output.iterdir()}
        def fail_writing(package, staging):
            (staging / "partial.zip").write_bytes(b"partial")
            raise OSError("simulated disk error")
        with mock.patch.object(module, "write_release", side_effect=fail_writing):
            with self.assertRaises(OSError):
                module.build(self.package, output)
        self.assertEqual(before, {p.name: p.read_bytes() for p in output.iterdir()})
        self.assertFalse(list(self.root.glob("out.staging-*")))

    def test_failed_commit_restores_previous_release(self):
        output = self.root / "out"
        module.build(self.package, output)
        before = {p.name: p.read_bytes() for p in output.iterdir()}
        replace = os.replace
        def fail_new_commit(source, destination):
            if ".staging-" in Path(source).name and Path(destination).name == output.name:
                raise OSError("simulated rename error")
            return replace(source, destination)
        with mock.patch.object(module.os, "replace", side_effect=fail_new_commit):
            with self.assertRaises(OSError):
                module.build(self.package, output)
        self.assertEqual(before, {p.name: p.read_bytes() for p in output.iterdir()})

    def test_build_does_not_replace_unrelated_directory(self):
        output = self.root / "out"
        output.mkdir()
        (output / "notes.txt").write_text("keep", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unrelated"):
            module.build(self.package, output)
        self.assertEqual((output / "notes.txt").read_text(encoding="utf-8"), "keep")

    def test_failed_install_does_not_leave_partial_skill(self):
        project = self.root / "project"
        def fail_copy(source, destination, **kwargs):
            (destination / "SKILL.md").write_text("partial", encoding="utf-8")
            raise OSError("simulated copy error")
        with mock.patch.object(module.shutil, "copytree", side_effect=fail_copy):
            with self.assertRaises(OSError):
                module.install(self.package, project, "codex")
        self.assertFalse((project / ".agents/skills" / module.NAME).exists())
        self.assertFalse(list((project / ".agents/skills").glob("*.staging-*")))

    def test_install_is_idempotent_for_each_adapter(self):
        for host in ("codex", "claude-code"):
            destination = module.install(self.package, self.root / "project", host)
            self.assertEqual(destination, module.install(self.package, self.root / "project", host))
            self.assertEqual((destination / "SKILL.md").read_bytes(), (self.package / "SKILL.md").read_bytes())

    def test_existing_modified_installation_is_not_overwritten(self):
        destination = module.install(self.package, self.root / "project", "codex")
        path = destination / "references/family.md"
        path.write_text("local edit", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "differs"):
            module.install(self.package, self.root / "project", "codex")
        self.assertEqual(path.read_text(encoding="utf-8"), "local edit")


if __name__ == "__main__":
    unittest.main()
