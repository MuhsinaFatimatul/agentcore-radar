from __future__ import annotations
import logging
import re
from ..models import Item, Category

log = logging.getLogger(__name__)

BREAKING_PATTERNS = [
    r"(?i)breaking\s*change",
    r"(?i)deprecat",
    r"(?i)removed?\s+(command|parameter|api|function|method)",
    r"(?i)renamed?\s+(command|parameter|api|function|method|to\s)",
    r"(?i)replaced?\s+(by|with)",
    r"(?i)migration\s+(required|guide|path)",
    r"(?i)incompatible",
    r"(?i)no\s+longer\s+support",
    r"(?i)end\s+of\s+(life|support)",
    r"(?i)\bEOL\b",
    r"(?i)yanked",
]


def detect_lab_impact(items: list[Item], lab_config: dict) -> list[Item]:
    lab_packages = set()
    for pkg in lab_config.get("packages", {}):
        lab_packages.add(pkg.lower())
    for pkg in lab_config.get("npm_packages", {}):
        lab_packages.add(pkg.lower())

    lab_commands = [cmd.lower() for cmd in lab_config.get("cli_commands", [])]
    lab_apis = [api.lower() for api in lab_config.get("api_names", [])]
    lab_capabilities = [cap.lower() for cap in lab_config.get("capabilities_used", [])]

    pkg_versions = {}
    for pkg, info in lab_config.get("packages", {}).items():
        if isinstance(info, dict):
            pkg_versions[pkg.lower()] = info.get("current_version", "")
    for pkg, info in lab_config.get("npm_packages", {}).items():
        if isinstance(info, dict):
            pkg_versions[pkg.lower()] = info.get("current_version", "")

    impacted = []
    for item in items:
        text = f"{item.title} {item.raw_excerpt}".lower()
        reasons = []

        for pattern in BREAKING_PATTERNS:
            if re.search(pattern, text):
                for pkg in lab_packages:
                    if pkg.replace("-", " ") in text or pkg in text:
                        reasons.append(f"Potential breaking change in {pkg}")
                        break
                if not reasons:
                    for cmd in lab_commands:
                        if cmd in text:
                            reasons.append(f"Affects lab command: {cmd}")
                            break
                if not reasons:
                    for api in lab_apis:
                        if api.lower() in text:
                            reasons.append(f"Affects lab API: {api}")
                            break
                break

        if item.source.startswith("pypi:") or item.source.startswith("npm:"):
            pkg_name = item.source.split(":", 1)[1].lower()
            if pkg_name in lab_packages:
                if "[DEPRECATED]" in item.title or "[YANKED]" in item.title:
                    reasons.append(f"Package {pkg_name} deprecated or yanked")
                elif pkg_name in pkg_versions:
                    for tag in item.tags:
                        if tag and tag[0].isdigit():
                            new_ver = tag
                            old_ver = pkg_versions[pkg_name]
                            if _is_major_bump(old_ver, new_ver):
                                reasons.append(f"Major version bump: {pkg_name} {old_ver} → {new_ver}")
                            elif _is_minor_bump(old_ver, new_ver):
                                reasons.append(f"Minor version bump: {pkg_name} {old_ver} → {new_ver}")
                            break

        if reasons:
            item.is_lab_impact = True
            item.lab_impact_detail = "; ".join(reasons)
            item.category = Category.LAB_IMPACT
            item.importance = 5
            impacted.append(item)

    log.info("[lab_impact] Detected %d lab-impact items", len(impacted))
    return impacted


def _is_major_bump(old: str, new: str) -> bool:
    try:
        old_parts = [int(x) for x in old.split(".")[:2]]
        new_parts = [int(x) for x in new.split(".")[:2]]
        return new_parts[0] > old_parts[0]
    except (ValueError, IndexError):
        return False


def _is_minor_bump(old: str, new: str) -> bool:
    try:
        old_parts = [int(x) for x in old.split(".")[:3]]
        new_parts = [int(x) for x in new.split(".")[:3]]
        if new_parts[0] == old_parts[0] and len(new_parts) > 1 and len(old_parts) > 1:
            return new_parts[1] > old_parts[1]
        return False
    except (ValueError, IndexError):
        return False
