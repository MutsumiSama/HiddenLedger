# 架构说明（MVP）

## 技术栈
- Python 3.11+
- PySide6（Qt 桌面 UI）
- SQLite（本地单文件数据库）

## 目录结构
- app/
  - main.py：应用入口
  - ui/：界面组件
  - db/：数据库初始化与 DAO
  - services/：业务逻辑与校验
  - models/：数据结构
- data/：运行时生成目录
  - db/：SQLite 数据库文件
  - exports/：后续导出文件
  - backups/：后续备份文件
- docs/：文档
- tests/：测试

## 本地数据路径
- 默认数据库位置：`data/db/ledger.sqlite3`
- 可通过环境变量 `LEDGER_DB_PATH` 覆盖数据库路径
- `data/exports` 和 `data/backups` 预留给后续功能

## 完全离线约束
- 应用不进行任何网络请求
- 不使用账号/云同步/订阅体系
