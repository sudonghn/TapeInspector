# TapeInspector - Push to GitHub Script
# 这个脚本将项目推送到 GitHub
# 使用方式: powershell -ExecutionPolicy Bypass -File push_to_github.ps1

param(
    [string]$GitHubToken = "",
    [string]$GitHubUser = "sudonghn-cn",
    [string]$RepoName = "TapeInspector"
)

Write-Host "================================" -ForegroundColor Cyan
Write-Host "TapeInspector - GitHub Push Script" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

# 检查 Git 是否已安装
Write-Host "[1/7] Checking Git installation..." -ForegroundColor Yellow
try {
    $gitVersion = git --version
    Write-Host "✓ $gitVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Git is not installed or not in PATH" -ForegroundColor Red
    Write-Host "  Please install Git from https://git-scm.com/download/win" -ForegroundColor Yellow
    exit 1
}

# 初始化 Git 仓库
Write-Host "[2/7] Initializing Git repository..." -ForegroundColor Yellow
if (Test-Path .git) {
    Write-Host "✓ Git repository already exists" -ForegroundColor Green
} else {
    git init
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Git repository initialized" -ForegroundColor Green
    } else {
        Write-Host "✗ Failed to initialize Git repository" -ForegroundColor Red
        exit 1
    }
}

# 配置用户信息
Write-Host "[3/7] Configuring Git user..." -ForegroundColor Yellow
git config user.name "TapeInspector Admin"
git config user.email "admin@tapeinspector.local"
Write-Host "✓ Git user configured" -ForegroundColor Green

# 添加所有文件
Write-Host "[4/7] Staging files..." -ForegroundColor Yellow
git add --all
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Files staged" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to stage files" -ForegroundColor Red
    exit 1
}

# 创建初始提交
Write-Host "[5/7] Creating initial commit..." -ForegroundColor Yellow
$commitMessage = @"
Initial commit: TapeInspector v1.0 - Industrial tape anomaly detection system

Features:
- Image preprocessing with CLAHE and histogram equalization
- SSIM-based anomaly detection with statistical analysis
- Pixel-level alignment using template matching and ORB features
- Real-time defect visualization with red contours
- Monitoring loop with 1-second interval scanning
- CSV audit trail logging
- Interactive CLI with train/detect/monitor commands

Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
"@

git commit -m $commitMessage
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Initial commit created" -ForegroundColor Green
} else {
    Write-Host "⚠️  No changes to commit or commit failed" -ForegroundColor Yellow
}

# 重命名分支
Write-Host "[6/7] Renaming branch to 'main'..." -ForegroundColor Yellow
try {
    git branch -M main
    Write-Host "✓ Branch renamed to 'main'" -ForegroundColor Green
} catch {
    Write-Host "ℹ️  Branch already named 'main'" -ForegroundColor Blue
}

# 添加远程仓库并推送
Write-Host "[7/7] Setting up GitHub remote and pushing..." -ForegroundColor Yellow
Write-Host ""
Write-Host "Choose an option:" -ForegroundColor Cyan
Write-Host "1. Use GitHub CLI (gh repo create) - Recommended if 'gh' is installed" -ForegroundColor White
Write-Host "2. Manual setup with HTTPS token" -ForegroundColor White
Write-Host "3. Manual setup with SSH" -ForegroundColor White

$option = Read-Host "Select option (1-3)"

switch ($option) {
    "1" {
        Write-Host ""
        Write-Host "Attempting to use GitHub CLI..." -ForegroundColor Yellow
        try {
            $ghVersion = gh --version
            Write-Host "✓ GitHub CLI found: $ghVersion" -ForegroundColor Green
            Write-Host ""
            Write-Host "Creating private repository on GitHub..." -ForegroundColor Yellow
            gh repo create $RepoName --private --source=. --remote=origin --push
            if ($LASTEXITCODE -eq 0) {
                Write-Host ""
                Write-Host "✓ Repository created and code pushed successfully!" -ForegroundColor Green
                Write-Host "  URL: https://github.com/$GitHubUser/$RepoName" -ForegroundColor Green
            } else {
                Write-Host "✗ GitHub CLI push failed" -ForegroundColor Red
                Write-Host "  Try option 2 with a PAT token instead" -ForegroundColor Yellow
            }
        } catch {
            Write-Host "✗ GitHub CLI (gh) not found. Try option 2 instead." -ForegroundColor Red
        }
    }
    "2" {
        Write-Host ""
        Write-Host "Manual HTTPS setup:" -ForegroundColor Yellow
        Write-Host "1. Create a new repository on GitHub:" -ForegroundColor White
        Write-Host "   - Go to https://github.com/new" -ForegroundColor Cyan
        Write-Host "   - Repository name: $RepoName" -ForegroundColor Cyan
        Write-Host "   - Make it PRIVATE" -ForegroundColor Cyan
        Write-Host "   - Do NOT initialize with README" -ForegroundColor Cyan
        Write-Host "   - Click 'Create repository'" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "2. Then run these commands:" -ForegroundColor White
        Write-Host ""
        Write-Host "   git remote add origin https://github.com/$GitHubUser/$RepoName.git" -ForegroundColor Yellow
        Write-Host "   git push -u origin main" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "   When prompted for password, use your GitHub Personal Access Token (PAT):" -ForegroundColor White
        Write-Host "   - Create PAT at: https://github.com/settings/tokens" -ForegroundColor Cyan
        Write-Host "   - Select scopes: repo (full control of private repositories)" -ForegroundColor Cyan
        Write-Host ""
        $setupManually = Read-Host "Would you like to run the commands now? (y/n)"
        if ($setupManually -eq 'y') {
            Write-Host ""
            git remote add origin https://github.com/$GitHubUser/$RepoName.git
            git push -u origin main
        }
    }
    "3" {
        Write-Host ""
        Write-Host "Manual SSH setup:" -ForegroundColor Yellow
        Write-Host "1. Create a new repository on GitHub:" -ForegroundColor White
        Write-Host "   - Go to https://github.com/new" -ForegroundColor Cyan
        Write-Host "   - Repository name: $RepoName" -ForegroundColor Cyan
        Write-Host "   - Make it PRIVATE" -ForegroundColor Cyan
        Write-Host "   - Do NOT initialize with README" -ForegroundColor Cyan
        Write-Host "   - Click 'Create repository'" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "2. Make sure SSH key is configured (if not done before):" -ForegroundColor White
        Write-Host "   - Generate: ssh-keygen -t ed25519 -C 'your_email@example.com'" -ForegroundColor Yellow
        Write-Host "   - Add to GitHub: https://github.com/settings/keys" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "3. Then run these commands:" -ForegroundColor White
        Write-Host ""
        Write-Host "   git remote add origin git@github.com:$GitHubUser/$RepoName.git" -ForegroundColor Yellow
        Write-Host "   git push -u origin main" -ForegroundColor Yellow
        Write-Host ""
        $setupSSH = Read-Host "Would you like to run the commands now? (y/n)"
        if ($setupSSH -eq 'y') {
            Write-Host ""
            git remote add origin git@github.com:$GitHubUser/$RepoName.git
            git push -u origin main
        }
    }
    default {
        Write-Host "Invalid option. Exiting." -ForegroundColor Red
        exit 1
    }
}

Write-Host ""
Write-Host "================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Repository URL: https://github.com/$GitHubUser/$RepoName" -ForegroundColor Green
Write-Host ""
