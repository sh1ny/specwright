"""Read modes from shipped routing tables, not from an eval-only file manifest.

Use the entry alone for hard rules, front matter and pins. Read only the
relevant modes for positive procedure assertions; use all_text for rules that
forbid something anywhere in the shipped skill.
"""

import re
from pathlib import Path
from typing import NamedTuple

HARD_RULES_LIMIT = 4096
STORE_REFERENCE = "../specwright-branch/references/planning-repo.md"
MODE = r"(?:\*|[a-z][a-z0-9-]*)"
SELECTOR = re.compile(rf"{MODE}(?:/[a-z][a-z0-9-]*)?")
LINK = re.compile(r"\[[^\]\n]+\]\(([^()\s]+)\)")
LOCAL_REFERENCE = re.compile(r"references/[a-z0-9][a-z0-9._-]*")


class Route(NamedTuple):
    selector: str
    path: Path
    line: int

    def matches(self, mode, conditions, exclude):
        name, _, condition = self.selector.partition("/")
        return name in ("*", mode) and (not condition or (
            condition not in exclude and (conditions is None or condition in conditions)))


def _section(text, name):
    return re.search(rf"(?ms)^## {re.escape(name)}\n(.*?)(?=^## |\Z)", text)


def _columns(line):
    if line.startswith("|") and line.endswith("|"):
        return [col.strip() for col in line[1:-1].split("|")]
    return []


def _reference(entry, target):
    if target == STORE_REFERENCE:
        path = entry.parent.parent / target[3:]
    elif LOCAL_REFERENCE.fullmatch(target):
        path = entry.parent / target
    else:
        return None
    if path.resolve() != path or not path.is_file():
        return None
    return path


class SkillText:
    def __init__(self, entry):
        self.entry = Path(entry).resolve()
        self.text = self.entry.read_text(encoding="utf-8")
        self.routes = tuple(self._routes())

    def _routes(self):
        section = _section(self.text, "Routing")
        if not section:
            raise ValueError(f"{self.entry}: missing Routing table")
        first = self.text.count("\n", 0, section.start(1)) + 1
        lines = [(n, line.strip()) for n, line in enumerate(section[1].splitlines(), first) if line.strip()]
        if (len(lines) < 3 or _columns(lines[0][1]) != ["Mode", "Reference", "When"]
                or not re.fullmatch(r"\|\s*-+\s*\|\s*-+\s*\|\s*-+\s*\|", lines[1][1])):
            raise ValueError(f"{self.entry}:{first}: expected Mode | Reference | When and at least one route")
        seen = set()
        for n, row in lines[2:]:
            cols = _columns(row)
            if len(cols) != 3 or not all(cols):
                raise ValueError(f"{self.entry}:{n}: malformed route: {row}")
            names, link, _ = cols
            match = LINK.fullmatch(link)
            path = _reference(self.entry, match[1]) if match else None
            if path is None:
                raise ValueError(f"{self.entry}:{n}: {names}: invalid or missing reference {link}")
            for selector in map(str.strip, names.split(",")):
                if not SELECTOR.fullmatch(selector):
                    raise ValueError(f"{self.entry}:{n}: invalid selector {selector!r}")
                if (selector, path) in seen:
                    raise ValueError(f"{self.entry}:{n}: duplicate route {selector}: {link}")
                seen.add((selector, path))
                yield Route(selector, path, n)

    def files(self, mode, conditions=(), *, exclude=()):
        """One read per file in routing order. None includes all conditions except exclusions."""
        return tuple(dict.fromkeys((self.entry, *(r.path for r in self.routes if r.matches(mode, conditions, exclude)))))

    def _join(self, paths):
        return "\n".join(self.text if p == self.entry else p.read_text(encoding="utf-8") for p in paths)

    def mode_text(self, mode, *conditions):
        return self._join(self.files(mode, conditions))

    def all_text(self):
        refs = sorted((self.entry.parent / "references").rglob("*"))
        return self._join(dict.fromkeys((self.entry, *(r.path for r in self.routes), *(p for p in refs if p.is_file()))))

    def check_hard_rules(self):
        section = _section(self.text, "Hard rules")
        if not section or not section[1].strip():
            raise ValueError(f"{self.entry}: missing Hard rules block")
        size = len(section[1].encode("utf-8"))
        if size > HARD_RULES_LIMIT:
            raise ValueError(f"{self.entry}: Hard rules has {size} bytes; limit {HARD_RULES_LIMIT}")


def mode_text(entry, mode, *conditions):
    return SkillText(entry).mode_text(mode, *conditions)


def modes_text(entry, *activations):
    """Read the union of named mode views for assertions crossing a handoff."""
    skill = SkillText(entry)
    paths = dict.fromkeys(path for mode, *conditions in activations for path in skill.files(mode, conditions))
    return skill._join(paths)


def all_text(entry):
    return SkillText(entry).all_text()


def unrouted(skills):
    seen, shipped = set(), set()
    for skill in skills:
        seen.update(r.path for r in skill.routes)
        shipped.update(p for p in (skill.entry.parent / "references").rglob("*") if p.is_file())
    return sorted(shipped - seen)


def check_commit_routes(skill):
    for route in skill.routes:
        if route.path.name in ("group.md", "reconcile.md") and route.matches("apply", (), ()):
            raise ValueError(f"{skill.entry}:{route.line}: {route.selector} loads references/{route.path.name} in ordinary apply")


def check_budget(skill, mode, limit, *, exclude=()):
    sizes = {p: len((skill.text if p == skill.entry else p.read_text(encoding="utf-8")).encode("utf-8"))
             for p in skill.files(mode, None, exclude=exclude)}
    total = sum(sizes.values())
    if total > limit:
        counts = ", ".join(f"{p.name}: {n}" for p, n in sizes.items())
        raise ValueError(f"{skill.entry}: {mode} activation has {total} bytes; limit {limit}: {counts}")
    return sizes
