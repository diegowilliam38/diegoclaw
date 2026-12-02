"""Parse and resolve knowledge gaps in `knowledge/GAPS.md`."""
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from django.conf import settings


@dataclass
class GapEntry:
    date: str
    topic: str
    severity: str
    suggested_resource: str
    context: str


def _default_gaps_path() -> Path:
    return settings.DIEGOCLAW_ROOT / 'knowledge' / 'GAPS.md'


def load_gaps(gaps_path: Path | None = None) -> list[GapEntry]:
    path = gaps_path or _default_gaps_path()
    if not path.exists():
        return []

    gaps: list[GapEntry] = []
    in_pending = False
    for raw_line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        line = raw_line.strip()
        if line.startswith('## Gaps Pendentes'):
            in_pending = True
            continue
        if in_pending and line.startswith('## '):
            break
        if not in_pending or not line.startswith('|'):
            continue

        cols = [c.strip() for c in line.strip('|').split('|')]
        if len(cols) < 4:
            continue
        if cols[0].lower() == 'data' or set(cols[0]) <= {'-'}:
            continue
        gaps.append(
            GapEntry(
                date=cols[0],
                topic=cols[1],
                severity=cols[2],
                suggested_resource=cols[3],
                context=cols[4] if len(cols) > 4 else '',
            )
        )
    return gaps


def resolve_gap(topic: str, book_name: str, gaps_path: Path | None = None) -> bool:
    """Move a pending gap row to `## Gaps Resolvidos (obras adicionadas)`."""
    path = gaps_path or _default_gaps_path()
    if not path.exists():
        return False

    lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
    target_topic = topic.strip().lower()
    new_lines: list[str] = []
    removed = False
    in_pending = False

    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith('## Gaps Pendentes'):
            in_pending = True
        elif in_pending and stripped.startswith('## '):
            in_pending = False

        if in_pending and stripped.startswith('|'):
            cols = [c.strip() for c in stripped.strip('|').split('|')]
            if len(cols) >= 2 and cols[1].strip().lower() == target_topic:
                removed = True
                continue
        new_lines.append(raw)

    if not removed:
        return False

    resolved_row = f'| {date.today().isoformat()} | {topic.strip()} | {book_name.strip() or "Obra adicionada via Web"} |'
    final_lines: list[str] = []
    inserted = False
    in_resolved = False
    for line in new_lines:
        final_lines.append(line)
        if line.strip().startswith('## Gaps Resolvidos'):
            in_resolved = True
        elif in_resolved and not inserted and line.strip().startswith('|---'):
            final_lines.append(resolved_row)
            inserted = True

    if not inserted:
        final_lines.append(resolved_row)

    path.write_text('\n'.join(final_lines) + '\n', encoding='utf-8')
    return True
