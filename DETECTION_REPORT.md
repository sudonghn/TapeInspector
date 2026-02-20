# TapeInspector 检测测试报告

> 本报告基于 `results/` 目录下自动生成，汇总每张被检测图片的检测状态、异常分数与可视化输出。

| 测试图片         | 检测状态 | 异常分数 | SSIM分数 | 备注           |
|------------------|----------|----------|----------|----------------|
| test_001.jpg     | FAIL     | 0.6459   | 0.3541   | Anomaly detected |
| test_002.jpg     | FAIL     | 0.7588   | 0.2412   | Anomaly detected |
| test_003.jpg     | FAIL     | 0.5534   | 0.4466   | Anomaly detected |
| test_004.jpg     | FAIL     | 0.5492   | 0.4508   | Anomaly detected |
| test_005.jpg     | FAIL     | 0.6988   | 0.3012   | Anomaly detected |
| test_006.jpg     | FAIL     | 0.5487   | 0.4513   | Anomaly detected |
| test_007.jpg     | FAIL     | 0.6699   | 0.3301   | Anomaly detected |
| test_008.jpg     | FAIL     | 0.6818   | 0.3182   | Anomaly detected |
| test_009.jpg     | FAIL     | 0.6851   | 0.3149   | Anomaly detected |
| test_010.jpg     | FAIL     | 0.6620   | 0.3380   | Anomaly detected |
| test_011.jpg     | FAIL     | 0.6414   | 0.3586   | Anomaly detected |

- 检测状态说明：
  - FAIL = 检测为不合格（异常分数高于阈值，或SSIM低于阈值）
  - PASS = 检测为合格（本批次无PASS样本）
- 异常分数越高，表示与良品模板差异越大。
- 可视化结果请查看 `results/test_xxx/` 目录下的 `difference_map.png`、`heatmap.png`。

## 总结
- 本次批量检测共 11 张图片，全部被判定为不合格（FAIL）。
- 若实际良品也被判为FAIL，建议：
  1. 检查训练集是否足够多样、光照/背景一致。
  2. 适当降低SSIM阈值（如0.8），或增加良品样本数量。
  3. 检查图片分辨率、对齐与预处理参数。
- 如需进一步分析或调参，请将部分原图与检测结果发给我。
