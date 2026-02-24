from __future__ import annotations

from PySide6.QtCore import Qt, QDate, QTimer, QUrl
from PySide6.QtGui import QFont, QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import EXPORTS_DIR
from app.services.export_service import export_monthly_report_excel, export_monthly_report_pdf
from app.services.stats_service import get_monthly_stats
from app.services.transaction_service import (
    ValidationError,
    create_transaction,
    get_transactions_for_month,
    remove_transaction,
)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("藏帐")
        self.resize(1100, 700)

        self.last_type = "收入"

        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        main_layout = QVBoxLayout(self.main_widget)

        self._init_overview(main_layout)
        self._init_work_area(main_layout)
        self._init_more_tabs(main_layout)

        self.refresh_workbench()
        QTimer.singleShot(0, self.input_amount.setFocus)

    def _init_overview(self, parent_layout: QVBoxLayout) -> None:
        self.overview_box = QGroupBox("本月概览")
        layout = QHBoxLayout(self.overview_box)

        self.overview_income_value = QLabel("0.00")
        self.overview_expense_value = QLabel("0.00")
        self.overview_profit_value = QLabel("0.00")

        big_font = QFont("Microsoft YaHei", 18, QFont.Bold)
        for label in (
            self.overview_income_value,
            self.overview_expense_value,
            self.overview_profit_value,
        ):
            label.setFont(big_font)

        layout.addLayout(self._build_metric("本月收入总额", self.overview_income_value))
        layout.addLayout(self._build_metric("本月支出总额", self.overview_expense_value))
        layout.addLayout(self._build_metric("本月净利润", self.overview_profit_value))

        parent_layout.addWidget(self.overview_box)

    def _build_metric(self, title: str, value_label: QLabel) -> QVBoxLayout:
        layout = QVBoxLayout()
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignCenter)
        value_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        return layout

    def _init_work_area(self, parent_layout: QVBoxLayout) -> None:
        content_layout = QHBoxLayout()

        table_box = QGroupBox("本月流水")
        table_layout = QVBoxLayout(table_box)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["日期", "类型", "金额", "类别", "备注"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.delete_btn = QPushButton("删除选中")
        self.delete_btn.clicked.connect(self._handle_delete)

        table_layout.addWidget(self.table)
        table_layout.addWidget(self.delete_btn, alignment=Qt.AlignLeft)

        entry_box = QGroupBox("快速录入")
        entry_layout = QVBoxLayout(entry_box)

        form = QFormLayout()
        self.input_date = QDateEdit(QDate.currentDate())
        self.input_date.setCalendarPopup(True)

        self.input_type = QComboBox()
        self.input_type.addItems(["收入", "支出"])
        self.input_type.setCurrentText(self.last_type)

        self.input_amount = QLineEdit()
        self.input_amount.setPlaceholderText("例如：123.45")

        self.input_category = QLineEdit()
        self.input_category.setPlaceholderText("例如：工资/餐饮")

        self.input_note = QLineEdit()
        self.input_note.setPlaceholderText("可选")

        form.addRow("日期", self.input_date)
        form.addRow("类型", self.input_type)
        form.addRow("金额", self.input_amount)
        form.addRow("类别", self.input_category)
        form.addRow("备注", self.input_note)

        self.submit_btn = QPushButton("提交")
        self.submit_btn.setDefault(True)
        self.submit_btn.clicked.connect(self._handle_submit)
        self.input_amount.returnPressed.connect(self._handle_submit)
        self.input_category.returnPressed.connect(self._handle_submit)
        self.input_note.returnPressed.connect(self._handle_submit)

        self.export_btn = QPushButton("导出月报（PDF）")
        self.export_btn.clicked.connect(self._handle_export_current_month)

        self.export_excel_btn = QPushButton("导出月报（Excel）")
        self.export_excel_btn.clicked.connect(self._handle_export_current_month_excel)

        entry_layout.addLayout(form)
        entry_layout.addWidget(self.submit_btn)
        entry_layout.addWidget(self.export_btn)
        entry_layout.addWidget(self.export_excel_btn)
        entry_layout.addStretch(1)

        content_layout.addWidget(table_box, stretch=3)
        content_layout.addWidget(entry_box, stretch=2)

        parent_layout.addLayout(content_layout)

    def _init_more_tabs(self, parent_layout: QVBoxLayout) -> None:
        more_box = QGroupBox("更多")
        layout = QVBoxLayout(more_box)

        tabs = QTabWidget()
        stats_tab = QWidget()
        stats_layout = QVBoxLayout(stats_tab)
        stats_layout.addWidget(QLabel("统计页占位，后续补充"), alignment=Qt.AlignCenter)

        export_tab = QWidget()
        export_layout = QVBoxLayout(export_tab)
        export_layout.addWidget(QLabel("导出页占位，已在工作台提供导出入口"), alignment=Qt.AlignCenter)

        tabs.addTab(stats_tab, "统计")
        tabs.addTab(export_tab, "导出")

        layout.addWidget(tabs)
        parent_layout.addWidget(more_box)

    def _handle_submit(self) -> None:
        ts = self.input_date.date().toString("yyyy-MM-dd")
        type_ = self.input_type.currentText()
        amount_text = self.input_amount.text()
        category = self.input_category.text()
        note = self.input_note.text()

        try:
            create_transaction(ts, type_, amount_text, category, note)
        except ValidationError as exc:
            QMessageBox.warning(self, "提示", str(exc))
            return
        except Exception as exc:
            QMessageBox.critical(self, "错误", f"写入失败：{exc}")
            return

        self.last_type = type_
        self.input_amount.clear()
        self.input_note.clear()
        self.input_amount.setFocus()

        self.refresh_workbench()
        QMessageBox.information(self, "成功", "已保存")

    def _handle_delete(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "提示", "请先选择一条记录")
            return

        tx_id_item = self.table.item(row, 0)
        tx_id = tx_id_item.data(Qt.UserRole) if tx_id_item else None
        if not tx_id:
            QMessageBox.information(self, "提示", "当前没有可删除的记录")
            return

        try:
            remove_transaction(int(tx_id))
        except Exception as exc:
            QMessageBox.critical(self, "错误", f"删除失败：{exc}")
            return

        self.refresh_workbench()

    def _handle_export_current_month(self) -> None:
        date = QDate.currentDate()
        stats = get_monthly_stats(date.year(), date.month())
        transactions = list(get_transactions_for_month(date.year(), date.month()))
        if not transactions:
            QMessageBox.information(self, "提示", "该月无数据，无法导出")
            return
        try:
            output_path = export_monthly_report_pdf(stats, transactions, EXPORTS_DIR)
        except Exception as exc:
            QMessageBox.critical(self, "错误", f"导出失败：{exc}")
            return
        msg = QMessageBox(self)
        msg.setWindowTitle("成功")
        msg.setText(f"已导出：{output_path}")
        open_btn = msg.addButton("打开所在文件夹", QMessageBox.ActionRole)
        msg.addButton("确定", QMessageBox.AcceptRole)
        msg.exec()
        if msg.clickedButton() == open_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(output_path.parent)))

    def _handle_export_current_month_excel(self) -> None:
        date = QDate.currentDate()
        stats = get_monthly_stats(date.year(), date.month())
        transactions = list(get_transactions_for_month(date.year(), date.month()))
        if not transactions:
            QMessageBox.information(self, "提示", "该月无数据，无法导出")
            return
        try:
            output_path = export_monthly_report_excel(stats, transactions, EXPORTS_DIR)
        except Exception as exc:
            QMessageBox.critical(self, "错误", f"导出失败：{exc}")
            return
        msg = QMessageBox(self)
        msg.setWindowTitle("成功")
        msg.setText(f"已导出：{output_path}")
        open_btn = msg.addButton("打开所在文件夹", QMessageBox.ActionRole)
        msg.addButton("确定", QMessageBox.AcceptRole)
        msg.exec()
        if msg.clickedButton() == open_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(output_path.parent)))

    def refresh_workbench(self) -> None:
        date = QDate.currentDate()
        stats = get_monthly_stats(date.year(), date.month())
        self.overview_income_value.setText(self._format_amount(stats.income_cents))
        self.overview_expense_value.setText(self._format_amount(stats.expense_cents))
        self.overview_profit_value.setText(self._format_amount(stats.balance_cents))

        transactions = list(get_transactions_for_month(date.year(), date.month()))
        self._render_table(transactions)

    def _render_table(self, transactions) -> None:
        self.table.clearSpans()
        self.table.clearContents()

        if not transactions:
            self.table.setRowCount(1)
            placeholder = QTableWidgetItem("本月暂无流水")
            placeholder.setFlags(Qt.ItemIsEnabled)
            placeholder.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(0, 0, placeholder)
            self.table.setSpan(0, 0, 1, self.table.columnCount())
            self.delete_btn.setEnabled(False)
            return

        self.table.setRowCount(len(transactions))
        for row_index, tx in enumerate(transactions):
            date_item = QTableWidgetItem(tx.ts)
            date_item.setData(Qt.UserRole, tx.id)
            type_item = QTableWidgetItem(tx.type)
            amount_item = QTableWidgetItem(self._format_amount(tx.amount_cents))
            category_item = QTableWidgetItem(tx.category)
            note_item = QTableWidgetItem(tx.note)

            for col, item in enumerate(
                [date_item, type_item, amount_item, category_item, note_item]
            ):
                item.setTextAlignment(Qt.AlignCenter if col < 3 else Qt.AlignLeft)
                self.table.setItem(row_index, col, item)

        self.table.resizeColumnsToContents()
        self.delete_btn.setEnabled(True)

    def _format_amount(self, cents: int) -> str:
        return f"{cents / 100:.2f}"
