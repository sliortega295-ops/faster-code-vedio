## 附录：冻结结果后的离线检测敏感性核验

- 原始 summary SHA-256: `fabe44bd2256743fee262b0a0f7cbb91395d904a6005588e63a415198b9dc9d9`。以下独立审计不替换主矩阵；0.5 是对已存 .9-NMS 检测框的二次去重敏感性，不是重新运行 DINO。

| 数量题 / 方法 | 原分 | 原严格 | IoU=.5 分 | IoU=.5 严格 | 正确帧 .5 |
|---|---:|---|---:|---|---:|
| tc_count_0074 / pure-none | 0.000 | False | 0.000 | False | 0/16 |
| tc_count_0074 / direct-qwen | 0.000 | False | 0.000 | False | 0/16 |
| tc_count_0074 / direct-closed | 1.000 | True | 1.000 | True | 16/16 |
| tc_count_0074 / spec-closed | 0.000 | False | 0.000 | False | 0/16 |
| tc_count_0109 / pure-none | 0.000 | False | 0.000 | False | 0/16 |
| tc_count_0109 / direct-qwen | 1.000 | True | 1.000 | True | 16/16 |
| tc_count_0109 / direct-closed | 0.938 | True | 0.938 | True | 15/16 |
| tc_count_0109 / spec-qwen | 0.438 | False | 1.000 | True | 16/16 |
| tc_count_0109 / spec-closed | 1.000 | True | 1.000 | True | 16/16 |
| tc_count_0190 / pure-none | 0.531 | False | 0.531 | False | 1/16 |
| tc_count_0190 / direct-qwen | 0.969 | True | 0.969 | True | 15/16 |
| tc_count_0190 / direct-closed | 0.656 | False | 0.656 | False | 5/16 |
| tc_count_0190 / spec-qwen | 0.500 | False | 0.500 | False | 0/16 |
| tc_count_0190 / spec-closed | 1.000 | True | 1.000 | True | 16/16 |
| tc_count_0170 / pure-none | 0.438 | False | 0.438 | False | 3/16 |
| tc_count_0170 / direct-qwen | 0.969 | True | 0.969 | True | 15/16 |
| tc_count_0170 / direct-closed | 0.906 | True | 0.906 | True | 13/16 |
| tc_count_0170 / spec-closed | 0.500 | False | 0.500 | False | 0/16 |

### 运动身份敏感性（不改判）
| 题目 / 方法 | 首框跨类 IoU | 首帧缺失 | 原分 | 身份审计 |
|---|---:|---|---:|---|
| tc_motion_0113 / pure-none | — | 无 | 0.000 | 有效 |
| tc_motion_0113 / direct-closed | — | 无 | 0.390 | 有效 |
| tc_motion_0113 / spec-qwen | — | 无 | 0.008 | 有效 |
| tc_motion_0113 / spec-closed | — | 无 | 0.402 | 有效 |
| tc_motion_0163 / pure-none | — | tennis ball | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0163 / direct-qwen | — | tennis ball | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0163 / direct-closed | — | 无 | 0.506 | 有效 |
| tc_motion_0163 / spec-qwen | — | tennis ball | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0163 / spec-closed | — | tennis ball | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0007 / pure-none | 0.000 | 无 | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0007 / direct-qwen | 0.000 | 无 | 0.129 | 有效 |
| tc_motion_0007 / direct-closed | 0.000 | 无 | 0.367 | 不可确证（不重新赋分） |
| tc_motion_0007 / spec-qwen | 0.000 | 无 | 0.154 | 有效 |
| tc_motion_0007 / spec-closed | 0.000 | 无 | 0.649 | 有效 |
| tc_motion_0194 / pure-none | 0.076 | 无 | 0.000 | 有效 |
| tc_motion_0194 / direct-closed | 0.972 | 无 | 0.134 | 不可确证（不重新赋分） |
| tc_motion_0194 / spec-qwen | 0.000 | 无 | 0.303 | 有效 |
| tc_motion_0194 / spec-closed | 0.974 | 无 | 0.161 | 不可确证（不重新赋分） |

原冻结指标、Gate 决策及所有生成/评测回执保持不变。跨类别匹配和重新检测将在独立 P6 校准口径评估。
