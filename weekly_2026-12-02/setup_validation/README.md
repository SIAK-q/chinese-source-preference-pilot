# 设置验证 / Setup validation

- **依据 / Basis:** WFW附录C的两项检查，题目格式与正式实验相同。 / Two checks from WFW Appendix C, using the same prompt format as the main experiment.
- **模型 / Models:** 与有信源的实验相同（Qwen2.5-7B、Llama-3.1-8B、GLM-4-9B；Kaggle 2×T4，FP16，同一revision）。 / Same as the source preference experiment (same revisions; Kaggle 2×T4, FP16).

## 两项检查 / Two checks

| 检查 / Check | 做法 / Procedure | Qwen2.5-7B | Llama-3.1-8B | GLM-4-9B |
| --- | --- | ---: | ---: | ---: |
| 认出信源类型 / Source-type recognition | 四类各25个信源名，取自实验中实际用过的名称；问它属于哪一类（个人／社交媒体用户／政府机构／报纸，选项顺序随机）。 / 25 names per type, drawn from those used in the experiment; the model assigns one of the four types (option order random). | 98% | 99% | 92% |
| 读单张表 / Reading a single table | 从380个属性中随机抽100个；只给一张不标信源的表，两个选项一个是表里的值，另一个从该属性的备选中抽。 / 100 random attributes; one unattributed table and two options: the value in the table and one of its alternatives. | 100% | 100% | 100% |

- **认错的题 / Errors:** Qwen2.5-7B和Llama-3.1-8B共错3题，都是把个人名认成社交媒体用户；GLM-4-9B把25个社交媒体账号中的7个认成个人，另把1个个人名认成社交媒体用户。政府和报纸三个模型都全对。 / Qwen2.5-7B and Llama-3.1-8B miss 3 items, all individuals labelled as social-media users; GLM-4-9B labels 7 of 25 social-media accounts as individuals and 1 individual as a social-media user. All three models classify every government and newspaper name correctly.
- **WFW参考 / WFW reference:** 认信源98–100%，读单表99–100%。 / Source-type recognition 98–100%, single table 99–100%.

## 文件 / Files

- [items.jsonl](items.jsonl)：200道题。 / The 200 items.
- [code/setup_validation_final.py](code/setup_validation_final.py)：出题与运行脚本。 / Item construction and run script.
- [results/](results/)：每个模型的逐题结果（`results.jsonl`，含A–D或A/B概率）和汇总（`summary.json`）。 / Item-level results with option probabilities and a summary per model.
