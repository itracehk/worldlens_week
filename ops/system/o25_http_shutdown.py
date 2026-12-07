#!/usr/bin/env python3
"""O25 本機 HTTP 全停（reports-http + o25-exec）。"""
from __future__ import annotations


def stop_all_o25_http() -> dict[str, bool]:
    from o25_local_exec import stop_o25_exec  # noqa: WPS433
    from reports_local_http import stop_reports_http  # noqa: WPS433

    reports = stop_reports_http()
    o25 = stop_o25_exec()
    return {"reports_http": reports, "o25_exec": o25}