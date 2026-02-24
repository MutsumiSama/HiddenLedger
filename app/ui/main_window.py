from __future__ import annotations

from PySide6.QtCore import Qt, QDate, QTimer, QUrl
from PySide6.QtGui import QFont, QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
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
        self.resize(1180, 720)

        self.last_type = "收入"

        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        main_layout = QVBoxLayout(self.main_widget)

        self._apply_styles()
        self._init_overview(main_layout)
        self._init_work_area(main_layout)
        self._init_more_tabs(main_layout)

        self.refresh_workbench()
        QTimer.singleShot(0, self.input_amount.setFocus)

    def _init_overview(self, parent_layout: QVBoxLayout) -> None:
        self.overview_box = QGroupBox("本月概览")
        layout = QHBoxLayout(self.overview_box)
        layout.setSpacing(12)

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

        layout.addWidget(self._build_metric_card("本月收入总额", self.overview_income_value))
        layout.addWidget(self._build_metric_card("本月支出总额", self.overview_expense_value))
        layout.addWidget(self._build_metric_card("本月净利润", self.overview_profit_value))

        parent_layout.addWidget(self.overview_box)

    def _build_metric_card(self, title: str, value_label: QLabel) -> QFrame:
        card = QFrame()
        card.setObjectName("overviewCard")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 10)
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setObjectName("overviewTitle")
        value_label.setAlignment(Qt.AlignCenter)
        value_label.setObjectName("overviewValue")
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        return card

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
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(26)

        self.delete_btn = QPushButton("删除选中")
        self.delete_btn.setObjectName("dangerButton")
        self.delete_btn.clicked.connect(self._handle_delete)

        table_layout.addWidget(self.table)
        table_layout.addWidget(self.delete_btn, alignment=Qt.AlignLeft)

        entry_box = QGroupBox("快速录入")
        entry_layout = QVBoxLayout(entry_box)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form.setFormAlignment(Qt.AlignTop)
        form.setVerticalSpacing(10)
        self.input_date = QDateEdit(QDate.currentDate())
        self.input_date.setCalendarPopup(True)
        self.input_date.setFixedHeight(28)

        self.input_type = QComboBox()
        self.input_type.addItems(["收入", "支出"])
        self.input_type.setCurrentText(self.last_type)
        self.input_type.setFixedHeight(28)

        self.input_amount = QLineEdit()
        self.input_amount.setPlaceholderText("例如：123.45")
        self.input_amount.setFixedHeight(32)
        self.input_amount.setObjectName("amountInput")

        self.input_category = QLineEdit()
        self.input_category.setPlaceholderText("例如：工资/餐饮")
        self.input_category.setFixedHeight(28)

        self.input_note = QLineEdit()
        self.input_note.setPlaceholderText("可选")
        self.input_note.setFixedHeight(28)

        form.addRow("日期", self.input_date)
        form.addRow("类型", self.input_type)
        form.addRow("金额", self.input_amount)
        form.addRow("类别", self.input_category)
        form.addRow("备注", self.input_note)

        self.submit_btn = QPushButton("提交")
        self.submit_btn.setDefault(True)
        self.submit_btn.setObjectName("primaryButton")
        self.submit_btn.clicked.connect(self._handle_submit)
        self.input_amount.returnPressed.connect(self._handle_submit)
        self.input_category.returnPressed.connect(self._handle_submit)
        self.input_note.returnPressed.connect(self._handle_submit)

        self.export_btn = QPushButton("导出月报（PDF）")
        self.export_btn.setObjectName("secondaryButton")
        self.export_btn.clicked.connect(self._handle_export_current_month)

        self.export_excel_btn = QPushButton("导出月报（Excel）")
        self.export_excel_btn.setObjectName("secondaryButton")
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
        more_box.setCheckable(True)
        more_box.setChecked(False)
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
        tabs.setVisible(False)
        more_box.toggled.connect(tabs.setVisible)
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
        if stats.balance_cents >= 0:
            self.overview_profit_value.setObjectName("profitPositive")
        else:
            self.overview_profit_value.setObjectName("profitNegative")
        self.overview_profit_value.style().unpolish(self.overview_profit_value)
        self.overview_profit_value.style().polish(self.overview_profit_value)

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

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow {
                background: #f6f7f9;
            }
            QGroupBox {
                border: 1px solid #d5d8dd;
                border-radius: 6px;
                margin-top: 12px;
                background: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 6px;
                color: #333333;
            }
            QFrame#overviewCard {
                background: #f2f4f7;
                border: 1px solid #e0e4ea;
                border-radius: 8px;
            }
            QLabel#overviewTitle {
                color: #4a4f55;
            }
            QLabel#overviewValue {
                color: #111111;
            }
            QLabel#profitPositive {
                color: #1a7f37;
            }
            QLabel#profitNegative {
                color: #b42318;
            }
            QTableWidget {
                background: #ffffff;
                border: 1px solid #d5d8dd;
                gridline-color: #e5e7eb;
                selection-background-color: #dbeafe;
                selection-color: #0b3d91;
                alternate-background-color: #f8fafc;
            }
            QHeaderView::section {
                background: #f1f3f5;
                padding: 6px;
                border: 1px solid #d5d8dd;
                font-weight: bold;
            }
            QLineEdit, QComboBox, QDateEdit {
                background: #ffffff;
                border: 1px solid #cfd5dd;
                border-radius: 4px;
                padding: 2px 6px;
            }
            QLineEdit#amountInput {
                border: 1px solid #9aa4b2;
                background: #fefefe;
            }
            QPushButton {
                border-radius: 4px;
                padding: 6px 12px;
            }
            QPushButton#primaryButton {
                background: #1f2937;
                color: #ffffff;
            }
            QPushButton#primaryButton:hover {
                background: #111827;
            }
            QPushButton#secondaryButton {
                background: #eef2f7;
                color: #1f2937;
                border: 1px solid #cfd5dd;
            }
            QPushButton#secondaryButton:hover {
                background: #e5e7eb;
            }
            QPushButton#dangerButton {
                color: #b42318;
                border: 1px solid #f1c0bc;
                background: #fff5f5;
            }
            QPushButton#dangerButton:hover {
                background: #fde8e8;
            }
            """
        )
