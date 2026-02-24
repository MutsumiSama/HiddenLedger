# Windows 打包说明（PyInstaller）

目标：生成 onedir 产物，目标机仅需 VC++ 运行库即可运行。

## 推荐方式（使用 spec）

```powershell
pyinstaller --noconfirm --clean HiddenLedger.spec
```

或直接运行：

```powershell
.\build.bat
```

产物：`dist\HiddenLedger\HiddenLedger.exe`

### 校验 Qt 插件是否包含
确认以下文件存在：
- `dist\HiddenLedger\platforms\qwindows.dll`

## 备选命令（不使用 spec）

```powershell
pyinstaller --noconfirm --clean --onedir --windowed --name HiddenLedger `
  --collect-all PySide6 --collect-all shiboken6 app\main.py
```

## 若仍报 DLL load failed（QtGui）
用导入调试定位缺失 DLL：

```powershell
pyinstaller --noconfirm --clean --onedir --windowed --debug=imports --name HiddenLedger `
  --collect-all PySide6 --collect-all shiboken6 app\main.py
```

根据输出缺失的 DLL，在同级 `dist\HiddenLedger` 中补齐（或使用 `--collect-binaries <module>`）。

## 交付方式
- 交付 `dist\HiddenLedger` 整个目录给目标机
- 目标机需安装 “Microsoft Visual C++ 2015-2022 Redistributable (x64)”
