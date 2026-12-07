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
            lines = raw_meta.splitlines()
            i = 0
            while i < len(lines):
                line = lines[i]
                if ':' in line and not line.startswith((' ', '\t')):
                    key, val = line.split(':', 1)
                    key = key.strip().lower()
                    val = val.strip().strip('"').strip("'")
                    if key == 'name' and val:
                        name = val
                    elif key == 'description':
                        if val in {'>', '|', '>-', '|-'}:
                            block_lines: list[str] = []
                            i += 1
                            while i < len(lines) and (lines[i].startswith((' ', '\t')) or not lines[i].strip()):
                                if lines[i].strip():
                                    block_lines.append(lines[i].strip())
                                i += 1
                            description = ' '.join(block_lines)
                            continue
                        elif val:
                            description = val
                i += 1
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
