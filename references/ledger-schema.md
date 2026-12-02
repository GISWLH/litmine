# 三层统一总表构建规范（Single Source of Truth）

所有文献挖掘子项目必须维护两张权威总表，保持单向递进状态流转：
1. **流转索引表**：`Result/doi_list.csv`
   - 严格递进依赖：未下载通过五重校验前，下游 `is_valid` / `extraction_status` 等列保持空字符串；
   - 非 `is_valid=yes` 的篇目绝不填写提取状态与产出 CSV 路径。
2. **唯一真相源总表**：`Result/review/manual_full_review.csv`
   - 汇总全部逐篇审查、载体分流、目标页码、坐标治理与学科要素扩展字段。

---

## 三层字段结构详表

### 第 1 层：通用流转与数据位置层
| 字段 | 取值约定 | 说明 |
| :--- | :--- | :--- |
| `doi` | 小写规范化 DOI（主键） | 统一剥离 `https://doi.org/` 与尾部标点 |
| `pdf_status`, `pdf_path`, `sha256` | `downloaded` / `missing` | 与磁盘 `data/raw/papers/<sha256[:20]>/paper.pdf` 保持对齐 |
| `keyword_screen_status` | `passed` / `rejected` / `needs_ocr_check` / `ocr_done` | Stage 0-A / 0-B 代码预筛与 OCR 状态 |
| `is_valid` | `yes` / `no` / `existing_station` / `pending_review` | 是否含独立真实原位实测观测 |
| `data_type` | `si_raw_file` / `table` / `text` / `figure` / `figure_and_table` | 观测数据载体形式 |
| `triage_priority` | `P1_open_si` / `P2_table_or_text` / `P3_1d_curve_figure` / `P4_unextractable_figure` | Stage 2 靶向分流优先级 |
| `figure_or_table`, `target_extract_pages` | 如 `Fig. 3, Table 2` / `4,7-9` | 供 Stage 2 子 Agent 直奔目标页，禁止通读全文 |
| `extraction_status`, `stage2_agent_status`, `output_csv`, `reviewer_notes` | `extracted` / `pending_extraction` / `failed` | 提取状态、防重入状态、最终长表路径与审查依据 |

### 第 2 层：坐标系与经纬度层（严禁填 0 红线）
| 字段 | 取值约定 | 红线 |
| :--- | :--- | :--- |
| `latitude`, `longitude` | 十进制度数（`-90..90`, `-180..180`）或严格 `""` | **无可靠坐标时必须留空 `""`，严禁填 `0`、`0.0` 或猜省会/流域质心** |
| `coord_status` | `verified` / `missing` / `ambiguous` / `suspect` / `resolved_external` | 非 `verified` 站点统一交 Stage 4 批查 |
| `coord_issue`, `coord_source` | 如 `map_only` / `site_name_only` / `table_2` | 写明坐标出处或缺失原因，严禁出现单边缺失（有 lat 无 lon） |
| 产出文件命名规约 | `{lon}_{lat}_{doi_tok}.csv` | 缺失坐标时必须命名为 `unknown_longitude_unknown_latitude_{doi_tok}[_{station_id}].csv` |

### 第 3 层：要素特异扩展层（按子项目 `AGENTS.md`）
- **蒸发皿（`evapo`）**：`pan_type`（具体皿型如 `Class_A`、`E601`、`D20`、`GGI3000`、`Tank_20m2`、`Symons`、`Colorado`、`Floating`、`Piche`）、`installation_type`（架空 / 埋入 / 浮动）、`wire_mesh_screen`（是否加防鸟网）。
- **水体溶解氧（`do`）**：`water_body_type`（lake / reservoir / river / estuary / coastal / marine）、`sample_depth_m`、`analytical_method`（Winkler_titration / Clark_electrode / optical_sensor）、`instrument_model`。
- **地下水（`groundwater`）**：`well_type`、`aquifer_type`、`well_depth_m`、`measurement_datum`（严格区分地面埋深 DTW 与海拔高程）。
- **通量塔（`flux`）**：塔高、超声风速仪/气体分析仪型号、与集中式观测网（FLUXNET/AmeriFlux/ChinaFlux）基线库去重标记。
