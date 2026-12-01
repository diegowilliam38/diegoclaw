"""Read active skills and personas from `.agents/skills/*/SKILL.md`."""
from dataclasses import dataclass
from pathlib import Path
from django.conf import settings


@dataclass
class SkillInfo:
    slug: str
    name: str
    description: str
    body: str


def _parse_frontmatter(content: str, fallback_slug: str) -> tuple[str, str, str]:
    name = fallback_slug
    description = ''
    body = content

    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) == 3:
            raw_meta, body = parts[1], parts[2].strip()
            for line in raw_meta.splitlines():
                if ':' in line:
                    key, val = line.split(':', 1)
                    key = key.strip().lower()
                    val = val.strip().strip('"').strip("'")
                    if key == 'name' and val:
                        name = val
                    elif key == 'description' and val:
                        description = val
    return name, description, body


def list_skills() -> list[SkillInfo]:
    skills_dir: Path = settings.DIEGOCLAW_ROOT / '.agents' / 'skills'
    if not skills_dir.exists():
        return []

    skills: list[SkillInfo] = []
    for entry in sorted(skills_dir.iterdir()):
        skill_file = entry / 'SKILL.md'
        if entry.is_dir() and skill_file.exists():
            content = skill_file.read_text(encoding='utf-8', errors='replace')
            name, desc, body = _parse_frontmatter(content, entry.name)
            skills.append(SkillInfo(slug=entry.name, name=name, description=desc, body=body))
    return skills


def get_skill_prompt(skill_slug: str) -> str:
    for skill in list_skills():
        if skill.slug == skill_slug or skill.name == skill_slug:
            return skill.body
    return ''
