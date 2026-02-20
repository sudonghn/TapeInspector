# TapeInspector v2.0 Quick Start

**🎯 Goal**: Run full v2.0 pipeline (traditional + CNN detection) on your real data

## ⚡ Quick Test (2 options)

### Option A: Automatic (Recommended)
```powershell
powershell -ExecutionPolicy Bypass -File .\run_all_v2.ps1
```
✓ Trains both traditional + CNN models
✓ Runs hybrid detection on all test images  
✓ Auto-generates report
✓ Lists all results

**Time**: ~5-10 minutes (depending on image count)

---

### Option B: Manual Commands
```powershell
# 1. Activate environment
.\.venv\Scripts\Activate.ps1

# 2. Train with CNN
python main.py train --use_cnn

# 3. Detect with CNN + auto-report
python main.py detect --batch_dir data/test --use_cnn --save_result
```

---

## 📊 After Running

### Check Results
```
results/DETECTION_REPORT.md  ← Main summary (open in editor/browser)
results/test_001/heatmap.png  ← Visualization of detection
results/test_002/result.txt   ← Detailed metadata
... (one folder per image)
```

### What to Look For

**DETECTION_REPORT.md:**
- ✅ Pass/Fail counts (goal: > 50% PASS rate)
- ✅ Anomaly score distribution
- ✅ CNN error metrics
- ✅ Automatic diagnosis & recommendations

---

## 🔍 Common Scenarios

### ✅ Good: 60-80% PASS rate
- System is working well
- Few false positives (shadows/lighting no longer causing issues)
- Real defects still detected

### ⚠️ Moderate: 30-60% PASS rate  
- Some improvement from v1.1
- May need threshold tuning
- Check heatmaps for systematic patterns

### ❌ Poor: < 30% PASS rate
- Check DETECTION_REPORT.md for diagnostics
- Common issues:
  - Training data mismatch
  - Insufficient good samples
  - Real defects in test set

---

## 📝 Key Changes from v1.1

| Aspect | v1.1 | v2.0 |
|--------|------|------|
| Detection | SSIM only | SSIM + CNN |
| Lighting Robustness | ⚠️ Sensitive | ✅ Robust |
| Report | Manual | ✅ Auto-generated |
| Hybrid Scoring | ❌ No | ✅ Yes (conservative OR logic) |
| Runtime | Fast | Normal (CNN adds 2-5x per image) |

---

## 🛠️ If Issues Occur

### "PyTorch not installed"
```powershell
pip install torch torchvision
```

### "CNN model not found during detection"
- Make sure to train with `--use_cnn` flag first
- Check `models/cnn_autoencoder_model.pt` exists

### "Still 100% FAIL rate"
1. Check `results/test_XXX/heatmap.png` - look for systematic red patterns
2. Review `DETECTION_REPORT.md` → "诊断与建议" (Diagnostics & Recommendations)
3. May need to adjust thresholds or collect more training data

---

## 📞 Next Steps

After running, please provide:
1. Screenshot or text of `DETECTION_REPORT.md` summary
2. PASS/FAIL count
3. Any heatmap images showing problems (if available)
4. Python console output (copy-paste relevant parts)

---

**Ready? Run this now:**
```powershell
powershell -ExecutionPolicy Bypass -File .\run_all_v2.ps1
```
