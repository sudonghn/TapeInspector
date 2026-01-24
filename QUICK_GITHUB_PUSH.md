# 快速推送到 GitHub 指南

## 一键安装和推送（推荐）

您已生成了 GitHub Token，现在只需运行一个脚本即可完成 Git 安装和代码推送。

### 步骤 1：以管理员身份打开 PowerShell

1. 按 `Win + X`，选择 **Windows PowerShell (管理员)** 或 **Terminal (管理员)**
2. 或者在搜索栏输入 `PowerShell`，右键选择 **以管理员身份运行**

### 步骤 2：运行推送脚本

在 PowerShell 中粘贴并执行以下命令：

```powershell
cd c:\Users\Administrator\PycharmProjects\TapeInspector
powershell -ExecutionPolicy Bypass -File install_and_push.ps1
```

**脚本会自动执行以下操作：**
1. ✅ 检查 Git 是否已安装
2. ✅ 如未安装，通过 winget 或 Chocolatey 自动安装
3. ✅ 初始化本地 Git 仓库
4. ✅ 配置 Git 用户信息
5. ✅ 暂存所有项目文件
6. ✅ 创建首个提交
7. ✅ **使用您的 Token 自动推送到 GitHub**

### 预期结果

运行完成后，您会看到：

```
======================================================================
SUCCESS! CODE PUSHED TO GITHUB
======================================================================

Repository URL: https://github.com/sudonghn-cn/TapeInspector
Repository Type: Private
Branch: main

Your TapeInspector project is now backed up on GitHub!
```

### ⚠️ 如果遇到问题

**问题 1：PowerShell 执行策略错误**
```
无法加载文件 install_and_push.ps1，因为在此系统上禁止运行脚本
```
**解决方案：** 使用上面给出的完整命令（包含 `-ExecutionPolicy Bypass`）

**问题 2：权限不足**
```
拒绝访问
```
**解决方案：** 以管理员身份运行 PowerShell（右键 → 以管理员身份运行）

**问题 3：Winget/Chocolatey 安装失败**
- 脚本会提示手动安装 Git
- 访问 https://git-scm.com/download/win
- 下载并运行安装程序（选择默认选项）
- 重启 PowerShell，再运行脚本

**问题 4：Token 已过期或无效**
- 访问 https://github.com/settings/tokens
- 确认您的 Token 仍然有效
- 编辑脚本中的 Token 值（行：`param([string]$Token = "...")`）

---

## 手动方式（如果脚本失败）

如果一键脚本失败，您可以手动执行这些命令：

```powershell
# 进入项目目录
cd c:\Users\Administrator\PycharmProjects\TapeInspector

# 初始化 Git
git init

# 配置用户
git config user.name "TapeInspector Admin"
git config user.email "admin@tapeinspector.local"

# 添加和提交
git add --all
git commit -m "Initial commit: TapeInspector v1.0"

# 重命名分支
git branch -M main

# 添加远程
git remote add origin https://github.com/sudonghn-cn/TapeInspector.git

# 使用 Token 推送（替换 YOUR_TOKEN）
git push -u origin main
```

当提示输入凭证时：
- **用户名：** `sudonghn-cn`
- **密码：** 粘贴您的 GitHub Token

---

## 已包含的文件

推送到 GitHub 的项目包括：

```
TapeInspector/
├── config.py                  # 全局配置（180+ 行）
├── preprocessor.py            # 图像预处理（400+ 行）
├── engine.py                  # 异常检测引擎（750+ 行）
│   ├── SSIM 比较
│   ├── 像素级对齐（模板匹配 + ORB 特征）
│   ├── 红色轮廓缺陷可视化
│   └── PASS/FAIL 状态和异常分数显示
├── main.py                    # CLI 界面（660+ 行）
│   ├── train 命令
│   ├── detect 命令（单图/批量）
│   ├── monitor 命令（实时监控，1秒扫描）
│   ├── interactive 命令
│   └── CSV 审计日志
├── quick_start.py             # 快速开始示例
├── requirements.txt           # Python 依赖
├── README.md                  # 项目文档（500+ 行）
├── ALIGNMENT_GUIDE.md         # 对齐方法说明（300+ 行）
├── GITHUB_PUSH_GUIDE.md       # GitHub 推送指南
├── install_and_push.ps1       # 一键安装推送脚本（本文件）
└── .gitignore                 # Git 忽略规则
```

---

## 成功后的下一步

推送完成后，您可以：

1. **访问您的仓库**
   ```
   https://github.com/sudonghn-cn/TapeInspector
   ```

2. **克隆项目到其他电脑**
   ```powershell
   git clone https://github.com/sudonghn-cn/TapeInspector.git
   cd TapeInspector
   pip install -r requirements.txt
   python main.py --help
   ```

3. **推送更新**
   ```powershell
   git add --all
   git commit -m "Your commit message"
   git push
   ```

---

**祝您使用愉快！** 如有问题，请参考 `GITHUB_PUSH_GUIDE.md` 了解更多信息。
