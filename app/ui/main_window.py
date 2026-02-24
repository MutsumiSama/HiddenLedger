from __future__ import annotations

from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFormLayout,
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
from app.services.export_service import export_monthly_summary_pdf
from app.services.stats_service import MonthlyStats, get_monthly_stats
from app.services.transaction_service import (
    ValidationError,
    create_transaction,
    get_transactions,
    remove_transaction,
)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("离线记账助手")
        self.resize(900, 600)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self._init_entry_tab()
        self._init_list_tab()
        self._init_stats_tab()
        self._init_export_tab()

        self.refresh_list()
        self.refresh_stats()

    def _init_entry_tab(self) -> None:
        self.entry_tab = QWidget()
        layout = QVBoxLayout(self.entry_tab)

        form = QFormLayout()
        self.input_date = QDateEdit(QDate.currentDate())
        self.input_date.setCalendarPopup(True)

        self.input_type = QComboBox()
        self.input_type.addItems(["收入", "支出"])

        self.input_amount = QLineEdit()
        self.input_amount.setPlaceholderText("例如：123.45")

        self.input_category = QLineEdit()
        self.input_category.setPlaceholderText("例如：工资/餐饮")

        self.input_note = QLineEdit()
        self.input_note.setPlaceholderText("可选")

        form.addRow("日期", self.input_date)
        form.addRow("类型", self.input_type)
        form.addRow("金额", self.input_amount)
        form.addRow("分类", self.input_category)
        form.addRow("备注", self.input_note)

        submit_btn = QPushButton("提交")
        submit_btn.clicked.connect(self._handle_submit)

        layout.addLayout(form)
        layout.addWidget(submit_btn, alignment=Qt.AlignLeft)
        layout.addStretch(1)

        self.tabs.addTab(self.entry_tab, "记一笔")

    def _init_list_tab(self) -> None:
        self.list_tab = QWidget()
        layout = QVBoxLayout(self.list_tab)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["日期", "类型", "金额", "分类", "备注"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        delete_btn = QPushButton("删除选中")
        delete_btn.clicked.connect(self._handle_delete)

        layout.addWidget(self.table)
        layout.addWidget(delete_btn, alignment=Qt.AlignLeft)

        self.tabs.addTab(self.list_tab, "流水")

    def _init_stats_tab(self) -> None:
        self.stats_tab = QWidget()
        layout = QVBoxLayout(self.stats_tab)

        header = QHBoxLayout()
        self.stats_month = QDateEdit(QDate.currentDate())
        self.stats_month.setCalendarPopup(True)
        self.stats_month.setDisplayFormat("yyyy-MM")
        self.stats_month.dateChanged.connect(self.refresh_stats)

        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.refresh_stats)

        header.addWidget(QLabel("选择月份"))
        header.addWidget(self.stats_month)
        header.addWidget(refresh_btn)
        header.addStretch(1)

        form = QFormLayout()
        self.label_income = QLabel("0.00")
        self.label_expense = QLabel("0.00")
        self.label_balance = QLabel("0.00")
        self.label_top = QLabel("暂无支出")
        self.label_top.setWordWrap(True)

        form.addRow("本月收入总额", self.label_income)
        form.addRow("本月支出总额", self.label_expense)
        form.addRow("本月结余", self.label_balance)
        form.addRow("Top3 支出类别", self.label_top)

        layout.addLayout(header)
        layout.addLayout(form)
        layout.addStretch(1)

        self.tabs.addTab(self.stats_tab, "统计")

    def _init_export_tab(self) -> None:
        self.export_tab = QWidget()
        layout = QVBoxLayout(self.export_tab)

        header = QHBoxLayout()
        self.export_month = QDateEdit(QDate.currentDate())
        self.export_month.setCalendarPopup(True)
        self.export_month.setDisplayFormat("yyyy-MM")
        header.addWidget(QLabel("选择月份"))
        header.addWidget(self.export_month)
        header.addStretch(1)

        export_btn = QPushButton("导出家庭群展示版")
        export_btn.clicked.connect(self._handle_export)

        layout.addLayout(header)
        layout.addWidget(export_btn, alignment=Qt.AlignLeft)
        layout.addStretch(1)

        self.tabs.addTab(self.export_tab, "导出")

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

        self.input_amount.clear()
        self.input_note.clear()
        self.refresh_list()
        self.refresh_stats()
        QMessageBox.information(self, "成功", "已保存")

    def _handle_delete(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "提示", "请先选择一条记录")
            return
        tx_id_item = self.table.item(row, 0)
        if tx_id_item is None:
            return
        tx_id = int(self.table.item(row, 0).data(Qt.UserRole))
        try:
            remove_transaction(tx_id)
        except Exception as exc:
            QMessageBox.critical(self, "错误", f"删除失败：{exc}")
            return
        self.refresh_list()
        self.refresh_stats()

    def _handle_export(self) -> None:
        year, month = self._get_year_month(self.export_month)
        stats = get_monthly_stats(year, month)
        if stats.income_cents == 0 and stats.expense_cents == 0:
            QMessageBox.information(self, "提示", "该月无数据，无法导出")
            return
        try:
            output_path = export_monthly_summary_pdf(stats, EXPORTS_DIR)
        except Exception as exc:
            QMessageBox.critical(self, "错误", f"导出失败：{exc}")
            return
        QMessageBox.information(self, "成功", f"已导出：{output_path}")

    def _get_year_month(self, date_edit: QDateEdit) -> tuple[int, int]:
        date = date_edit.date()
        return date.year(), date.month()

    def _format_amount(self, cents: int) -> str:
        return f"{cents / 100:.2f}"

    def refresh_stats(self) -> None:
        year, month = self._get_year_month(self.stats_month)
        stats = get_monthly_stats(year, month)
        self._render_stats(stats)

    def _render_stats(self, stats: MonthlyStats) -> None:
        self.label_income.setText(self._format_amount(stats.income_cents))
        self.label_expense.setText(self._format_amount(stats.expense_cents))
        self.label_balance.setText(self._format_amount(stats.balance_cents))

        if not stats.top_expense:
            self.label_top.setText("暂无支出")
            return

        lines = []
        for category, amount_cents, ratio in stats.top_expense:
            lines.append(
                f"{category}: {self._format_amount(amount_cents)} 元 ({ratio * 100:.1f}%)"
            )
        self.label_top.setText("\n".join(lines))

    def refresh_list(self) -> None:
        transactions = list(get_transactions())
        self.table.setRowCount(len(transactions))
        for row_index, tx in enumerate(transactions):
            date_item = QTableWidgetItem(tx.ts)
            date_item.setData(Qt.UserRole, tx.id)
            type_item = QTableWidgetItem(tx.type)
            amount_item = QTableWidgetItem(f"{tx.amount_cents / 100:.2f}")
            category_item = QTableWidgetItem(tx.category)
            note_item = QTableWidgetItem(tx.note)

            for col, item in enumerate(
                [date_item, type_item, amount_item, category_item, note_item]
            ):
                item.setTextAlignment(Qt.AlignCenter if col < 3 else Qt.AlignLeft)
                self.table.setItem(row_index, col, item)

        self.table.resizeColumnsToContents()

