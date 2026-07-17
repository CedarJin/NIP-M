# NIP-M 项目实施计划书

**项目**：NuSol-T Ingredient Parser & Mapper（NIP-M）
**版本**：v1.0-RC1（实施计划候选版；完成 Phase 0 协议、数据与 benchmark 核查后冻结为 v1.0）
**日期**：2026-07-17
**依据**：NIP-M Tool Framework v0.6 + 项目实施评审修正清单
**读者**：全体开发与评审人员。RC1 是 Phase 0 的工作依据；完成 §0.1 的冻结条件后，v1.0 才成为唯一实施依据。

---

## 0. 文档控制

| 项 | 值 |
|---|---|
| 协议版本 | **0.6.0**（文档与 schema 版本线统一，后续各自独立演进但同号发布） |
| 冻结 schema | ProductContext@0.6、IngredientTree@0.6、IngredientIntent@0.6、FoodCandidateSet@0.6、MappedIngredientGraph@0.6、ToolResult@0.6 |
| 工具注册表 | T1–T11，见 §5；`registry/` 为唯一事实来源 |
| 变更流程 | 契约变更走 RFC（见 §13.4），冻结后仅允许 additive minor 变更 |

### 0.1 v1.0 正式冻结条件

RC1 在以下交付物全部完成并签核后升级为 v1.0：

1. 六个核心 schema、T1–T11 registry 和错误码 registry 通过 CI；
2. development / validation / blind test split 冻结并生成 split hash；
3. `US_FDA_RULESET_VALIDATION_REPORT.md` 完成逐条规则核查；
4. NuSol-T adapter contract 冒烟通过；
5. FDC/OFF snapshot、candidate-source policy 和数据许可记录完成；
6. reference regression cases 与 statistical benchmark 明确分离；
7. B0–B3 的算法定义、参数校准流程和最终冻结时点无冲突。

冻结前允许修正文档和协议；冻结后契约变更必须走 RFC。

---

## 1. 项目目标与非目标

### 1.1 目标（本季度内交付）

构建一个 **baseline-first、AI-optional** 的食品配料解析与营养映射工具框架，把美国包装食品标签转换为 NuSol-T Solver 可消费的可信计算对象：

```
Raw Label → ProductContext → IngredientTree → IngredientIntent
→ Grounded Candidates → MappedIngredientGraph → NuSol-T Solver 可行性评估
```

**硬性目标**：

1. 不接入任何生成式 AI 时，确定性 baseline（B3）可 100% 完成端到端执行；
2. 进入 Solver 的数据库 ID 经 T6 验证，invalid ID rate = 0；
3. 原始营养声明基准（per-serving）100% 保留，派生区间可回溯；
4. AI adapter 在相同 split/schema/预算下对 B3 报告增益（accuracy / coverage / cost / latency / expert-review rate）；
5. 全链路 trace completeness ≥ 99%，uncontrolled loop rate = 0。

### 1.2 非目标（本期不做）

- 不做美国以外法域的 rule set（EU 1169/2011 仅预留接口）；
- 不做 OCR/图像输入（输入为文本；图像元数据仅作 provenance 字段）；
- 不训练专用 NER 或微调模型（仅在 Phase 4 基准显示必要时立项）；
- 不实现 Ensemble Solver 模式（Point + Bounds 为 v1 范围，Ensemble 留接口）；
- 不做消费者端产品（无 UI；专家审核以结构化 JSON + 简单标注脚本交付）。

### 1.3 角色与排期假设

按 **2 名工程师 + 0.5 名营养领域专家（审核）+ 项目 owner** 配置排期 16 周。单人项目需 ×1.6–1.8 系数。专家工时先按约 4–5 分钟/产品做预算假设，并在 30 条 pilot annotation 后重估。正式 benchmark 按分层任务标注，不假设每个产品的 Parser、semantic mapping、database proxy 和 Solver gold 都由同一位专家一次完成。

---

## 2. 总体架构

### 2.1 执行视图

```
┌────────────────────────────────────────────────────────────┐
│ Orchestrator（确定性）/ Optional AI Agent                    │
└──────────────────────────┬─────────────────────────────────┘
                           ▼
┌────────────────────────────────────────────────────────────┐
│ NIP-M Protocol Layer（T1–T11，registry/ 为唯一事实来源）      │
│                                                            │
│ T1 normalize_product_context   T7 classify_ingredient_role │
│ T2 parse_ingredient_label      T8 select_nutrient_proxy    │
│ T3 validate_ingredient_tree    T9 resolve_label_constraints│
│ T4 interpret_ingredient        T10 evaluate_mapping_solver │
│ T5 search_food_database        T11 record_expert_review    │
│ T6 validate_food_record                                    │
│                                                            │
│ Shared: schema registry · policy engine · trace store      │
└───────┬──────────────────────┬─────────────────────────────┘
        ▼                      ▼                    ▼
  Database adapters      Rule-set engine      NuSol-T Solver
  FDC / OFF / NCCDB      US_FDA_RULESET       Point / Bounds
```

### 2.2 数据分层

| 层 | 内容 | 存储 |
|---|---|---|
| 原始层 | 标签原文、声明基准、图像引用 | 只写不改，对象存储/Parquet |
| 派生层 | normalized_text、per-100g 区间、约束包 | 可重建，必须携带 rule_id + 版本 |
| 证据层 | 验证过的映射、同义词、专家修正 | PostgreSQL evidence store，证据分级 |
| 基准层 | frozen benchmark、标注、IAA 记录 | 版本化目录，禁止训练数据混入 |

### 2.3 基线与消融阶梯（必须实现并固定）

| 配置 | 证据 | 用途 |
|---|---|---|
| B0 | 仅 food name/description 词法相似 | 消融下限 |
| B1 | B0 + taxonomy/category 兼容 | 消融 |
| B2 | B1 + 局部营养先验 + 状态规则 | 消融 |
| **B3** | B2 + Solver 可行性/slack 反馈 | **正式确定性基线** |
| A1–A4 | AI 语义解释 → AI 候选选择 → Solver 反馈解读 → 选择性路由 | 增益测量 |

所有评估必须同 split、同 schema、同候选上限、同预算。AI 结果必须报告相对 B3 的绝对/相对增益、coverage、expert-review rate、成本、延迟。

---

## 3. 技术选型与工程基线

### 3.1 技术栈（锁定）

| 层 | 选型 | 说明 |
|---|---|---|
| 语言 | Python 3.11+ | 与 NuSol-T 一致 |
| Schema | Pydantic v2 + JSON Schema 导出 | `schemas/*.schema.json` 由 Pydantic 模型生成，禁止手改 |
| 数据处理 | polars + DuckDB + Parquet | FDC/OFF 本地快照查询 |
| 证据存储 | PostgreSQL 15 | evidence store、审核记录、trace 索引 |
| 服务化 | 纯函数库优先；FastAPI 仅作可选薄封装 | v1 不强制服务化；MCP server 封装留待 v1.1 |
| LLM 接入 | provider-agnostic adapter（OpenAI 兼容协议）| 模型名/版本/prompt_version 写入 provenance |
| Solver 接口 | NuSol-T Python API（Point/Bounds） | 接口假设见 §8 |
| 测试 | pytest + hypothesis（property-based） | 契约测试必须进 CI |
| Lint/格式 | ruff + mypy(strict 渐进) | CI 门禁 |
| 环境 | Docker Compose（postgres + minio 可选） | 一键复现 |

### 3.2 仓库结构（开工即建）

```text
nip_m/
├── registry/                 # 唯一事实来源（CI lint 保护）
│   ├── tools.yaml            # T1–T11 名称/IO/side effects/预算
│   ├── schemas.yaml          # schema 名称 ↔ 文件 ↔ 版本
│   ├── error_codes.yaml      # 全部错误码与严重级
│   └── rule_sets.yaml        # 法规规则条目（见附录 B 骨架）
├── schemas/                  # 由 Pydantic 导出的 JSON Schema（只读）
├── models/                   # Pydantic 模型（唯一可编辑源）
├── tools/                    # 每个工具一个包：contract.py + baseline.py + adapters/
│   ├── normalize_product_context/
│   ├── parse_ingredient_label/
│   ├── validate_ingredient_tree/
│   ├── interpret_ingredient/
│   ├── search_food_database/
│   ├── validate_food_record/
│   ├── classify_ingredient_role/
│   ├── select_nutrient_proxy/
│   ├── resolve_label_constraints/
│   ├── evaluate_mapping_with_solver/
│   └── record_expert_review/
├── adapters/
│   ├── databases/{fdc,off,nccdb}/
│   ├── models/               # LLM provider adapters
│   └── solvers/nusol_t/
├── policies/                 # orchestration.yaml / solver_feedback.yaml / caching.yaml / review_escalation.yaml
├── evidence_store/           # PG schema + 访问层
├── evaluation/               # 基准 runner + 指标计算
├── examples/                 # 全部文档示例（CI 做 schema 校验）
├── data/                     # 数据快照（git-lfs 或外部挂载，附 SNAPSHOT.md）
└── tests/
    ├── test_registry_completeness.py   # 引用工具必须注册、注册工具必须有规格
    ├── test_schema_examples.py         # examples/ 全量过 schema
    ├── test_version_compatibility.py   # minor/patch 兼容、major fail-fast
    ├── test_regulatory_groups.py       # 通用 x% 组解析、已验证规则的个体上界与组内无序
    ├── test_database_ids.py            # 示例与 bridge 条目经 T6 回验
    ├── test_solver_budget.py           # 组合预算与迭代上限强制生效
    ├── test_oscillation_detection.py   # A→B→A 终止
    ├── test_spans.py                   # 示例 raw_span 字符级回归（本次评审方法固化）
    └── test_end_to_end.py
```

### 3.3 分支与 CI

- 分支：`main`（保护）+ `feat/*`；契约变更必须伴随 `registry/` 变更与 RFC 编号；
- CI 门禁：ruff、mypy、pytest 全绿 + **registry lint**（文档/代码引用的工具名、错误码、rule_id 必须已注册）+ 示例 schema 校验 + 示例 span 回归；
- 版本发布：tag `protocol-v0.6.x`；schema 文件头注释携带版本与 hash。

### 3.4 编码规范要点

- 工具函数签名：`def run(input: ToolInput, ctx: ToolContext) -> ToolResult`，**只返回 ToolResult 外壳**，不抛裸异常（内部捕获转 `status=error` + 注册错误码）；
- 无副作用工具（T1–T10）必须幂等：相同 `(tool, normalized_input, impl_version, model_version, db_release, ruleset_version)` 生成稳定 idempotency_key；T11 有副作用，**不参与缓存**，重复提交按 `idempotency_key` 去重并返回原记录；
- 缺失营养值不得默认填 0，除非数据库明确记录为 0；
- 所有阈值、权重、规则参数只进 `policies/` 或 `registry/rule_sets.yaml`，不进代码；人工先验权重必须标记 `weight_provenance: manual_prior`（Phase 4 强制重估）。

---

## 4. 数据准备要求（Phase 0 交付）

### 4.1 USDA FDC 快照

1. 注册 API key（api.data.gov），下载 FDC 全量数据（Foundation + SR Legacy + Branded 的 JSON/CSV release）；
2. 用 polars/DuckDB 转 Parquet，按 `data_type` 分表：`fdc_foundation`、`fdc_sr_legacy`、`fdc_branded`、`fdc_nutrient`、`fdc_food_nutrient`、`fdc_food_category`；
3. 记录 `release_id`（下载日期 + 官方版本标识），写入 `data/SNAPSHOT.md`；
4. 为每条记录生成 `record_snapshot_hash = sha256(fdc_id + description + data_type + nutrients_sorted_json)`；
5. **候选来源分层政策**：

```yaml
candidate_source_priority:
  tier_1_default_raw_ingredient:
    - Foundation
    - SR Legacy
  tier_2_state_or_mixed_food:
    - Survey_FNDDS
  tier_3_exception_only:
    - approved_branded_proxy
```

Foundation 与 SR Legacy 是默认原料候选；当配料语义明确涉及熟制、复水、混合或消费状态时，可启用 Survey/FNDDS；Branded 仅在经审核 bridge evidence 或专家批准后作为例外代理。每次降级到 Tier 2/3 都必须记录原因和 provenance。

### 4.2 OFF 快照

1. 下载 OFF products Parquet 与 ingredients taxonomy JSON；
2. 保留字段：`code, ingredients_text, ingredients_tags, categories_tags, nutriments, last_modified_t`；
3. taxonomy 加载为带关系类型的图，用于类别兼容与检索扩展；不得把父子边直接视为同义词。
4. 质量纪律：OFF 为 crowdsourced evidence；弱监督仅用 100% 配料命中 taxonomy 的子集；OFF 记录与 FDC 冲突时以 FDC 营养值为准、以 `last_modified_t` 记录仲裁理由；
5. `record_snapshot_hash` 同样生成，release 记为下载日期。

### 4.3 桥接资产（种子版）

- `evidence_store` 建表：`canonical_concept`、`synonym`、`concept→fdc bridge`、`rule_interpretation`，均带 `evidence_grade`（manual_prior / single_review / approved）与 provenance；
- 种子内容：Top 200 高频配料概念（水、糖类、油类、盐、谷物、乳类、胶体、维生素矿物质）手工桥接，**每条必须经 T6 回验**（CI 跑 `test_database_ids.py`）；
- taxonomy/词汇关系必须显式区分：

```yaml
relation_type:
  - exact_synonym
  - lexical_variant
  - regional_equivalent
  - broader_than
  - narrower_than
  - related_to
```

只有 `exact_synonym`、经审核的 `lexical_variant` 或明确的 `regional_equivalent` 可进入 synonym 第一通道；`broader_than` / `narrower_than` 只进入 taxonomy compatibility，不得自动当作等价词。

### 4.4 Reference regression cases（30–50 条）

Reference cases 只用于 schema、规则边界、CI 和回归测试，不用于正式性能估计。分层覆盖：扁平标签、嵌套复合、通用 `x% or less` 声明、显式百分比、Vitamins & Minerals 段落、过敏原/认证标记、异常标点与少量双语案例。每条附原始文本、声明营养面板、serving size、品类及明确的 regression assertions。

数据来源必须在 `data/SOURCES.md` 中定义全称、版本、许可和用途。未完成定义的数据源缩写不得出现在正式计划中。

### 4.5 Statistical benchmark and split

Phase 0 必须先建立数据划分，之后才允许开发规则、bridge、权重或 prompt：

```yaml
dataset_partitions:
  reference_regression:
    purpose: schema_and_edge_case_regression
    target_size: 30-50
    usable_for_development: true

  development:
    purpose: dictionary_rules_bridge_and_prompt_development
    target_fraction: 0.50

  validation:
    purpose: weights_thresholds_routing_and_calibration
    target_fraction: 0.25

  blind_test:
    purpose: final_B0_B3_and_A1_A4_reporting
    target_fraction: 0.25
    access_policy: frozen_blind_until_final
```

所有 split 按产品类别、配料复杂度、低含量声明、复合配料和 fortificant 情况分层，并生成不可变 `split_hash`。任何看过 blind test 的规则、人工 bridge、权重或 prompt 均不得用于最终测试报告。

### 4.6 Annotation layers

正式 gold standard 拆分为四层：

| Layer | 标注内容 | 推荐审核人 |
|---|---|---|
| Parser gold | node span、hierarchy、group、percentage | 训练过的数据标注员 + 抽样专家复核 |
| Semantic gold | canonical concept、role、state、excluded interpretation | 营养/食品领域审核人 |
| Mapping gold | 可接受数据库候选、首选 proxy、拒绝原因 | food-composition database expert |
| Solver gold | 可接受配方、比例/区间或专家判断 | dietitian / recipe-reconstruction expert |

不要求所有产品在第一轮同时完成四层双人全标。采用 pilot 后的分层抽样，并记录每层 IAA 与 adjudication。

---

## 5. 工具实现规格与验收（T1–T11）

每个工具交付物 = `contract.py`（Pydantic IO）+ `baseline.py`（确定性实现）+ 可选 `adapters/llm.py` + 单测。**验收公共项**：输出过 schema；status 语义正确；provenance 完整；幂等键稳定。

### T1 `normalize_product_context`
- **baseline**：单位归一化表（mL/g/oz/fl oz）、serving_mass_g 解析；密度换算仅允许使用 `rule_sets.yaml` 中版本化的密度表（`US_DENSITY_TABLE_V1`），来源标注 `declared` 或 `density_conversion(table_id, confidence)`，**不允许** 静默假设 1 mL = 1 g；
- **输出**：ProductContext@0.6（declared_basis + declared_values 原值 + derived_values=null）；
- **serving mass resolution**：输出必须区分 `declared_mass_available`、`validated_category_density` 与 `unresolved_mass_conversion`。无法可靠换算时允许保留 per-mL basis 或返回 `partial`，不得为了继续运行强行假设密度；
- **验收**：附录 A 全部 case 的声明值与基准 100% 保留；液体品类密度假设显式可查。

### T2 `parse_ingredient_label`
- **baseline**：括号栈 + 分隔符有限状态机；识别 `INGREDIENTS:`、通用 `CONTAINS x% OR LESS OF:` 数值模式、`VITAMINS AND MINERALS:` 段落、`*` 有机标记、显式 `n%`。T2 只提取数值与作用域，不预先限制为固定四档，也不负责最终法规解释；
- **alternative_parses（规则实现）**：在歧义点（括号作用域、AND/OR 连接、组边界）显式枚举分支，每个分支附 `branch_reason`；
- **可选 LLM adapter**：schema-constrained JSON 输出 + T3 后置校验；
- **contract/regression 验收**：reference cases schema、span 不变量和已知规则断言 100% 通过；
- **statistical performance**：Parser span F1、parent-child edge F1、group accuracy 和 exact-tree match 仅在 development/validation/test benchmark 上报告，不用 30–50 条 reference cases 作为总体性能估计。

### T3 `validate_ingredient_tree`
- `validate_single` 模式：schema/span 覆盖/重叠/层级/环/顺序/group 完整性/百分比区间合法性/未解析片段；
- `compare_candidates` 模式：span 一致率、节点对齐、父子边一致率、组一致率，输出 selected/unresolved + recommendation；
- **验收**：对人工构造的 20 个坏树（断括号、环、span 重叠、组缺失）检出率 100%。

### T4 `interpret_ingredient`
- **baseline**：受控词典（仅含经审核的 synonym/lexical variant/regional equivalent）+ taxonomy compatibility graph + food-form 规则表（dry/cooked/powder/concentrate 等）→ IngredientIntent（含 state_profile、excluded_interpretations、query_hints）；
- **纪律**：不输出数据库 ID、不输出未验证营养值；
- **验收**：词典命中概念的 canonical_concept 正确率 ≥95%（专家抽审 100 条）；未命中必须 `unresolved_attributes` 非空而非强行猜测。

### T5 `search_food_database`
- **baseline 召回**：normalized name + 经审核同义词 → exact dictionary → lexical/full-text（DuckDB FTS 或 BM25）；按 §4.1 的 Tier 1→Tier 2→Tier 3 来源政策检索；可插拔 fuzzy/embedding 作为 adapter；
- **adapter 契约**（方法级，必须实现）：`search(intent, filters, top_k)`、`get_record(id)`、`get_nutrients(id)`、`validate_record(id, release)`、`get_database_metadata()`、`list_releases()`；
- **验收**：Top-20 召回率（基准集）≥90%；每个候选携带 snapshot_hash 与 release；召回阶段不使用产品营养表做单品距离（架构纪律，防数据泄漏）。

### T6 `validate_food_record`
- 检查：ID 存在于声明 release、description 与快照一致、data_type 白名单、营养字段可用、单位合法、废弃/重复状态、hash 完整性；
- **验收**：进入 Solver 的 ID 100% 过 T6；CI 中桥接种子全量回验。

### T7 `classify_ingredient_role`
- 9 类 role；每 role 输出三件套 policy：`mass_balance_policy / nutrient_policy / slack_policy`；
- **判定顺序**：先切 `VITAMINS AND MINERALS:` 段落与化学命名模式，再查 role 词典，最后兜底 `processing_aid_or_uncertain`（禁止关键词一刀切误伤 calcium-set tofu 类真实配料）；
- **验收**：reference cases 中 fortificant/additive 相关节点 role 准确率 ≥90%；误伤案例进回归集。

### T8 `select_nutrient_proxy`
- **baseline 打分**：`S_pre = w_n·S_name + w_t·S_taxonomy + w_s·S_state + w_p·S_nutrient_prior + w_q·S_record_quality`，权重存 `policies/`，标记 `manual_prior`；
- taxonomy 兼容分档 {1.0 / 0.7 / 0.3 / 0}；明显不兼容候选进 Solver 前过滤（canola oil ↛ salad dressing；oats ↛ finished oat beverage；salt ↛ seasoned snack；milk powder ↛ fluid milk 除非 transformation 支持）；
- **remap 语义**：无独立 remap 工具；重映射 = 重调 T8 携带 `prior_selection + solver_feedback`（含 implicated_nutrients、directional_evidence、candidate_penalties）；
- **验收**：在 validation set 上报告 Top-1、Top-3、Recall@K、selective accuracy 和 calibration；Phase 2 只冻结算法结构与特征定义，不冻结最终权重或性能。abstain 路径必须可触发。

### T9 `resolve_label_constraints`
- 输出约束包：顺序约束、经验证的低量声明语义、百分比区间、营养声明 rounding interval、法域合规区间和 model slack；三层必须分离，禁止使用统一 ±20%；
- T2 输出的 `x% or less` 只是文本结构。T9 根据 `jurisdiction + rule_set_version + source phrase` 决定是否可转为个体上界；未覆盖或存在歧义时返回 `CONSTRAINT_INTERPRETATION_AMBIGUOUS`，不得猜测；
- **fortificant**：低量声明仍可提供真实但通常很宽松的质量分数上界；强化剂实际剂量由定向营养素约束、化学形态、potency 和可选 carrier/premix model 推断。不得称为“仅占位”；
- **法规治理**：实现前必须完成 `docs/US_FDA_RULESET_VALIDATION_REPORT.md`。每条规则记录 citation、适用条件、effective date、结构化数学解释、审核人和审核日期。标签取整、配料百分比声明和合规抽检容差必须分别验证；
- **验收**：已审核规则的单元测试全绿；通用 x% 解析测试与规则覆盖测试分开；钠、脂肪、蛋白及至少一个 fortificant 案例有方向性/剂量路径测试。

### T10 `evaluate_mapping_with_solver`
- **搜索政策（强制）**：lazy expansion（Top-1 → 可行性检查 → 仅对违规贡献最大节点引入 Top-2 → Top-3 → 预算耗尽 abstain）；
- **预算**：`max_iterations=3`、`max_combinations=100`、`max_nodes_remapped_per_iteration=2`；收敛：指派不变或 objective 改善 <0.001；振荡：history_window=3 内 A→B→A 即终止并报 `MAPPING_OSCILLATION_DETECTED`；耗尽：`status=abstain` + `recommended_next_tool=record_expert_review`；
- **联合评分**：`S_final(C) = ΣS_pre + w_solver·S_solver(C)` 仅作为 lazy expansion 中选择下一扩展节点与已展开组合排序的依据，不做全排列；
- **输出**：status / point_solution / bounds_solution / tolerance_budget_usage / implicated_nodes / mapping_feedback；
- **验收**：`test_solver_budget.py`、`test_oscillation_detection.py` 强制生效；reference cases 全部在预算内终止。

### T11 `record_expert_review`
- 输入：trace_id、reviewed_object、decision、rationale、evidence_scope（6 分类）、reviewer、adjudication_status；
- **promotion 流程**：expert correction → evidence store → second reviewer → disagreement resolution → quality approval → benchmark/bridge 资产；线上修正禁止直接入 benchmark；
- **副作用**：写 review store；幂等去重（见 §3.4）；
- **验收**：同一 idempotency_key 重复提交返回原记录；6 类 scope 各有一条通过 promotion 流程的样例。

---

## 6. 冻结契约要点（实现时不可违背）

1. **原始基准不可变**：`declared_values` 永存标签显示值与单位；派生值可重建且携带 rule_id；
2. **区间生成顺序**：Displayed value → 声明基准区间 → 单位/基准换算；
3. **declared_percentage 为区间对象**：displayed_value + relation + interval + basis + source_phrase；
4. **IngredientIntent 不含数据库 ID**；候选只由 T5 产出、T6 验证；
5. **三层区间分离**：label rounding / regulatory tolerance / model slack 不得合并；
6. **ToolResult 外壳**：status ∈ {success, partial, abstain, error}；usage/cache/provenance 必填；
7. **版本治理**：minor 仅 additive；未知 minor 忽略未知字段；未知 major fail-fast 报 `SCHEMA_VERSION_UNSUPPORTED`；breaking 变更双 minor 并行 + converter；
8. **registry 唯一事实来源**：代码/文档引用未注册的工具名、错误码、rule_id，CI 直接失败。

---

## 7. Transformation 模型契约（v0.6 补丁并入）

```yaml
transformation_model:
  model_id: "hydration_oat_v1"
  source_state: "dry_oat"
  target_state: "hydrated_oat_slurry"
  applies_to_scope: "node"            # node | recipe
  solver_role: "variable"             # variable（优化变量）| fixed_prior
  water_balance_policy: "counted_once" # 水合介质水不得与配料表 WATER 重复计数
  variables:
    hydration_ratio: {lower: 2, upper: 8}
    retention_factor: {lower: 0.90, upper: 1.00}
  provenance: {source: "category_prior", evidence_grade: "moderate"}
```

纪律：不得为了表示"已吸水燕麦"而映射 cooked oats；先选正确投料代理，再显式建模转换。`retention_factor` 的证据来源必须登记（文献/类别先验/Solver 反推）。

---

## 8. NuSol-T Solver 接口假设（开工前与对方确认）

| 假设 | 若假设不成立的备选 |
|---|---|
| Solver 提供 Python 调用：`solve_point(A, b_intervals, constraints) -> {status, x, objective, slack}` 与 `solve_bounds(...) -> {lower, upper}` | 通过文件/CLI 交换 YAML；adapter 层屏蔽 |
| 支持自定义约束注入（顺序不等式、个体上界、组约束） | 在 adapter 内展开为线性不等式矩阵 |
| slack 可分营养素返回 | adapter 记录聚合 slack，标记精度降级 |
| 单产品 Point 求解 < 500ms | lazy expansion 预算内串行；超限降级 abstain |

**Phase 0 第 1 周必须完成接口握手**，产出 `adapters/solvers/nusol_t/CONTRACT.md`。

---

## 9. 编排策略（生产默认）

- **默认路径（hybrid / baseline-first fallback）**：跑确定性 baseline → 高置信结果直接接受 → 仅将歧义/低置信样本路由 AI adapter → 与 baseline 比较并保留分歧 → Solver 验证；
- **路由阈值（临时）**：parser_confidence 均值 <0.9、存在 unresolved_items、Top-1/Top-2 semantic_score 差 <0.05、role 命中兜底类、Solver feasible 但 tolerance_budget_usage >60% —— 任一触发即路由 AI 或人工；
- **fast path**（简单标签白名单品类）：T1→T2→T3→T4→T5→T6→T7→T8→T9→T10；
- **deliberative path**：Parser A+B 双实现 → T3 compare → 保留 alternative → 多 intent/候选集 → Solver 消歧；
- **人工升级**（进 T11）：解析分歧不可消解、召回为空、全候选不可行、预算耗尽、振荡、关键配料低置信、规则未覆盖。

---

## 10. 里程碑与 WBS（16 周）

### Phase 0 — 协议冻结与数据就位（Week 1–2）

| 任务 | 交付 | 验收 |
|---|---|---|
| 建仓库骨架 + CI（含 registry lint、示例校验、span 回归） | 可运行 CI | 空实现下 CI 绿 |
| Pydantic 六 schema + 导出 + examples 全量 | schemas/ + examples/ | test_schema_examples 绿 |
| registry 四文件（tools/schemas/error_codes/rule_sets 骨架，附录 B） | registry/ | lint 绿 |
| FDC + OFF 快照、SNAPSHOT.md、snapshot hash | data/ | 记录数与 hash 抽检一致 |
| NuSol-T 接口握手 | CONTRACT.md | Point 求解冒烟通过 |
| reference regression cases 30–50 条入库 | examples/reference_cases/ | CI assertions 全绿 |
| dataset split 设计与冻结 | data/splits/ + split_hash | owner + expert 签核 |
| annotation pilot（约 30 条） | timing/IAA/policy report | 据此重估专家工时与 400 条目标 |
| FDA rule-set validation report | docs/US_FDA_RULESET_VALIDATION_REPORT.md | nutrition expert 签核 |
| candidate-source policy 与数据源许可清单 | data/SOURCES.md | 完整可追踪 |
| 验收阈值表（临时值，见 §11） | docs/acceptance_thresholds.md | owner 签核 |

### Phase 1 — 非 AI Parser MVP（Week 3–5）

| 任务 | 验收 |
|---|---|
| T1 baseline（含密度表） | §5-T1 验收项 |
| T2 规则 Parser（括号栈+FSM+通用 x% 组+V&M 段落） | reference regression 全绿；validation set 报告结构指标 |
| T3 双模式 | 20 坏树检出 100% |
| LLM Parser adapter（可选，schema-constrained） | 与规则 Parser 在 reference cases 上对比报告 |
| 双 Parser compare 冒烟 | T3 compare 输出可消费 |

### Phase 2 — 非 AI Mapper + 可选 AI adapter（Week 6–9）

| 任务 | 验收 |
|---|---|
| 桥接种子 Top 200（T6 回验过 CI） | invalid ID = 0 |
| T4 词典/规则 baseline（≥50 条 food-form 规则） | canonical 正确率 ≥95%（抽审） |
| FDC adapter 五方法 + `list_releases()` | 契约测试绿 |
| T5 lexical/BM25 召回 | Top-20 召回 ≥90% |
| T6 | 全链路强制生效 |
| T7 role 分类（9 类 + 三件套） | fortificant/additive ≥90% |
| T8 多证据打分 + abstain | Top-1 ≥80% / Top-3 ≥90%（临时线） |
| 冻结 B0/B1/B2 算法结构与特征定义 | 参数仍可在 validation set 校准；版本化存档 |
| LLM T4/T8 adapter（可选） | 同 split 对比报告 |

### Phase 3 — 规则引擎与 Solver 耦合（Week 10–12）

| 任务 | 验收 |
|---|---|
| T9（三层区间分离 + 方向性容差） | test_regulatory_groups 绿 |
| T10 lazy expansion + 预算/收敛/振荡 | test_solver_budget / oscillation 绿 |
| 冻结 B3 算法结构、Solver 搜索政策与预算 | reference regression 全量跑通；最终参数待 Phase 4 calibration |
| fortification 定向约束闭环走查 | 燕麦奶 VITAMIN D 案例文档化 |

### Phase 4 — 专家闭环与评估（Week 13–16）

| 任务 | 验收 |
|---|---|
| T11 + evidence store + promotion 流程 | 6 类 scope 样例各一 |
| 分层 gold annotation（目标约 400 产品，pilot 后可调整） | 四层标注协议、IAA 与 adjudication 完成 |
| 权重、阈值与路由校准 | 仅使用 validation set，替换 manual_prior 并版本化 |
| 最终冻结 B0–B3 v1.0 参数 | validation 完成后锁定，生成 config hash |
| blind test：B0–B3 + 可选 A1–A4 | §11 指标全量出数，禁止调参 |
| v1.0 API 文档与失败模式报告 | 发布 v1.0 |

**缓冲**：每 Phase 末留 2 天机动；若 Phase 2 末召回不足，触发预案：增加经审核 lexical variants、taxonomy-neighbor retrieval 或 fuzzy adapter；不得把父子 taxonomy 边直接写入 exact synonym。

---

## 11. 验收与评估指标

### 11.1 Contract and regression acceptance

这些指标用于 reference regression cases 和 CI，不作为总体性能估计：

- schema validation rate = 100%；
- raw-span invariants = 100%；
- registry lint = 100%；
- invalid database ID rate = 0；
- 已登记规则的约束断言 = 100%；
- Solver 预算、终止和振荡检测 = 100% 生效；
- uncontrolled loop rate = 0；
- trace completeness ≥99%。

### 11.2 Parser statistical metrics

在 frozen benchmark 上报告：

- ingredient span precision / recall / F1；
- parent-child edge F1；
- group assignment accuracy；
- explicit percentage extraction accuracy；
- complete-tree exact match；
- abstention / unresolved rate；
- 按复杂度和产品类别分层结果。

### 11.3 Mapper B0–B2 metrics

- Recall@1 / @3 / @5 / @20；
- Top-1 accuracy；
- taxonomy compatibility accuracy；
- state/processing accuracy；
- dry-versus-cooked confusion rate；
- invalid ID rate；
- selective accuracy at fixed coverage；
- confidence calibration；
- expert-review rate。

### 11.4 B3 Solver-coupled metrics

B3 必须同时报告 mapping correctness 与 numerical feasibility：

- final mapping accuracy；
- initial Top-1 feasible rate；
- lazy expansion 后 feasible rate；
- weighted slack 与 tolerance-budget usage；
- ingredient-order / percentage / mass-balance violation；
- average combinations tested；
- feedback iterations；
- remapped-node count；
- point estimate error（有 gold recipe 时）；
- feasible-bound coverage；
- expert-review rate。

Solver 可行不等于 mapping 正确，禁止只用 feasible rate 评价 B3。

### 11.5 Efficiency and cost

baseline 主要报告：

- wall-clock latency/product；
- CPU seconds/product；
- peak memory；
- database queries/product；
- Solver runs/product；
- storage/cache footprint；
- cloud-equivalent cost；
- expert minutes/product。

美元成本可附带报告，但不再把 `<$0.001` 作为唯一主要工程门槛。

### 11.6 Freeze and reporting rules

- Phase 2/3 冻结算法结构，不冻结最终参数；
- 所有权重、阈值和路由仅在 validation set 校准；
- calibration 后冻结 B0–B3 config hash；
- blind test 只运行一次，测试后不得回调权重；
- 所有 AI 结果必须相对于冻结后的 B3 报告 accuracy、coverage、review rate、latency 与 cost 增益。

---

## 12. 测试策略

- **单元**：每工具 ≥80% 行覆盖；规则分支全覆盖；
- **契约**：examples 全量过 schema；registry lint；版本兼容矩阵（0.6.x 读写 0.6.y）；
- **回归**：span 字符级回归（评审方法固化）、坏树 20 例、桥接种子 T6 回验、预算/振荡强制；
- **属性测试（hypothesis）**：随机嵌套括号/分隔符组合下 T2 不崩且 span 守恒；随机营养面板下 T9 区间不变量与经审核规则的方向性断言；
- **端到端**：reference regression cases 全链路 + 结果快照 diff；
- **基准**：evaluation/ runner 一键复现，结果带 split hash 与全部版本号。

## 13. 开发流程

### 13.1 Definition of Done

代码 + 单测 + 契约测试绿 + registry 同步 + examples 更新 + provenance 字段齐全 + 文档（所在工具包 README：输入输出/预算/错误码）。

### 13.2 Prompt 与配置版本化

prompt 存 `adapters/models/prompts/`，文件名携带 `prompt_version`；任何 prompt 变更必须 bump 版本并记录对比结果（reference cases 回归）。

### 13.3 评审节奏

每周五 30 分钟契约守卫会：检查 registry 漂移、新增错误码、阈值改动；每月一次专家走查（抽样 20 条映射）。

### 13.4 RFC 流程（冻结后）

契约变更 → `docs/rfc/NNNN-title.md`（动机/兼容性分析/迁移路径）→ owner + 1 名工程师签核 → registry 变更同 PR 落地。

## 14. 风险登记册（实施版）

| # | 风险 | 等级 | 触发信号 | 应对 |
|---|---|---|---|---|
| R1 | 规则 Parser 在深层嵌套上封顶 | 高 | Phase 1 嵌套正确率 <90% | 提前启用 LLM Parser adapter 走 hybrid；不重写规则 |
| R2 | 词典召回不足 | 高 | Phase 2 召回 <85% | 预案：OFF 同义词扩展 + fuzzy adapter（契约不变） |
| R3 | NuSol-T 接口假设不成立 | 高 | Week 1 握手失败 | 备选：文件/CLI 交换；adapter 屏蔽；重排 Phase 3 |
| R4 | 专家工时超预算 | 中 | pilot 显示各层标注时间超预算 | 调整层级覆盖、采用分层抽样；保持 blind test 完整性 |
| R5 | OFF↔FDC 类别桥接工作量失控 | 中 | Phase 2 桥接进度 <50% | 只保 Top 200 高频概念；长尾靠 S_pre 其他项 |
| R6 | 权重/规则过拟合 development 或 reference cases | 中 | validation/test 显著下降 | Phase 0 冻结 split；只用 validation 校准；禁止查看 test 后回调 |
| R7 | fortificant 剂量闭环未经验证 | 中 | Phase 3 走查失败 | 保留真实质量上界；使用定向营养素 slack，并将 potency/carrier model 列入 v1.1 |
| R8 | 数据库 release 漂移破坏复现 | 低 | hash 不一致告警 | 快照冻结；升级走 release 切换流程 |
| R9 | LLM 成本击穿批处理预算 | 低 | 单产品成本 >$0.01 | 路由阈值收紧；本地小模型 adapter |
| R10 | 单人/双人排期风险 | 中 | 任一 Phase 滑期 >1 周 | 砍 A1–A4 评估范围，保 B3 与专家闭环 |

## 15. 交付物清单（项目结束）

1. 可运行仓库（含 CI 全绿、Docker Compose 一键起）；
2. 冻结六 schema + registry 四文件 + 经审核的 US_FDA_RULESET@0.6.0 与验证报告；
3. B0–B3 基线与评估报告（含消融）；可选 A1–A4 对比报告；
4. frozen split 的分层 gold benchmark + 四层标注协议、IAA 与 adjudication 记录；
5. evidence store（桥接种子 + 专家修正 + 证据分级）；
6. 失败模式报告与 v1.1  backlog（OCR、EU 规则、Ensemble solver、MCP 封装、NER/微调立项依据）。

---

## 附录 A：Reference cases 分层要求

见 §4.4。Reference cases 仅作回归测试。每条 JSON 字段：`case_id, stratum, raw_text, declared_panel, serving_size, category, expected_features`。正式 benchmark 见 §4.5–4.6。

## 附录 B：`registry/rule_sets.yaml` 骨架（v1.0 最小条目）

```yaml
rule_set: US_FDA_RULESET
version: 0.6.0
entries:
  - id: US_FDA_LOWAMOUNT_DECLARATION_V1     # 具体适用表达与数学解释须通过 rule-set validation report
  - id: US_FDA_INGREDIENT_PERCENT_DECLARATION_V1  # 配料百分比声明规则，待逐条验证
  - id: US_FDA_ROUNDING_ENERGY_V1           # 101.9(c)：能量取整档（<5 kcal 可声明 0 等）
  - id: US_FDA_ROUNDING_FAT_V1              # 脂肪 <0.5g 声明 0
  - id: US_FDA_ROUNDING_SODIUM_V1           # 钠 <5mg 声明 0；5–140mg 取整 5mg
  - id: US_FDA_ROUNDING_CARB_PROTEIN_V1     # 碳水/蛋白取整档
  - id: US_FDA_ROUNDING_SUGARS_V1
  - id: US_FDA_TOLERANCE_CLASS_I_V1         # 适用条件与方向性由 validation report 固化
  - id: US_FDA_TOLERANCE_CLASS_II_V1        # 适用条件与方向性由 validation report 固化
  - id: US_FDA_RACC_SERVING_V1              # 101.12 参考食用量（serving 基准）
  - id: US_DENSITY_TABLE_V1                 # T1 专用：品类密度换算表（版本化）
```

每条目内容：`jurisdiction, citation, source_text_excerpt_reference, effective_date, applicability, parameters, mathematical_interpretation, reviewed_by, review_date, notes`。条目增删走 RFC；Solver/约束生成只准引用条目 ID。

## 附录 C：命名与 ID 规范

- node_id：`ing_###`（文档顺序）；group_id：`grp_###`；candidate_id：`cand_###`；
- rule_id：`{JURIS}_{AUTHORITY}_{TOPIC}_V{n}`；prompt_version：`{tool}-{major.minor}`；
- idempotency_key = sha256(tool | canonical_input_json | impl_version | model_version | db_release | ruleset_version)；
- 所有时间 ISO-8601 UTC；所有质量单位克、体积毫升、能量 kcal、钠 mg、维生素 D µg。

---

*本 RC1 在 Phase 0 内生效；满足 §0.1 冻结条件后发布 v1.0。冻结后的任何偏离必须通过 RFC 或回滚。*
