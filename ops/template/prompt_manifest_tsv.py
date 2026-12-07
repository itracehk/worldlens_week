"""分類標記 TSV（快訊／週報門牌匯出共用）。"""
from __future__ import annotations


def manifest_classification_tsv(parts: list[dict]) -> str:
    header = "id\tfile\tlabel\tlifecycle\tphase\tcommand\tdeprecated"
    rows: list[str] = [header]
    for p in parts:
        rows.append(
            "\t".join(
                [
                    str(p.get("id") or ""),
                    str(p.get("file") or ""),
                    str(p.get("label") or ""),
                    str(p.get("lifecycle") or ""),
                    str(p.get("phase") or ""),
                    str(p.get("command") or ""),
                    "1" if p.get("deprecated") else "",
                ]
            )
        )
    return "\n".join(rows) + "\n"