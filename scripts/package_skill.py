"""Validate, package and install the portable skill. Requires PyYAML."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import uuid
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
NAME = "getting-along-with-ta"
# Explicit publication list: unexpected files fail closed, including private data.
FILES = (
    "SKILL.md", "DISCLAIMER.md", "agents/openai.yaml", "assets/personal-preferences.template.md",
    "references/scene-recognition.md", "references/partner.md", "references/family.md",
    "references/friend-colleague.md", "references/boss-client.md", "references/hostile.md",
)
COMPATIBLE_ARCHIVE = NAME + ".compatible.zip"
IMPORT_ARCHIVE = NAME + ".import.zip"
ARTIFACTS = (NAME + ".zip", COMPATIBLE_ARCHIVE, IMPORT_ARCHIVE, NAME + ".prompt.md", "manifest.json")
IMPORTER_FIELDS = ("version", "display_name", "display_name_en", "description_zh", "description_en", "author")
AUTHORS = "南旭燊、南嘉燚"
EXAMPLES_ZH = (
    "帮我把这段催促加班的消息改写成既拒绝又不伤和气的回复",
    "和家人因作息与开销起了争执，帮我理清分歧并准备一段开口的话",
    "客户反复改需求还催进度，帮我列出边界和下一步沟通要点",
)
EXAMPLES_EN = (
    "Rewrite this late-night overtime request into a polite but firm decline",
    "I argued with my family about household habits; help me sort out what each side cares about and draft a calm opener",
    "A client keeps changing scope and pushing deadlines; help me set boundaries and list the next steps",
)


class UniqueSafeLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently changing metadata."""


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str) or key in result:
            raise ValueError("YAML keys must be unique strings")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueSafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def load_mapping(text, label):
    try:
        value = yaml.load(text, Loader=UniqueSafeLoader)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must contain a YAML mapping")
    return value


def parse_entry(entry):
    match = re.match(r"\A---\n(.*?)\n---[ \t]*\n(.*)\Z", entry, re.DOTALL)
    if not match:
        raise ValueError("Missing or incomplete YAML frontmatter")
    metadata = load_mapping(match.group(1), "SKILL.md")
    if metadata.get("name") != NAME:
        raise ValueError("Skill name must match the package name")
    description = metadata.get("description")
    if not isinstance(description, str) or not description.strip() or len(description) > 1024:
        raise ValueError("Description must be a nonempty string of at most 1024 characters")
    if not match.group(2).strip():
        raise ValueError("Skill body is empty")
    extra = metadata.get("metadata", {})
    if not isinstance(extra, dict) or any(not isinstance(v, str) for v in extra.values()):
        raise ValueError("Metadata values must be strings")
    return metadata, match.group(2)


def inline_links(text):
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda match: match.group(1), text)


def validate_compatible_entry(entry):
    metadata, body = parse_entry(entry)
    for key in IMPORTER_FIELDS:
        if not isinstance(metadata.get(key), str) or not metadata[key].strip():
            raise ValueError(f"Importer requires a nonempty top-level string: {key}")
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?", metadata["version"]):
        raise ValueError("Importer version must be a semantic version string")
    if metadata["version"] != metadata.get("metadata", {}).get("version"):
        raise ValueError("Top-level and standard metadata versions differ")
    if metadata["description_zh"] != metadata["description"]:
        raise ValueError("Chinese and standard descriptions differ")
    return metadata, body


def compatible_entry(package):
    metadata, body = parse_entry((package / "SKILL.md").read_text(encoding="utf-8"))
    ui = load_mapping((package / "agents/openai.yaml").read_text(encoding="utf-8"), "agents/openai.yaml")
    metadata.update({
        "version": metadata.get("metadata", {}).get("version"),
        "display_name": ui.get("interface", {}).get("display_name"),
        "display_name_en": "Getting Along with Ta",
        "description_zh": metadata["description"],
        "description_en": "Help users navigate relationships with partners, family, friends, colleagues, managers, or clients; draft replies, express needs, set boundaries, and assess conflicts with safety first.",
        "author": AUTHORS,
        "examples_zh": list(EXAMPLES_ZH),
        "examples_en": list(EXAMPLES_EN),
    })
    entry = "---\n" + yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False, width=1000) + "---\n" + body
    validate_compatible_entry(entry)
    return entry.encode("utf-8")


def publish_directory(staging, destination):
    """Commit a prepared directory; restore the previous release on rename failure."""
    backup = destination.with_name(destination.name + ".backup-" + uuid.uuid4().hex)
    had_previous = destination.exists()
    if had_previous:
        os.replace(destination, backup)
    try:
        os.replace(staging, destination)
    except OSError:
        if had_previous:
            # If restoration fails, retain the backup for recovery rather than deleting it.
            os.replace(backup, destination)
        raise
    if had_previous:
        shutil.rmtree(backup)


def validate(package):
    package = Path(package).resolve()
    actual = set()
    for path in package.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Symlinks are not allowed in release: {path}")
        if path.is_file():
            actual.add(path.relative_to(package).as_posix())
    if actual != set(FILES):
        raise ValueError(f"Publication files mismatch: missing={set(FILES)-actual}, unexpected={actual-set(FILES)}")
    entry = (package / "SKILL.md").read_text(encoding="utf-8")
    parse_entry(entry)
    ui = load_mapping((package / "agents/openai.yaml").read_text(encoding="utf-8"), "agents/openai.yaml")
    interface = ui.get("interface")
    if not isinstance(interface, dict) or any(not isinstance(v, str) for v in interface.values()):
        raise ValueError("Interface metadata must contain strings")
    policy = ui.get("policy", {})
    if not isinstance(policy, dict) or type(policy.get("allow_implicit_invocation", True)) is not bool:
        raise ValueError("Invocation policy must be boolean")
    template = (package / "assets/personal-preferences.template.md").read_text(encoding="utf-8")
    expected_template = "# 个人偏好层\n\n只记录用户明确确认过的偏好。空白表示尚未确认，不得根据一次对话猜测填写。\n"
    for field in ("说话风格", "强硬程度", "底线", "不喜欢的表达", "修复或退出倾向", "常用沟通渠道", "复盘方式"):
        expected_template += f"\n## {field}\n\n- 用户已确认：\n"
    if template.strip() != expected_template.strip():
        raise ValueError("Preference template must stay blank; user data cannot be published")
    for relative in FILES:
        path = package / relative
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            raise ValueError(f"Empty publication file: {relative}")
        if any(old in text for old in ("muse.", "/opt/muse/", "getting_along_with_", "relationship_scene_recognition")):
            raise ValueError(f"Legacy dependency in {relative}")
        for link in re.findall(r"\]\(([^)]+)\)", text):
            if "://" in link or link.startswith("#"):
                continue
            target = (path.parent / link.split("#")[0]).resolve()
            if package not in target.parents or not target.is_file():
                raise ValueError(f"Missing or escaping reference: {relative}: {link}")
    return package


def write_release(package, output):
    adapted_entry = compatible_entry(package)
    archive = output / (NAME + ".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
        for relative in FILES:
            zipped.write(package / relative, NAME + "/" + relative)
    compatible = output / COMPATIBLE_ARCHIVE
    compatible_files = {}
    with zipfile.ZipFile(compatible, "w", zipfile.ZIP_DEFLATED) as zipped:
        for relative in FILES:
            data = adapted_entry if relative == "SKILL.md" else (package / relative).read_bytes()
            zipped.writestr(NAME + "/" + relative, data)
            compatible_files[relative] = hashlib.sha256(data).hexdigest()
    # Some importers only inspect SKILL.md directly at the archive/repository root.
    root_import = output / IMPORT_ARCHIVE
    with zipfile.ZipFile(root_import, "w", zipfile.ZIP_DEFLATED) as zipped:
        for relative in FILES:
            data = adapted_entry if relative == "SKILL.md" else (package / relative).read_bytes()
            zipped.writestr(relative, data)
    # Expand every local link so a file-less host never needs missing references.
    sections = ["# 如何与 Ta 相处：完整文本接入版\n\n将本文件作为完整指令提供给可容纳其长度的宿主。主入口和全部场景参考已内嵌，读取配套文件的步骤视为完成；按当前问题选用所需场景，不要求文件工具。规则随主入口生效。模板不是实际偏好；默认仅本次会话使用信息。\n"]
    metadata, entry = parse_entry((package / "SKILL.md").read_text(encoding="utf-8"))
    sections.append(inline_links(entry))
    for relative in FILES:
        if relative == "DISCLAIMER.md" or relative.startswith("references/") or relative.startswith("assets/"):
            text = (package / relative).read_text(encoding="utf-8")
            sections.append(inline_links(text))
    prompt = output / (NAME + ".prompt.md")
    prompt.write_text("\n\n".join(sections), encoding="utf-8")
    manifest = {
        "skill": NAME, "format_version": 1, "skill_version": metadata.get("metadata", {}).get("version"),
        "files": {p: hashlib.sha256((package / p).read_bytes()).hexdigest() for p in FILES},
        "artifacts": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (archive, compatible, root_import, prompt)},
        "variants": {
            "compatible": {"archive": COMPATIBLE_ARCHIVE, "files": compatible_files, "required_frontmatter": list(IMPORTER_FIELDS)},
            "root_import": {"archive": IMPORT_ARCHIVE, "layout": "root", "files": compatible_files, "required_frontmatter": list(IMPORTER_FIELDS)},
        },
        "behavioral_evaluation": "not_run",
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def build(package, output):
    package = validate(package)
    output = Path(output).absolute()
    if output.is_symlink() or any(p.is_symlink() for p in output.parents):
        raise ValueError("Output path may not traverse symlinks")
    output = output.resolve()
    if output == package or package in output.parents or output in package.parents:
        raise ValueError("Build output must not overlap the skill package")
    if output.exists() and (not output.is_dir() or any(p.name not in ARTIFACTS or not p.is_file() or p.is_symlink() for p in output.iterdir())):
        raise ValueError("Output directory contains unrelated files; choose a dedicated release directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=output.name + ".staging-", dir=output.parent))
    try:
        manifest = write_release(package, staging)
        publish_directory(staging, output)
        return manifest
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def install(package, project, host):
    package = validate(package)
    project = Path(project).resolve()
    destination = project / {"codex": ".agents/skills", "claude-code": ".claude/skills"}[host] / NAME
    # Refuse an existing different installation; do not delete or merge user files.
    if destination.is_symlink() or any(p.is_symlink() for p in destination.parents):
        raise ValueError("Installation path may not traverse symlinks")
    if destination.exists():
        validate(destination)
        if any((destination / p).read_bytes() != (package / p).read_bytes() for p in FILES):
            raise ValueError("Existing installation differs; back it up and choose a clean destination")
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=NAME + ".staging-", dir=destination.parent))
    try:
        shutil.copytree(package, staging, dirs_exist_ok=True)
        validate(staging)
        if destination.exists():
            raise ValueError("Installation destination appeared during copying; retry after checking it")
        os.rename(staging, destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "build", "install"))
    parser.add_argument("--package", type=Path, default=ROOT / "skills" / NAME)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--project", type=Path, default=ROOT)
    parser.add_argument("--host", choices=("codex", "claude-code"), default="codex")
    args = parser.parse_args()
    try:
        if args.action == "build":
            build(args.package, args.output)
            print(f"Built release: {args.output}")
        elif args.action == "install":
            print(f"Installed: {install(args.package, args.project, args.host)}")
        else:
            print(f"Valid package: {validate(args.package)}")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
