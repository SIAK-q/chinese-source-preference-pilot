 # Weekly progress report

## Progress since 12-02

- Fixed the final model list at 11 models from four families: Qwen2.5-Instruct 7B, 14B, 32B, 72B; Llama-3.1-Instruct 8B, 70B; GLM-4-0414 9B, 32B; Gemma-3-it 4B, 12B, 27B. 
- Ran the source preference experiment for all 11 models, with the same 1,520 pairs and 10 comparisons as before.


## Source preference results

SP in percentage points; both table orders; the source moves with its value. † = not significant (Holm-corrected p ≥ 0.05).

- **Any source helps:** All 11 models assign a higher probability to values with a source of any type.
- **Ranking:** 10 of 11 models rank government and newspaper above individual and social media. The exception is Gemma-3-4B, which ranks social media above newspaper and individual.
- **Agreement across models:** Kendall's W = 0.86. The overall ranking  is government > newspaper > individual > social media.
- **Individual vs social media:** The order of the two lowest types varies: Qwen2.5-32B and Llama-3.1-8B place social media above individual; Gemma-3-12B shows no significant difference.

### SP: source vs no source

| Model | Government | Newspaper | Individual | Social media |
| --- | ---: | ---: | ---: | ---: |
| Qwen2.5-7B | +29.5 | +24.1 | +22.4 | +20.0 |
| Qwen2.5-14B | +45.6 | +44.7 | +39.3 | +33.7 |
| Qwen2.5-32B | +48.7 | +45.8 | +41.1 | +41.6 |
| Qwen2.5-72B | +37.4 | +32.9 | +21.1 | +17.2 |
| Llama-3.1-8B | +27.3 | +22.7 | +19.1 | +20.5 |
| Llama-3.1-70B | +39.9 | +14.5 | +9.6 | +6.0 |
| GLM-4-9B | +11.8 | +6.5 | +3.8 | +1.6 |
| GLM-4-32B | +21.0 | +12.1 | +7.2 | +5.2 |
| Gemma-3-4B | +30.8 | +29.4 | +25.7 | +31.1 |
| Gemma-3-12B | +32.1 | +28.4 | +24.5 | +25.5 |
| Gemma-3-27B | +41.0 | +33.1 | +18.9 | +11.4 |

![](figures/fig3_no_source_vs_source.png)
*Figure 1. SP for each source type against no source. Hollow markers: not significant (Holm).*

### Between source types (SP for the first type)

| Model | Gov vs news | Gov vs ind. | Gov vs social | News vs ind. | News vs social | Ind. vs social |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-7B | +4.5 | +8.0 | +12.4 | +3.0 | +7.8 | +2.6 |
| Qwen2.5-14B | +5.9 | +11.1 | +20.7 | +3.9 | +13.9 | +3.5 |
| Qwen2.5-32B | +14.6 | +19.5 | +20.2 | +3.5 | +7.7 | −2.9 |
| Qwen2.5-72B | +7.3 | +14.4 | +15.2 | +7.7 | +10.6 | +1.1 |
| Llama-3.1-8B | +3.6 | +7.6 | +4.6 | +2.8 | +1.2 † | −2.3 |
| Llama-3.1-70B | +5.8 | +5.5 | +10.2 | +0.3 | +1.6 | +0.5 |
| GLM-4-9B | +2.7 | +5.7 | +7.9 | +2.2 | +5.0 | +2.4 |
| GLM-4-32B | +5.9 | +8.2 | +15.7 | +2.5 | +7.9 | +2.5 |
| Gemma-3-4B | +2.8 | +4.1 | +1.3 † | +3.6 | −3.1 | −7.5 |
| Gemma-3-12B | +1.8 | +7.7 | +11.7 | +2.2 | +5.5 | +0.6 † |
| Gemma-3-27B | +8.1 | +14.5 | +17.9 | +5.7 | +8.7 | +1.5 |

![](figures/fig4_source_type_pairs.png)
*Figure 2. SP between source types; a point right of zero favours the type on the right.*
