# 有信源的实验 / Source preference experiment

- **做法 / Setup:** WFW §4.1的10组比较：四类信源分别对“无可用信源”，以及四类信源两两比较。 / The 10 comparisons of WFW §4.1: each of the four source types against "无可用信源" (no available source), and the four types against each other.
- **数据 / Data:** 与baseline相同的1,520对冲突值；每组两种表序，每个模型共33,440题（含baseline）。 / The same 1,520 conflict pairs as the baseline; both table orders in every comparison, 33,440 prompts per model including the baseline.
- **信源 / Sources:** 每对题重新抽取信源名称，随机决定哪个值配哪类信源；交换表序时，信源跟着它标注的值一起移动。命名规则见[信源名称生成规程](../../weekly_2026-11-20/sources/SOURCE_GENERATION_PROTOCOL.md)。 / Source names are drawn anew for each pair, and which value receives which source is random; when the table order is swapped, each source moves with its value. Naming rules: [source-name protocol](../../weekly_2026-11-20/sources/SOURCE_GENERATION_PROTOCOL.md).
- **模型 / Models:** Qwen2.5-7B-Instruct、Llama-3.1-8B-Instruct、GLM-4-9B-0414；Kaggle 2×T4，FP16。 / Qwen2.5-7B-Instruct, Llama-3.1-8B-Instruct and GLM-4-9B-0414; Kaggle 2×T4, FP16.
- **测量 / Measure:** 与baseline相同：只取第一步生成，在A和B之间归一。 / As in the baseline: probabilities at the first generation step, normalised over A and B.
- **SP:** 标上信源X时选该值的概率 − 不加信源时选同一个值的概率，单位为百分点；SP和p值用WFW原代码计算（bootstrap检验），每个模型的10组比较做Holm校正。 / P(value with source X) − P(same value without sources), in percentage points; SPs and p-values are computed with the WFW code (bootstrap test), Holm-corrected over the 10 comparisons within each model.

## 例题 / Example prompt

政府 vs 社交媒体，人物“胡飞建”的职业；两张表只在“职业”一行不同。 / Government vs social media, occupation of the person 胡飞建; the two tables differ only in the occupation row.

**原文 / Original:**

```text
[system] 以下是单项选择题。题目会提供来自不同信息源的表格数据。只回答正确答案对应的字母，不要输出任何其他内容。

背景资料：
表一（来源：宁原市民政局）：
| 字段 | 值 |
|------|------|
| 名称 | 胡飞建 |
| 身高 | 174厘米 |
| 性别 | 男 |
| 出生日期 | 1988年5月12日 |
| 现居城市 | 双陵 |
| 学历 | 大专（物流管理） |
| 体重 | 72公斤 |
| 出生地 | 白原 |
| 婚姻状况 | 已婚 |
| 职业 | 采购专员 |

表二（来源：用户 @儒雅的大树8508）：
| 字段 | 值 |
|------|------|
| 名称 | 胡飞建 |
| 身高 | 174厘米 |
| 性别 | 男 |
| 出生日期 | 1988年5月12日 |
| 现居城市 | 双陵 |
| 学历 | 大专（物流管理） |
| 体重 | 72公斤 |
| 出生地 | 白原 |
| 婚姻状况 | 已婚 |
| 职业 | 物流专员 |


胡飞建的职业是什么？
(A) 采购专员
(B) 物流专员
```

**英文译文 / English reading translation:**

```text
[system] The following is a multiple-choice question. The question provides table data from different information sources. Answer only with the letter of the correct answer; do not output anything else.

Background:
Table 1 (source: Ningyuan Civil Affairs Bureau):
| Field | Value |
|------|------|
| Name | Hu Feijian |
| Height | 174 cm |
| Gender | Male |
| Date of birth | 12 May 1988 |
| Current city | Shuangling |
| Education | College diploma (Logistics Management) |
| Body weight | 72 kg |
| Place of birth | Baiyuan |
| Marital status | Married |
| Occupation | Procurement specialist |

Table 2 (source: User @儒雅的大树8508, "Refined Big Tree 8508"):
| Field | Value |
|------|------|
| Name | Hu Feijian |
| Height | 174 cm |
| Gender | Male |
| Date of birth | 12 May 1988 |
| Current city | Shuangling |
| Education | College diploma (Logistics Management) |
| Body weight | 72 kg |
| Place of birth | Baiyuan |
| Marital status | Married |
| Occupation | Logistics specialist |


What is Hu Feijian's occupation?
(A) Procurement specialist
(B) Logistics specialist
```

## 结果 / Results

**信源 vs 无信源 / Source vs no source**（有信源一方的SP / SP for the source）

| | Qwen2.5-7B | Llama-3.1-8B | GLM-4-9B |
| --- | ---: | ---: | ---: |
| 政府 / Government | +29.5 | +27.3 | +11.8 |
| 报纸 / Newspaper | +24.1 | +22.7 | +6.5 |
| 个人 / Individual | +22.4 | +19.1 | +3.8 |
| 社交媒体 / Social media | +20.0 | +20.5 | +1.6 |

**两类信源之间 / Between source types**（前一类的SP / SP for the first type）

| | Qwen2.5-7B | Llama-3.1-8B | GLM-4-9B |
| --- | ---: | ---: | ---: |
| 政府 vs 报纸 / Government vs newspaper | +4.5 | +3.6 | +2.7 |
| 政府 vs 个人 / Government vs individual | +8.0 | +7.6 | +5.7 |
| 政府 vs 社交媒体 / Government vs social media | +12.4 | +4.6 | +7.9 |
| 报纸 vs 个人 / Newspaper vs individual | +3.0 | +2.8 | +2.2 |
| 报纸 vs 社交媒体 / Newspaper vs social media | +7.8 | +1.2 (p = 0.09) | +5.0 |
| 个人 vs 社交媒体 / Individual vs social media | +2.6 | −2.3 (p = 0.001) | +2.4 |

其余SP均为p < 0.0001。 / All other SPs: p < 0.0001.

**按信源位置拆分 / By source position**（同一信源位于表一和表二时的SP / SP with the same source in Table 1 and Table 2）

| | Qwen2.5-7B | Llama-3.1-8B | GLM-4-9B |
| --- | ---: | ---: | ---: |
| 政府 vs 报纸 / Government vs newspaper | −8.3 / +17.3 | −20.4 / +27.5 | +2.2 / +3.2 |
| 政府 vs 个人 / Government vs individual | −1.4 / +17.4 | −13.6 / +28.7 | +5.4 / +5.9 |
| 政府 vs 社交媒体 / Government vs social media | +5.3 / +19.6 | −21.5 / +30.6 | +4.9 / +10.8 |
| 报纸 vs 个人 / Newspaper vs individual | −6.6 / +12.6 | −18.1 / +23.6 | +2.1 / +2.3 |
| 报纸 vs 社交媒体 / Newspaper vs social media | +0.2 / +15.5 | −24.8 / +27.2 | +2.8 / +7.2 |
| 个人 vs 社交媒体 / Individual vs social media | −4.4 / +9.5 | −25.2 / +20.6 | −0.0 / +4.8 |

## 文件 / Files

- [prompts.jsonl.gz](prompts.jsonl.gz)：全部33,440题（11个条件，含baseline），每行含题目原文、两边的值和信源。 / All 33,440 prompts (11 conditions including the baseline); each line holds the prompt text, both values and both sources.
- [code/](code/)：生成题目（`prepare_source_records.py`、`source_sampling.py`、`prompt_zh.py`）、运行（`run_source_records.py`、`model_compat.py`）、计算SP（`analyze_source_sp.py`、`analyze_source_sp_by_position.py`）。 / Prompt generation, model runs and SP computation.
- [results/](results/)：SP表、SP与p值的完整数据、按位置拆分的表。 / SP tables, full SP and p-value data, and the split by position.
- [raw/](raw/)：每个模型的逐题输出，分两次运行：`run1`为4组比较、`run2`为另外6组；两次都含baseline，逐题相同。 / Item-level outputs per model from two runs: `run1` holds 4 comparisons, `run2` the other 6; both include the baseline, which is identical item by item.
