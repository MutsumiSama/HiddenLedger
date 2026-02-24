from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QFont, QPainter
from PySide6.QtPrintSupport import QPrinter

from app.services.stats_service import MonthlyStats


def _format_amount(cents: int) -> str:
    return f"{cents / 100:.2f}"


def build_family_summary_text(stats: MonthlyStats) -> str:
    if stats.top_expense:
        categories = "/".join([item[0] for item in stats.top_expense])
    else:
        categories = "暂无主要支出"
    balance_text = _format_amount(stats.balance_cents)
    return (
        "本月家庭收入主要来自工资/其他收入，"
        f"支出主要集中在{categories}等方面。"
        f"家庭整体保持{balance_text}元结余。"
    )


def export_monthly_summary_pdf(
    stats: MonthlyStats,
    output_dir: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"ledger_{stats.year:04d}_{stats.month:02d}_summary.pdf"
    output_path = output_dir / filename

    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setOutputFileName(str(output_path))
    printer.setPageMargins(20, 20, 20, 20, QPrinter.Millimeter)

    painter = QPainter(printer)
    try:
        title_font = QFont("Microsoft YaHei", 18, QFont.Bold)
        body_font = QFont("Microsoft YaHei", 12)

        y = 80
        painter.setFont(title_font)
        painter.drawText(80, y, "家庭月度收支摘要")

        painter.setFont(body_font)
        y += 60
        painter.drawText(80, y, f"月份：{stats.year:04d}-{stats.month:02d}")
        y += 40
        painter.drawText(80, y, f"收入：{_format_amount(stats.income_cents)} 元")
        y += 30
        painter.drawText(80, y, f"支出：{_format_amount(stats.expense_cents)} 元")
        y += 30
        painter.drawText(80, y, f"结余：{_format_amount(stats.balance_cents)} 元")

        y += 50
        painter.drawText(80, y, "Top3 支出类别：")
        y += 30
        if stats.top_expense:
            for category, amount_cents, ratio in stats.top_expense:
                painter.drawText(
                    100,
                    y,
                    f"- {category}: {_format_amount(amount_cents)} 元 ({ratio * 100:.1f}%)",
                )
                y += 26
        else:
            painter.drawText(100, y, "- 暂无支出")
            y += 26

        y += 40
        summary = build_family_summary_text(stats)
        painter.drawText(80, y, summary)
    finally:
        painter.end()

    return output_path

