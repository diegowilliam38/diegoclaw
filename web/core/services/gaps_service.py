"""Parse `knowledge/GAPS.md` for pending and resolved knowledge gaps."""
from dataclasses import dataclass
from pathlib import Path
from django.conf import settings


@dataclass
class GapEntry:
    date: str
    topic: str
    severity: str
    suggested_resource: str
    context: str


def load_gaps() -> list[GapEntry]:
    gaps_path: Path = settings.DIEGOCLAW_ROOT / 'knowledge' / 'GAPS.md'
    if not gaps_path.exists():
        return []

    gaps: list[GapEntry] = []
    in_pending = False
    for raw_line in gaps_path.read_text(encoding='utf-8', errors='replace').splitlines():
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
        # Skip header and markdown separator rows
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
