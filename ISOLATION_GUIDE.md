# TapeInspector - 代码与数据隔离方案

## 概述

TapeInspector 采用**代码与数据完全隔离**的设计：

- ✅ **上传到 GitHub**: Python 源代码、文档、配置文件、脚本
- ❌ **不上传到 GitHub**: 训练图片、测试图片、生成的模型、检测结果、日志文件

这样做的好处：
- GitHub 仓库保持小体积和快速克隆
- 敏感的工业检测数据不会暴露
- 团队成员可以用自己的本地数据训练和测试
- 便于版本控制和代码协作

---

## 目录结构说明

### 上传到 GitHub 的文件

```
TapeInspector/
├── __init__.py                      [✅ 上传] 包初始化
├── config.py                        [✅ 上传] 全局配置（180+ 行）
├── preprocessor.py                  [✅ 上传] 图像预处理（400+ 行）
├── engine.py                        [✅ 上传] 异常检测引擎（750+ 行）
├── main.py                          [✅ 上传] CLI 界面（660+ 行）
├── quick_start.py                   [✅ 上传] 快速开始示例
├── requirements.txt                 [✅ 上传] Python 依赖列表
├── .gitignore                       [✅ 上传] Git 忽略规则
├── README.md                        [✅ 上传] 项目文档（500+ 行）
├── ALIGNMENT_GUIDE.md               [✅ 上传] 对齐方法说明（300+ 行）
├── GITHUB_PUSH_GUIDE.md             [✅ 上传] GitHub 推送指南
├── QUICK_GITHUB_PUSH.md             [✅ 上传] 快速推送说明
├── ISOLATION_GUIDE.md               [✅ 上传] 本文件 - 数据隔离说明
├── push_to_github.py                [✅ 上传] Python 推送脚本
├── push_to_github.ps1               [✅ 上传] PowerShell 推送脚本
└── install_and_push.ps1             [✅ 上传] 一键安装推送脚本
```

### 保留在本地的目录（不上传）

```
TapeInspector/
├── data/
│   ├── train/                       [❌ 不上传] 训练图片
│   │   ├── .gitkeep                 [✅ 上传] 占位符（保持目录结构）
│   │   ├── tape_001.jpg             [❌ 本地]
│   │   ├── tape_002.jpg             [❌ 本地]
│   │   └── ...
│   └── test/                        [❌ 不上传] 测试图片
│       ├── .gitkeep                 [✅ 上传] 占位符（保持目录结构）
│       ├── test_001.jpg             [❌ 本地]
│       ├── test_002.jpg             [❌ 本地]
│       └── ...
├── models/                          [❌ 不上传] 训练好的模型
│   ├── .gitkeep                     [✅ 上传] 占位符（保持目录结构）
│   ├── mean_image.npy               [❌ 本地] 训练后生成
│   ├── std_dev_image.npy            [❌ 本地] 训练后生成
│   └── metadata.json                [❌ 本地] 训练后生成
├── results/                         [❌ 不上传] 检测结果
│   ├── .gitkeep                     [✅ 上传] 占位符
│   ├── monitoring/                  [❌ 不上传] 实时监控结果
│   │   ├── .gitkeep                 [✅ 上传] 占位符
│   │   ├── image_001_result.jpg     [❌ 本地]
│   │   ├── image_001_heatmap.jpg    [❌ 本地]
│   │   └── ...
│   ├── log.csv                      [❌ 本地] 检测日志
│   └── ...
└── logs/                            [❌ 不上传] 日志文件
    ├── .gitkeep                     [✅ 上传] 占位符
    ├── tapeinspector.log            [❌ 本地]
    └── ...
```

---

## 工作流程说明

### 1. 初始化和克隆

```bash
# 从 GitHub 克隆代码（只有源代码）
git clone https://github.com/sudonghn-cn/TapeInspector.git
cd TapeInspector

# 安装依赖
pip install -r requirements.txt

# 项目结构自动创建（目录 + .gitkeep 文件）
# data/train/, data/test/, models/, results/, logs/ 都已存在
```

### 2. 准备数据（本地操作）

```bash
# 放置您的训练图片
copy C:\your\training\images\*.jpg data\train\

# 放置您的测试图片
copy C:\your\testing\images\*.jpg data\test\
```

### 3. 训练模型（本地操作）

```bash
# 使用本地数据训练
python main.py train --data_dir data/train

# 生成的模型文件存储在本地
# models/mean_image.npy
# models/std_dev_image.npy
# models/metadata.json
```

### 4. 检测和监控（本地操作）

```bash
# 检测单张图片
python main.py detect --image data/test/image.jpg

# 实时监控（生成的结果保存本地）
python main.py monitor --watch_dir data/test --interval 1.0

# 结果文件存储在本地
# results/log.csv (检测日志)
# results/monitoring/*.jpg (可视化结果)
```

### 5. 更新代码到 GitHub（代码更新）

```bash
# 修改 Python 代码、文档等
# 数据文件变化会被自动忽略

git add --all
git commit -m "Update: improve anomaly detection accuracy"
git push

# 只有代码文件会被推送，数据文件被自动排除
```

---

## .gitignore 规则详解

```gitignore
# 数据文件 - 完全排除
data/train/*           # 排除所有训练图片
data/test/*            # 排除所有测试图片
!data/train/.gitkeep   # 但保留目录占位符
!data/test/.gitkeep    # 但保留目录占位符

# 模型文件 - 完全排除
models/*.npy           # 排除 NumPy 数组文件
models/*.json          # 排除元数据文件
!models/.gitkeep       # 但保留目录占位符

# 结果文件 - 完全排除
results/**/*           # 排除所有子目录和文件
!results/.gitkeep      # 但保留目录占位符
!results/monitoring/.gitkeep  # 但保留监控子目录占位符

# 日志文件 - 完全排除
logs/**/*              # 排除所有日志文件
!logs/.gitkeep         # 但保留目录占位符
```

---

## 常见场景

### 场景 1：多个团队成员

```bash
# 成员 A 克隆项目
git clone https://github.com/sudonghn-cn/TapeInspector.git
cd TapeInspector

# 成员 A 用自己的数据训练
cp /path/to/member_a_data/* data/train/
python main.py train --data_dir data/train
# 生成 models/mean_image.npy（本地保存，不上传）

# 成员 B 克隆项目
git clone https://github.com/sudonghn-cn/TapeInspector.git
cd TapeInspector

# 成员 B 用自己的数据训练
cp /path/to/member_b_data/* data/train/
python main.py train --data_dir data/train
# 生成自己的 models/mean_image.npy（本地保存，不上传）

# 两人都用各自的本地模型，互不影响
# GitHub 上只有代码变化
```

### 场景 2：生产和开发分离

```bash
# 生产服务器
git clone https://github.com/sudonghn-cn/TapeInspector.git
cd TapeInspector
# 放置生产数据
cp /production/inspection/images/* data/train/
python main.py train --data_dir data/train

# 开发电脑
git clone https://github.com/sudonghn-cn/TapeInspector.git
cd TapeInspector
# 放置开发测试数据
cp /local/test/images/* data/train/
python main.py train --data_dir data/train

# 代码同步，数据独立
```

### 场景 3：备份和恢复

```bash
# 备份本地数据（定期）
7z a -t7z TapeInspector_data_backup_%date%.7z data/ models/ results/

# 即使 GitHub 仓库出问题，本地数据和模型完全独立
# Git 仓库可以重新初始化，本地数据不受影响
```

---

## 检查 Git 状态

### 查看哪些文件会被上传

```bash
# 显示所有将要提交的文件
git status

# 显示文件详细信息
git ls-files

# 验证数据文件被忽略
git check-ignore -v data/train/*
git check-ignore -v models/*.npy
git check-ignore -v results/*
```

### 输出示例

```
On branch main
Changes to be committed:
  new file:   config.py
  new file:   preprocessor.py
  new file:   engine.py
  new file:   main.py
  modified:   README.md
  new file:   data/train/.gitkeep
  new file:   models/.gitkeep
  
Untracked files:
  data/train/image_001.jpg   (will be ignored)
  data/test/image_002.jpg    (will be ignored)
  models/mean_image.npy      (will be ignored)
  results/log.csv            (will be ignored)
```

---

## 安全性考虑

✅ **好处**：
- 敏感的工业检测数据不会上传到云端
- 只有代码逻辑在 GitHub 上公开
- 数据访问权限独立控制
- 便于 GDPR/数据保护合规

❌ **注意**：
- 每个开发者都需要自己准备训练数据
- 不能通过 Git 同步数据（需要其他机制如 S3、FTP 等）
- 新成员需要单独获得数据访问权限

---

## 推荐的数据管理方式

### 方法 1：Network Storage (推荐用于团队)

```bash
# 在网络存储上维护数据
# 例如：NAS, Samba Share, cloud storage

# 开发电脑：挂载网络存储
net use Z: \\server\tapeinspector_data /persistent:yes

# 创建符号链接（Windows）
mklink /d data Z:\TapeInspector\data

# 或手动复制
robocopy Z:\TapeInspector\data data /mir
```

### 方法 2：Cloud Storage (推荐用于单人)

```bash
# 使用 OneDrive, Google Drive, Dropbox 等

# 配置同步目录
# 例如 OneDrive 已自动同步到 C:\Users\YourName\OneDrive

# 创建符号链接
mklink /d data "C:\Users\YourName\OneDrive\TapeInspector_data"
```

### 方法 3：Database/Server

```bash
# 更复杂的场景：用专用服务器管理数据
# API 或本地缓存机制
```

---

## 故障排除

### 问题 1：误上传了数据文件

```bash
# 如果意外上传了数据文件，可以移除：
git rm --cached data/train/*.jpg
git commit -m "Remove training data from git tracking"

# 然后更新 .gitignore 确保以后不会上传
```

### 问题 2：克隆后目录不存在

```bash
# .gitkeep 文件确保目录被保留
# 如果目录缺失，手动创建
mkdir -p data/train data/test models results/monitoring logs
```

### 问题 3：检查文件是否被正确忽略

```bash
# 验证特定文件是否在忽略列表中
git check-ignore -v data/train/image.jpg

# 如果输出显示规则，表示被正确忽略
# 如果没有输出，表示文件未被忽略（检查 .gitignore）
```

---

## 总结

| 类型 | 位置 | GitHub | 说明 |
|------|------|--------|------|
| **代码** | config.py, main.py 等 | ✅ 上传 | 核心逻辑 |
| **文档** | README.md, *.md | ✅ 上传 | 说明和指南 |
| **配置** | requirements.txt, .gitignore | ✅ 上传 | 环境配置 |
| **脚本** | push_to_github.py 等 | ✅ 上传 | 辅助脚本 |
| **训练数据** | data/train/*.jpg | ❌ 本地 | 敏感工业数据 |
| **测试数据** | data/test/*.jpg | ❌ 本地 | 敏感工业数据 |
| **模型** | models/*.npy | ❌ 本地 | 训练生成 |
| **结果** | results/*.csv, *.jpg | ❌ 本地 | 检测生成 |
| **日志** | logs/*.log | ❌ 本地 | 运行时生成 |

这样的设计确保了：
- 📦 **轻量化**: GitHub 仓库只有源代码，克隆速度快
- 🔒 **安全性**: 敏感数据不在云端
- 👥 **团队协作**: 多人可以用各自的数据训练
- 🔄 **易于维护**: 代码版本管理清晰

祝您使用愉快！🚀
