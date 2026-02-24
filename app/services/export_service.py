from __future__ import annotations

from html import escape
from pathlib import Path

from PySide6.QtCore import QMarginsF, QSizeF
from PySide6.QtGui import QFont, QPageLayout, QTextDocument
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


def _build_html(stats: MonthlyStats) -> str:
    top_lines = []
    if stats.top_expense:
        for category, amount_cents, ratio in stats.top_expense:
            line = (
                f"{escape(category)}: {_format_amount(amount_cents)} 元"
                f" ({ratio * 100:.1f}%)"
            )
            top_lines.append(f"<li>{escape(line)}</li>")
    else:
        top_lines.append("<li>暂无支出</li>")

    summary = build_family_summary_text(stats)

    top_items_html = "\n".join(top_lines)
    month_text = f"{stats.year:04d}-{stats.month:02d}"
    income_text = _format_amount(stats.income_cents)
    expense_text = _format_amount(stats.expense_cents)
    balance_text = _format_amount(stats.balance_cents)

    return f"""
    <html>
      <head>
        <style>
          body {{ font-family: 'Microsoft YaHei'; font-size: 12pt; }}
          h1 {{ font-size: 18pt; margin-bottom: 12pt; }}
          .block {{ margin-bottom: 10pt; }}
          ul {{ margin: 4pt 0 10pt 16pt; }}
        </style>
      </head>
      <body>
        <h1>家庭月度收支摘要</h1>
        <div class="block">月份：{month_text}</div>
        <div class="block">收入：{income_text} 元</div>
        <div class="block">支出：{expense_text} 元</div>
        <div class="block">结余：{balance_text} 元</div>
        <div class="block">Top3 支出类别：</div>
        <ul>
          {top_items_html}
        </ul>
        <div class="block">{escape(summary)}</div>
      </body>
    </html>
    """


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
    printer.setPageMargins(QMarginsF(20, 20, 20, 20), QPageLayout.Millimeter)

    doc = QTextDocument()
    doc.setDefaultFont(QFont("Microsoft YaHei", 12))
    doc.setHtml(_build_html(stats))

    page_rect = printer.pageRect(QPrinter.Point)
    doc.setPageSize(QSizeF(page_rect.width(), page_rect.height()))
    doc.print_(printer)

    return output_path

