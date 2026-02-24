from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path

from PySide6.QtCore import QMarginsF, QSizeF
from PySide6.QtGui import QFont, QPageLayout, QTextDocument
from PySide6.QtPrintSupport import QPrinter

from app.models.transaction import Transaction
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


def _build_summary_html(stats: MonthlyStats) -> str:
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

    top_items_html = "\n".join(top_lines)
    rows_html = "\n".join(rows)
    if not rows_html:
        rows_html = '<tr><td colspan="5" style="text-align:center;">本月暂无记录</td></tr>'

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


def _resolve_unique_path(output_dir: Path, filename: str) -> Path:
    candidate = output_dir / filename
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    index = 2
    while True:
        alt = output_dir / f"{stem}_{index}{suffix}"
        if not alt.exists():
            return alt
        index += 1


def export_monthly_summary_pdf(
    stats: MonthlyStats,
    output_dir: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"ledger_{stats.year:04d}_{stats.month:02d}_summary.pdf"
    output_path = _resolve_unique_path(output_dir, filename)

    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setOutputFileName(str(output_path))
    printer.setPageMargins(QMarginsF(20, 20, 20, 20), QPageLayout.Millimeter)

    doc = QTextDocument()
    doc.setDefaultFont(QFont("Microsoft YaHei", 12))
    doc.setHtml(_build_summary_html(stats))

    page_rect = printer.pageRect(QPrinter.Point)
    doc.setPageSize(QSizeF(page_rect.width(), page_rect.height()))
    doc.print_(printer)

    return output_path


def _build_report_html(
    stats: MonthlyStats,
    transactions: list[Transaction],
    exported_at: str,
) -> str:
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

    top_items_html = "\n".join(top_lines)

    rows = []
    for tx in transactions:
        rows.append(
            "<tr>"
            f"<td>{escape(tx.ts)}</td>"
            f"<td>{escape(tx.type)}</td>"
            f"<td class='amount'>{_format_amount(tx.amount_cents)}</td>"
            f"<td>{escape(tx.category)}</td>"
            f"<td class='note'>{escape(tx.note) if tx.note else ''}</td>"
            "</tr>"
        )
    rows_html = "\n".join(rows)
    if not rows_html:
        rows_html = '<tr><td colspan="5" style="text-align:center;">本月暂无记录</td></tr>'

    month_text = f"{stats.year:04d}年{stats.month:02d}月"
    income_text = _format_amount(stats.income_cents)
    expense_text = _format_amount(stats.expense_cents)
    balance_text = _format_amount(stats.balance_cents)

    return f"""
    <html>
      <head>
        <style>
          body {{ font-family: 'Microsoft YaHei'; font-size: 9.5pt; }}
          h1 {{ font-size: 12pt; margin-bottom: 6pt; }}
          .summary {{ display: table; width: 100%; margin-bottom: 12pt; }}
          .summary .cell {{ display: table-cell; width: 33%; text-align: center; }}
          .summary .label {{ font-size: 9pt; color: #555; }}
          .summary .value {{ font-size: 11pt; font-weight: bold; margin-top: 3pt; }}
          .section-title {{ font-size: 10pt; font-weight: bold; margin: 8pt 0 4pt; }}
          ul {{ margin: 0 0 10pt 16pt; }}
          table {{ width: 100%; border-collapse: collapse; font-size: 8.8pt; }}
          th, td {{ border: 1px solid #888; padding: 3pt 4pt; }}
          th {{ background: #f2f2f2; }}
          td.amount {{ text-align: right; white-space: nowrap; }}
          td.note {{ word-break: break-all; }}
          .footer {{ margin-top: 10pt; font-size: 8pt; color: #555; }}
        </style>
      </head>
      <body>
        <h1>藏帐 HiddenLedger · {month_text}月报</h1>
        <div class="summary">
          <div class="cell">
            <div class="label">本月收入总额</div>
            <div class="value">{income_text}</div>
          </div>
          <div class="cell">
            <div class="label">本月支出总额</div>
            <div class="value">{expense_text}</div>
          </div>
          <div class="cell">
            <div class="label">本月净利润</div>
            <div class="value">{balance_text}</div>
          </div>
        </div>

        <div class="section-title">Top3 支出类别</div>
        <ul>
          {top_items_html}
        </ul>

        <div class="section-title">本月明细</div>
        <table>
          <thead>
            <tr>
              <th>日期</th>
              <th>类型</th>
              <th>金额</th>
              <th>类别</th>
              <th>备注</th>
            </tr>
          </thead>
          <tbody>
            {rows_html}
          </tbody>
        </table>

        <div class="footer">
          <div>导出时间：{escape(exported_at)}</div>
          <div>本报表由藏帐 HiddenLedger 离线生成，数据未上传网络</div>
        </div>
      </body>
    </html>
    """


def export_monthly_report_pdf(
    stats: MonthlyStats,
    transactions: list[Transaction],
    output_dir: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"hiddenledger_{stats.year:04d}_{stats.month:02d}_report.pdf"
    output_path = _resolve_unique_path(output_dir, filename)

    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setOutputFileName(str(output_path))
    printer.setPageMargins(QMarginsF(18, 18, 18, 18), QPageLayout.Millimeter)

    doc = QTextDocument()
    doc.setDefaultFont(QFont("Microsoft YaHei", 9))

    exported_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    doc.setHtml(_build_report_html(stats, transactions, exported_at))

    page_rect = printer.pageRect(QPrinter.Point)
    doc.setPageSize(QSizeF(page_rect.width(), page_rect.height()))
    doc.print_(printer)

    return output_path

