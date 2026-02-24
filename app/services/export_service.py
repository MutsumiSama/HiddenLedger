from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path

from PySide6.QtCore import QMarginsF, QRectF, QSizeF, Qt
from PySide6.QtGui import QFont, QPageLayout, QPainter, QTextDocument, QTextOption
from PySide6.QtPrintSupport import QPrinter
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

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


def export_monthly_report_pdf(
    stats: MonthlyStats,
    transactions: list[Transaction],
    output_dir: Path,
) -> Path:
    # Font sizes in points for printable layout
    TITLE_PT = 12
    SUMMARY_LABEL_PT = 9
    SUMMARY_VALUE_PT = 11
    TABLE_HEADER_PT = 9
    TABLE_BODY_PT = 9
    FOOTER_PT = 8

    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"hiddenledger_{stats.year:04d}_{stats.month:02d}_report.pdf"
    output_path = _resolve_unique_path(output_dir, filename)

    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setOutputFileName(str(output_path))
    printer.setPageMargins(QMarginsF(18, 18, 18, 18), QPageLayout.Millimeter)

    painter = QPainter(printer)
    try:
        footer_line_1 = f"导出时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
        footer_line_2 = "本报表由藏帐 HiddenLedger 离线生成，数据未上传网络"
        page_rect = printer.pageRect(QPrinter.DevicePixel)
        left = page_rect.left()
        right = page_rect.right()
        top = page_rect.top()
        bottom = page_rect.bottom()
        width = page_rect.width()

        title_font = QFont("Microsoft YaHei", TITLE_PT, QFont.Bold)
        summary_label_font = QFont("Microsoft YaHei", SUMMARY_LABEL_PT)
        summary_value_font = QFont("Microsoft YaHei", SUMMARY_VALUE_PT, QFont.Bold)
        section_font = QFont("Microsoft YaHei", SUMMARY_LABEL_PT, QFont.Bold)
        table_header_font = QFont("Microsoft YaHei", TABLE_HEADER_PT, QFont.Bold)
        table_body_font = QFont("Microsoft YaHei", TABLE_BODY_PT)
        footer_font = QFont("Microsoft YaHei", FOOTER_PT)

        def metrics_for(font: QFont):
            painter.setFont(font)
            return painter.fontMetrics()

        title_fm = metrics_for(title_font)
        summary_label_fm = metrics_for(summary_label_font)
        summary_value_fm = metrics_for(summary_value_font)
        section_fm = metrics_for(section_font)
        header_fm = metrics_for(table_header_font)
        body_fm = metrics_for(table_body_font)
        footer_fm = metrics_for(footer_font)

        def gap(base: int) -> int:
            return max(2, int(base * 0.7))

        y = top

        def footer_height() -> int:
            return int(footer_fm.height() * 2 + gap(4))

        def bottom_limit(current_top: int) -> int:
            return bottom - footer_height()

        def draw_table_header(current_y: int) -> int:
            painter.setFont(table_header_font)
            headers = ["日期", "类型", "金额", "类别", "备注"]
            for i, title in enumerate(headers):
                rect = QRectF(col_x[i], current_y, col_w[i], header_h)
                painter.drawRect(rect)
                painter.drawText(rect, Qt.AlignCenter, title)
            return current_y + header_h

        painter.setFont(title_font)
        title = f"藏帐 HiddenLedger · {stats.year:04d}年{stats.month:02d}月月报"
        painter.drawText(left, y + title_fm.ascent(), title)
        y += int(title_fm.height()) + gap(10)

        summary_height = int(summary_label_fm.height() + summary_value_fm.height() + gap(4))
        col_w = width / 3

        def draw_summary(col_index: int, label: str, value: str) -> None:
            x = left + col_w * col_index
            painter.setFont(summary_label_font)
            painter.drawText(
                QRectF(x, y, col_w, summary_label_fm.height() + 2),
                Qt.AlignHCenter | Qt.AlignTop,
                label,
            )
            painter.setFont(summary_value_font)
            painter.drawText(
                QRectF(x, y + summary_label_fm.height() + gap(2), col_w, summary_value_fm.height() + 2),
                Qt.AlignHCenter | Qt.AlignTop,
                value,
            )

        draw_summary(0, "本月收入总额", _format_amount(stats.income_cents))
        draw_summary(1, "本月支出总额", _format_amount(stats.expense_cents))
        draw_summary(2, "本月净利润", _format_amount(stats.balance_cents))

        y += summary_height + gap(10)

        painter.setFont(section_font)
        painter.drawText(left, y + section_fm.ascent(), "Top3 支出类别")
        y += int(section_fm.height()) + gap(6)

        painter.setFont(table_body_font)
        if stats.top_expense:
            for category, amount_cents, ratio in stats.top_expense:
                text = f"{category}: {_format_amount(amount_cents)} 元 ({ratio * 100:.1f}%)"
                painter.drawText(left + 12, y + body_fm.ascent(), text)
                y += int(body_fm.height()) + gap(4)
        else:
            painter.drawText(left + 12, y + body_fm.ascent(), "暂无支出")
            y += int(body_fm.height()) + gap(4)

        y += gap(6)

        painter.setFont(section_font)
        painter.drawText(left, y + section_fm.ascent(), "本月明细")
        y += int(section_fm.height()) + gap(4)

        col_date = width * 0.16
        col_type = width * 0.12
        col_amount = width * 0.16
        col_category = width * 0.18
        col_note = width - (col_date + col_type + col_amount + col_category)

        col_x = [
            left,
            left + col_date,
            left + col_date + col_type,
            left + col_date + col_type + col_amount,
            left + col_date + col_type + col_amount + col_category,
        ]
        col_w = [col_date, col_type, col_amount, col_category, col_note]

        header_h = max(int(header_fm.height() + 8), 20)
        row_h_base = max(int(body_fm.height() + 6), 18)

        y = draw_table_header(y)

        painter.setFont(table_body_font)
        option = QTextOption()
        option.setWrapMode(QTextOption.WordWrap)
        page_top = top
        for tx in transactions:
            note_text = tx.note or ""
            note_rect = QRectF(col_x[4] + 4, y + 2, col_w[4] - 8, 1000)
            note_height = body_fm.boundingRect(note_rect.toRect(), Qt.TextWordWrap, note_text).height()
            row_h = max(row_h_base, int(note_height) + 6)

            if y + row_h > bottom_limit(page_top):
                painter.setFont(footer_font)
                footer_y = bottom_limit(page_top) + gap(4)
                for line in (footer_line_1, footer_line_2):
                    painter.drawText(left, footer_y + footer_fm.ascent(), line)
                    footer_y += int(footer_fm.height()) + gap(2)

                printer.newPage()
                page_rect = printer.pageRect(QPrinter.DevicePixel)
                left = page_rect.left()
                right = page_rect.right()
                top = page_rect.top()
                bottom = page_rect.bottom()
                width = page_rect.width()
                page_top = top
                y = top

                y = draw_table_header(y)

            row_rect = QRectF(left, y, width, row_h)
            painter.drawRect(row_rect)
            for idx in range(1, len(col_x)):
                painter.drawLine(
                    int(col_x[idx]),
                    int(y),
                    int(col_x[idx]),
                    int(y + row_h),
                )

            cells = [
                tx.ts,
                tx.type,
                _format_amount(tx.amount_cents),
                tx.category,
                note_text,
            ]
            for i, text in enumerate(cells):
                rect = QRectF(col_x[i] + 4, y + 2, col_w[i] - 8, row_h - 4)
                if i == 2:
                    painter.drawText(rect, Qt.AlignRight | Qt.AlignVCenter, text)
                elif i == 4:
                    painter.drawText(rect, text, option)
                else:
                    painter.drawText(rect, Qt.AlignLeft | Qt.AlignVCenter, text)

            y += row_h
            if y + row_h_base > bottom_limit(page_top):
                continue

        footer_y = max(y + gap(8), bottom - footer_height())

        painter.setFont(footer_font)
        for line in (footer_line_1, footer_line_2):
            painter.drawText(left, footer_y + footer_fm.ascent(), line)
            footer_y += int(footer_fm.height()) + gap(2)
    finally:
        painter.end()

    return output_path


def export_monthly_report_excel(
    stats: MonthlyStats,
    transactions: list[Transaction],
    output_dir: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"hiddenledger_{stats.year:04d}_{stats.month:02d}_report.xlsx"
    output_path = _resolve_unique_path(output_dir, filename)

    wb = Workbook()
    summary_ws = wb.active
    summary_ws.title = "Summary"

    title = f"藏帐 HiddenLedger · {stats.year:04d}年{stats.month:02d}月月报"
    summary_ws.merge_cells("A1:D1")
    title_cell = summary_ws["A1"]
    title_cell.value = title
    title_cell.font = Font(size=14, bold=True)
    title_cell.alignment = Alignment(horizontal="center")

    summary_ws["A3"].value = "收入"
    summary_ws["A4"].value = "支出"
    summary_ws["A5"].value = "净利润"
    summary_ws["B3"].value = stats.income_cents / 100
    summary_ws["B4"].value = stats.expense_cents / 100
    summary_ws["B5"].value = stats.balance_cents / 100
    for cell in ("B3", "B4", "B5"):
        summary_ws[cell].number_format = "0.00"
        summary_ws[cell].alignment = Alignment(horizontal="right")

    summary_ws["A7"].value = "Top3 支出类别"
    summary_ws["A7"].font = Font(bold=True)
    summary_ws["A8"].value = "类别"
    summary_ws["B8"].value = "金额"
    summary_ws["C8"].value = "占比"
    for cell in ("A8", "B8", "C8"):
        summary_ws[cell].font = Font(bold=True)

    top_rows = stats.top_expense or []
    for idx in range(3):
        row = 9 + idx
        if idx < len(top_rows):
            category, amount_cents, ratio = top_rows[idx]
            summary_ws[f"A{row}"].value = category
            summary_ws[f"B{row}"].value = amount_cents / 100
            summary_ws[f"C{row}"].value = ratio
            summary_ws[f"B{row}"].number_format = "0.00"
            summary_ws[f"C{row}"].number_format = "0.0%"
            summary_ws[f"B{row}"].alignment = Alignment(horizontal="right")
            summary_ws[f"C{row}"].alignment = Alignment(horizontal="right")
        else:
            summary_ws[f"A{row}"].value = "-"
            summary_ws[f"B{row}"].value = "-"
            summary_ws[f"C{row}"].value = "-"

    exported_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    summary_ws["A13"].value = "导出时间"
    summary_ws["B13"].value = exported_at
    summary_ws["A14"].value = "离线声明"
    summary_ws["B14"].value = "本报表由藏帐 HiddenLedger 离线生成，数据未上传网络"

    summary_ws.column_dimensions["A"].width = 18
    summary_ws.column_dimensions["B"].width = 18
    summary_ws.column_dimensions["C"].width = 12
    summary_ws.column_dimensions["D"].width = 30

    details_ws = wb.create_sheet("Details")
    headers = ["日期", "类型", "金额", "类别", "备注"]
    details_ws.append(headers)
    for col in range(1, len(headers) + 1):
        cell = details_ws.cell(row=1, column=col)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    sorted_transactions = sorted(
        transactions, key=lambda tx: (tx.ts, tx.id)
    )
    for tx in sorted_transactions:
        details_ws.append(
            [
                tx.ts,
                tx.type,
                tx.amount_cents / 100,
                tx.category,
                tx.note,
            ]
        )

    amount_col = 3
    for row in range(2, 2 + len(sorted_transactions)):
        cell = details_ws.cell(row=row, column=amount_col)
        cell.number_format = "0.00"
        cell.alignment = Alignment(horizontal="right")

    details_ws.column_dimensions["A"].width = 14
    details_ws.column_dimensions["B"].width = 10
    details_ws.column_dimensions["C"].width = 12
    details_ws.column_dimensions["D"].width = 14
    details_ws.column_dimensions["E"].width = 32
    details_ws.freeze_panes = "A2"

    wb.save(output_path)
    return output_path


