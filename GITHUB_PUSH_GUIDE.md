# 🚀 TapeInspector - GitHub 推送指南

## 快速开始

您的 TapeInspector 项目已完全开发完成，现在需要推送到 GitHub。有以下几种方式：

### 方式 1️⃣: 使用 Python 脚本（推荐）

如果系统中**已安装 Git**：

```bash
cd c:\Users\Administrator\PycharmProjects\TapeInspector
python push_to_github.py
```

然后按提示选择推送方式（HTTPS 或 SSH）。

### 方式 2️⃣: 使用 PowerShell 脚本

如果系统中**已安装 Git**：

```powershell
cd c:\Users\Administrator\PycharmProjects\TapeInspector
powershell -ExecutionPolicy Bypass -File push_to_github.ps1
```

### 方式 3️⃣: 手动命令行操作

如果 Git **尚未安装**，请先：

1. **安装 Git for Windows**
   - 访问 https://git-scm.com/download/win
   - 下载并安装（选择默认选项即可）
   - 重启终端或 VS Code

2. **手动初始化和推送**

```bash
# 进入项目目录
cd c:\Users\Administrator\PycharmProjects\TapeInspector

# 初始化 Git
git init

# 配置用户信息
git config user.name "TapeInspector Admin"
git config user.email "admin@tapeinspector.local"

# 添加所有文件
git add --all

# 提交
git commit -m "Initial commit: TapeInspector v1.0 - Industrial tape anomaly detection system"

# 重命名分支为 main
git branch -M main

# 添加 GitHub 远程仓库
git remote add origin https://github.com/sudonghn-cn/TapeInspector.git

# 推送到 GitHub（需要输入 GitHub 用户名和 Token）
git push -u origin main
```

## 认证方式

### 🔐 使用 HTTPS + GitHub Token（推荐新手）

1. **创建 Personal Access Token (PAT)**
   - 访问 https://github.com/settings/tokens
   - 点击 "Generate new token"
   - 选择 "Generate new token (classic)"
   - 设置：
     - Token name: `TapeInspector`
     - Expiration: 根据需要选择
     - Scopes: 勾选 `repo`（全控制私有仓库）
   - 点击 "Generate token" 并**复制保存**

2. **运行推送命令**
   ```bash
   git push -u origin main
   ```
   - Username: `sudonghn-cn`
   - Password: **粘贴上面复制的 Token**（不是 GitHub 密码）

### 🔑 使用 SSH Key（推荐有经验用户）

1. **生成 SSH Key**（如果之前没有生成过）
   ```bash
   ssh-keygen -t ed25519 -C "your_email@example.com"
   ```
   - 按 Enter 接受默认位置
   - 设置密码（可选，按 Enter 跳过）

2. **添加 SSH Key 到 GitHub**
   - 访问 https://github.com/settings/keys
   - 点击 "New SSH key"
   - Title: `TapeInspector`
   - Key: 复制以下命令的输出：
     ```bash
     # Windows PowerShell
     Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub | Set-Clipboard
     # 然后粘贴到 GitHub
     ```
   - 点击 "Add SSH key"

3. **运行推送命令**
   ```bash
   git remote add origin git@github.com:sudonghn-cn/TapeInspector.git
   git push -u origin main
   ```

## 项目内容清单

推送到 GitHub 的文件包括：

```
TapeInspector/
├── __init__.py                    # 包初始化文件
├── config.py                      # 全局配置（180+ 行，30+ 参数）
├── preprocessor.py                # 图像预处理管道（400+ 行）
├── engine.py                      # 异常检测引擎（750+ 行）
│   ├── train() 方法               # 模型训练
│   ├── detect() 方法              # 单图异常检测
│   ├── visualize_detection()      # 可视化（红色轮廓 + PASS/FAIL）
│   ├── monitor_loop()             # 实时监控循环（1秒扫描）
│   └── 对齐方法                   # 模板匹配 + ORB 特征匹配
├── main.py                        # CLI 命令行界面（660+ 行）
│   ├── train 命令                 # 训练模型
│   ├── detect 命令                # 检测单图或批量
│   ├── monitor 命令               # 实时监控
│   └── interactive 命令           # 交互式 REPL
├── quick_start.py                 # 快速开始示例
├── requirements.txt               # Python 依赖
├── README.md                      # 项目文档（500+ 行）
├── ALIGNMENT_GUIDE.md             # 对齐方法说明（300+ 行）
├── GITHUB_PUSH_GUIDE.md           # 本文件
├── push_to_github.py              # Python 推送脚本
├── push_to_github.ps1             # PowerShell 推送脚本
├── .gitignore                     # Git 忽略规则
├── data/                          # 数据目录
│   ├── train/                     # 训练数据
│   └── test/                      # 测试数据
├── models/                        # 训练好的模型
├── results/                       # 检测结果和日志
└── logs/                          # 日志文件
```

## ✨ 核心功能

这个项目包含的功能特性：

- ✅ **图像预处理**：CLAHE、直方图均衡化、高斯模糊
- ✅ **异常检测**：基于 SSIM 的相似度比较 + 统计分析
- ✅ **像素级对齐**：模板匹配（快速）+ ORB 特征匹配（鲁棒）
- ✅ **缺陷可视化**：红色轮廓 + PASS/FAIL 状态显示 + 异常分数
- ✅ **实时监控**：1 秒间隔扫描目录、自动检测新图片
- ✅ **审计日志**：CSV 格式记录所有检测结果
- ✅ **命令行界面**：支持训练、检测、监控、交互式模式

## 📊 项目统计

- **总代码行数**：2000+ 行
- **核心模块**：4 个（config, preprocessor, engine, main）
- **支持命令**：train, detect, monitor, interactive, info, help
- **依赖库**：OpenCV 4.13.0, NumPy 2.4.1, scikit-image
- **Python 版本**：3.12.6+

## 常见问题

### Q: Git 安装在哪里？
**A:** Windows 安装 Git 后，默认在 `C:\Program Files\Git\bin\git.exe`。安装程序会自动添加到 PATH。

### Q: 如何验证 Git 已安装？
**A:** 在 PowerShell 或 CMD 中运行：
```bash
git --version
```

### Q: 如果推送失败怎么办？
**A:** 常见原因和解决方案：

1. **Repository already exists**
   ```bash
   # 删除本地仓库重来
   rm -r .git
   git init
   ```

2. **Authentication failed**
   - 使用 HTTPS Token 方式：https://github.com/settings/tokens
   - 或生成并配置 SSH Key

3. **Permission denied**
   - 确保在 GitHub 上创建了仓库
   - 检查 Token 权限是否包括 `repo` scope

### Q: 如何在推送后更新代码？
**A:** 修改文件后：
```bash
git add --all
git commit -m "Fix: 描述改动"
git push
```

---

## 📞 需要帮助？

如果遇到问题：

1. **检查 Git 状态**
   ```bash
   git status
   git log --oneline
   ```

2. **查看远程配置**
   ```bash
   git remote -v
   ```

3. **重新初始化**
   ```bash
   rm -r .git
   python push_to_github.py
   ```

祝您使用愉快！🎉
