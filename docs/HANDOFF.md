# NIP-M 项目交接记录

**日期**: 2026-07-22
**整体状态**: CI 全绿，583 tests passing，四个 Phase 均有推进
**当前 Phase**: Phase 1 收尾 / Phase 2 进行中

---

## 1. 项目总览

NIP-M 是一个 baseline-first、AI-optional 的美国食品标签配料解析与营养映射框架，与 NuSol-T Solver 集成为最终目标。

**仓库**: `/Users/jinyanshan/2026-ysjin-NuSol-T/NIP-M/`
**Solver 仓库**: `/Users/jinyanshan/2026-ysjin-NuSol-T/NuSol-T/`
**Python**: 3.12, 通过 `uv` 管理
**关键命令**: `uv sync --dev` → `bash scripts/run_ci.sh` → 预期 0 失败

### Pipeline 链路
```
Raw Label → ProductContext (T1) → IngredientTree (T2) → IngredientIntent (T4)
→ FoodCandidateSet (T5/T6) → MappedIngredientGraph (T7/T8/T9) → Solver (T10) → Expert Review (T11)
```

### Git 记录
```
f3d32e3 Create CI FDC snapshots
e51a69c Fix GitHub Actions sibling solver checkout
b11925c Fix mapper scoring and solver macro fallback
75ce8a8 Add implementation progress report under docs.
db7178e Initial commit: NIP-M v0.6.0 protocol implementation.
```

共 5 次提交，在 main 分支。

---

## 2. 当前代码规模

| 维度 | 数量 |
|------|------|
| src Python 文件 | 56 |
| 测试文件 | 27 |
| pytest 测试数 | **583** (全绿) |
| Reference cases (回归) | 30 (case_001 ~ case_030) |
| Expert review 样例 | 6 |
| Dataset split | 已冻结 (split_hash = d4c210...) |
| FDC snapshots | Foundation (68k+ records) + SR Legacy (7.7k) |
| OFF data | Taxonomy JSON + 10k product sample |

---

## 3. 各 Phase 详细进度

### Phase 0 — 协议冻结与数据就位 ✅ 100%

**已完成**: 仓库骨架、6 个 frozen schema (ProductContext/IngredientTree/IngredientIntent/FoodCandidateSet/MappedIngredientGraph/ToolResult)、4 个 registry 文件、CI/lint 全配。Schema 冻结在 v0.6。

**数据**: FDC Foundation + SR Legacy parquet 已下载到 `data/snapshots/`。OFF ingredients taxonomy + 10k product sample 已下载。SNAPSHOT.md 记录完整。

**关键文件**:
- `src/nip_m/registry/tools.yaml` — T1-T11 定义，唯一事实来源
- `src/nip_m/registry/error_codes.yaml` — 全部错误码（含 Phase 1 新加的 TREE_CYCLE_DETECTED 等）
- `src/nip_m/registry/rule_sets.yaml` — FDA 规则骨架 + US_DENSITY_TABLE_V1 密度值
- `src/nip_m/registry/schemas.yaml` — schema 名称映射
- `scripts/lint_registry.py` — registry lint，CI 强制

### Phase 1 — 非 AI Parser MVP 🟡 ~90%

**T1 normalize_product_context** ✅ 完成
- 文件: `src/nip_m/tools/normalize_product_context/baseline.py`
- 实装 token scanner: 支持 g/mg/mcg/kg/oz 质量单位，mL/L/fl oz/cup/tbsp/tsp 体积单位
- 处理复合 serving size: `"1 slice (38g)"`, `"8 fl oz (240mL)"`, `"about 12 crackers (28g)"`
- 密度表从 registry rule_sets.yaml 的 US_DENSITY_TABLE_V1 加载
- 11 个专项测试通过
- ⚠️ 注意: `_REGISTRY_PATH` 用的是 `Path(__file__).resolve().parents[2]`，不要随便改层级

**T2 parse_ingredient_label** ✅ 完成
- 文件: `src/nip_m/tools/parse_ingredient_label/baseline.py` (约 250 行)
- 递归括号解析 `_parse_segment` → `_parse_siblings`，构建 parent-child 层级
- `parent_id`/`children_ids` 已填充，alternative_parses 已生成
- Allergen 行 (`CONTAINS:`, `MAY CONTAIN:`) 识别并移入 `unresolved_items`，不生成 node
- 30 条 reference cases 全通过 span 回归
- ⚠️ 注意: T2 的 contract.py 接收 `ProductContext`（含 `ingredient_text` 字段），不是裸文本
- ⚠️ 爬过的坑: span 计算涉及多次 cleaning（% 剥离、* 剥离、trailing period 剥离），每次调整后必须跑全量 span 回归，否则很容易漏

**T3 validate_ingredient_tree** ✅ 完成
- 文件: `src/nip_m/tools/validate_ingredient_tree/baseline.py`
- validate_single: 循环检测(DFS)、双向 parent/child 一致性、span 包含、百分比区间、group 完整性、node ID 唯一性
- compare_candidates 模式通过 `candidate_trees: list[IngredientTree]` 输入
- 23 个专项测试，含 10+ 坏树检测
- ⚠️ 未完成: 计划中的 `examples/bad_trees/` 目录不存在（bad tree 测试在 test_validate_ingredient_tree.py 中内联构造）

**未完成的 Phase 1 子任务**:
- ❌ `src/nip_m/tools/parse_ingredient_label/adapters/llm.py` LLM parser adapter 未创建
- ❌ `tests/test_dual_parser_compare.py` 双 parser 对比冒烟测试未创建
- ❌ `examples/bad_trees/` 目录未创建（但 T3 测试中内联构造了 bad trees）

### Phase 2 — 非 AI Mapper 🟡 ~60%

**FDC adapter** ✅ 完成
- 文件: `src/nip_m/adapters/databases/fdc/adapter.py`
- 类: `FdcAdapter` (注意: 不是 `FDCAdapter`)
- 支持 `search()`, `get_record()`, `get_nutrients()`, `validate_record()`, `get_database_metadata()`, `list_releases()` (6 个方法，满足计划)
- DuckDB 查询 parquet 快照
- 214 个 database ID 测试 (test_database_ids.py)

**evidence_store** ✅ 完成
- 目录: `src/nip_m/evidence_store/`
- `store.py` — in-memory store (Phase 0-2) + reset_memory_store()
- `loader.py` — 从 YAML 加载 bridge 数据 (canonical_concepts.yaml, food_form_rules.yaml, synonyms.yaml, bridge.yaml)
- `promotion.py` — expert correction → evidence store → second reviewer → disagreement resolution → quality approval → benchmark/bridge 资产
- `adjudication.py` — T11 审核流程支持
- ⚠️ `bridge_entry()` 函数在 `loader.py` 中，多个测试依赖它

**T4 interpret_ingredient** ✅ 基础完成
- T4 使用 evidence_store 的 canonical_concepts 和 food_form_rules 做解释
- 3 个专项测试

**T5 search_food_database** ✅ 基本完成
- 使用 FdcAdapter 检索, 种子字典 + lexical/BM25

**T6 validate_food_record** ✅ 完成
- 测试数: 204 (大文件)
- 进入 Solver 的 ID 100% 过 T6

**T7 classify_ingredient_role** ✅ 基本完成
- 9 类 role 分类 + 三件套 policy
- 8 个专项测试

**T8 select_nutrient_proxy** ✅ 基本完成
- 多候选打分 (name + taxonomy + state + nutrient_prior + record_quality)
- abstain 路径 + 阈值
- ⚠️ 依赖 `nip_m.evaluation.baselines.score_components` 和 `nip_m.policies_loader.effective_mapping_weights` — 这两个在后续会话中被引入，如果要重命名注意更新引用

**未完成的 Phase 2 子任务**:
- Top 200 bridge seed 未全量完成 (当前只有种子条目在 evidence_store YAML 中)
- T4 food-form 规则需扩充到 ≥50 条
- OFF adapter 未实现 (只有目录占位 `src/nip_m/adapters/databases/off/`)
- NCCDB adapter 未实现

### Phase 3 — 规则引擎与 Solver 耦合 🟡 ~40%

**T9 resolve_label_constraints** ✅ 基础完成
- `baseline.py` 生成三层约束 (rounding / regulatory_tolerance / model_slack)
- `rules.py` 含规则解释骨架
- 3 个专项测试
- ⚠️ US_FDA_RULESET_VALIDATION_REPORT.md 仍为骨架，所有规则标记 `pending`

**T10 evaluate_mapping_with_solver** ✅ 基础完成
- `baseline.py` 含 lazy expansion skeleton + 振荡检测
- 接入了 `attach_constraints()` (在 nusol_t adapter 中)
- ⚠️ 当前是 Phase 0 级占位实现，用等分配置而非真实 Solver 反馈

**orchestration** ✅ 基础完成
- `src/nip_m/orchestration/routing.py` — baseline-first fallback 路由
- 3 个专项测试

**未完成的 Phase 3 子任务**:
- T9 规则引擎需做实 (钠/脂肪/蛋白/fortificant 方向性测试)
- T10 需注入真实 NuSol-T Solver 反馈
- 冻结 B3 算法结构 (当前仍是可变参数)

### Phase 4 — 专家闭环与评估 🟡 ~30%

**T11 record_expert_review** ✅ 完成
- `src/nip_m/tools/record_expert_review/baseline.py`
- 幂等去重 (idempotency_key)
- 6 类 evidence_scope 样例 (`examples/expert_reviews/`)
- 15 个专项测试

**Benchmark / 评估** 🔧 框架就绪但未跑完
- `scripts/run_benchmark.py` — benchmark runner
- `scripts/run_blind_test.py` — blind test runner
- `scripts/freeze_dataset_split.py` — split 已冻结
- `src/nip_m/evaluation/runner.py`, `metrics.py`, `baselines.py` — 评估框架
- ⚠️ 正式 benchmark 未跑: 需要先完成 ~400 条 gold annotation，然后 calibrate weights，最后跑 blind test

**未完成的 Phase 4 子任务**:
- Gold annotation 仅完成 pilot (~30 条)，正式 ~400 条未做
- 权重/阈值/路由校准未完成 (仅 validation set 校准)
- Blind test 未正式跑 (split_hash 冻结了但 benchmark 产品未标注)
- B0-B3 消融评估未出数
- A1-A4 AI adapter 对比未做
- v1.0 API 文档与失败模式报告未写

---

## 4. 关键决策与不可违背的纪律

1. **Registry 是唯一事实来源**: 代码/文档引用未在 registry 中注册的工具名、错误码、rule_id，CI 直接失败 (`scripts/lint_registry.py`)
2. **原始基准不可变**: `ProductContext.declared_values` 永存标签原值；派生值必须携带 `rule_id` 和 `derived_from`
3. **三层区间分离**: label rounding / regulatory tolerance / model slack 不得合并为统一 ±20%
4. **IngredientIntent 不含数据库 ID**: 候选只由 T5 产出、T6 验证。不要在 T4 阶段插入 DB ID
5. **conftest.py 的 autouse fixture** 👈 **极其重要**: `_reset_evidence_store_between_tests` 在每个测试间重置 in-memory store。任何 stateful 工具 (T8/T11/evidence_store) 的测试都依赖此 fixture。如果测试失败，第一件事检查这个 fixture 是否正确执行
6. **nuSol-T 耦合**: `nusol` 通过 `[tool.uv.sources]` 从 `../NuSol-T` editable 安装。`test_nusol_t.py` 用 `pytest.importorskip("nusol")` 避免 nusol 未安装时测试失败
7. **Schema 冻结**: 6 个 schema 版本为 `XXX@0.6`。`extra="ignore"` (minor 兼容)。JSON Schema 由 `scripts/export_schemas.py` 生成，禁止手改 `schemas/` 下的文件
8. **缺失营养值**: T1/T9 不得静默默认填 0，除非数据库明确记录为 0

---

## 5. 爬过的坑（不要再踩）

### 5.1 Span 字符级回归
- **问题**: T2 parser 的 span 计算极其脆弱。先后涉及: INGREDIENTS 前缀剥离、逗号分隔、括号内内容偏移、% 剥离、* 剥离、. 剥离，每一步都会改变 span 的 start/end
- **解决**: 每次调整 parser 后必须跑 `uv run pytest tests/test_spans.py -v`。30 条 reference case × 8 个 span 相关的 parametrized test = 240 个子测试，一个都不能少
- **原则**: T2 中任何 cleaning 操作先调整 end 再调整 start，先剥离后缀再剥离前缀，否则索引偏移会连环错

### 5.2 Registry 路径计算
- **问题**: T1 baseline 中 `_REGISTRY_PATH = Path(__file__).resolve().parents[2]` 容易算错
- 当前文件在 `src/nip_m/tools/normalize_product_context/baseline.py`
- `parents[0]` = baseline.py 的目录 = normalize_product_context/
- `parents[1]` = tools/
- `parents[2]` = nip_m/
- `parents[2] / "registry" / "rule_sets.yaml"` → 正确

### 5.3 测试中 T1 Input 构造
- 新版的 `T1Input` (contract.py) 增加 `servings_per_container` 可选字段
- 旧测试可能只传 `serving_size_text`，要确认 `test_normalize_product_context.py` 和 `test_end_to_end.py` 兼容

### 5.4 mypy + Pydantic
- `test_schema_examples.py` 中 `model_cls: type` 现在必须是 `model_cls: type[BaseModel]`，否则 mypy 报 `"type" has no attribute "model_json_schema"`
- 同样 `SCHEMAS: dict[str, type[BaseModel]]`，不能用裸 `type`

### 5.5 ruff 的 UP042
- `class StatusEnum(str, Enum)` 会触发 UP042 建议改用 `StrEnum`
- Phase 1 已经全部改成 `from enum import StrEnum`，新代码不要再用 `str, Enum`

### 5.6 evidence_store 的 in-memory state
- `store.py` 是全局 in-memory dict，不是 PostgreSQL
- `conftest.py` 的 autouse fixture `_reset_evidence_store_between_tests` 在每个测试前重置
- 如果某测试往 store 写了数据，后续测试看不到（被重置了）
- 如果要在测试间共享 store 状态，需要在同一个测试函数中操作

### 5.7 data/snapshots/ 不在 git 中
- FDC/OFF parquet 文件在 `data/snapshots/`，被 `.gitignore` 忽略
- CI 中通过 `scripts/create_ci_snapshots.py --force` 生成 mini FDC 快照
- 本地开发需要运行 `scripts/download_snapshots.py` 下载真实数据
- `data/snapshots/parquet` 路径: 在 `src/nip_m/paths.py` 中定义为 `SNAPSHOT_DIR`

### 5.8 测试文件中的 conftest 依赖
- `test_spans.py` 使用了 `from tests.conftest import load_reference_cases` → inlined parametrize
- `tests/__init__.py` 必须存在，否则 `ModuleNotFoundError: No module named 'tests'`

### 5.9 FDC adapter 类名
- 类名是 `FdcAdapter`，不是 `FDCAdapter`
- 导入: `from nip_m.adapters.databases.fdc.adapter import FdcAdapter`

### 5.10 Solver 跨版本兼容
- NuSol-T `nusol.solve()` 返回值在 v0.1.0 中字段名有过变化
- adapter 中 `evaluate()` 用 `dict(nusol.solve(...))` 包装确保返回 dict
- 如果 NuSol-T API 变化，只需要改 `src/nip_m/adapters/solvers/nusol_t/adapter.py`

---

## 6. 下一步推进建议

按优先级排序：

### 高优先级 — 堵漏洞
1. **补齐 Phase 1 剩余项**: 创建 LLM parser adapter stub (`adapters/llm.py`) + dual-parser compare 测试。大约 30 分钟
2. **创建 `examples/bad_trees/`**: 10 个坏树 JSON + README，供 T3 回归。大约 20 分钟
3. **补充 Phase 2 缺失的 OFF adapter**: `src/nip_m/adapters/databases/off/adapter.py`，至少 5 个方法签名

### 中优先级 — 推深度
4. **T9 规则引擎做实**: 钠/脂肪/蛋白/至少一个 fortificant 的方向性测试 + FDA report 签核
5. **Top 200 bridge seed**: 扩充 `evidence_store/` 下 YAML 中的高频配料概念桥接条目，每个经 T6 回验
6. **T10 真实 Solver 反馈**: 替换当前等分配置占位实现，注入 `nusol.solve()` 结果做 lazy expansion

### 低优先级 — Phase 4
7. **Annotation pilot 报告**: `scripts/compute_annotation_pilot.py` 跑通后，输出 timing/IAA/policy 报告，据此重估 400 条目标和专家工时
8. **权重校准**: 用 validation set (split 中已分配) 校准 T8 权重，替换 `manual_prior`
9. **Blind test**: 校准完成后跑一次 blind test，禁止回调

---

## 7. 快速上手 checklist

```bash
# 1. 同步依赖和安装
cd /Users/jinyanshan/2026-ysjin-NuSol-T/NIP-M
uv sync --dev

# 2. 下载数据快照（首次/长时间未本地同步时需要）
uv run python scripts/download_snapshots.py

# 3. 跑全量 CI
bash scripts/run_ci.sh
# 预期: ruff check ✅, ruff format ✅, mypy ✅, schema export ✅, registry lint ✅, 583 passed ✅

# 4. 只看 parser 测试
uv run pytest tests/test_spans.py tests/test_regulatory_groups.py tests/test_validate_ingredient_tree.py -v

# 5. 只看 mapper 测试
uv run pytest tests/test_database_ids.py tests/test_mapper_recall.py tests/test_interpret_ingredient.py -v

# 6. 跑 benchmark（需要 gold 标注完成后）
uv run python scripts/run_benchmark.py
```

---

## 8. 关键联系人 / 依赖

- **NuSol-T Solver**: 在 `../NuSol-T/` 下，通过 `pyproject.toml` 的 `[tool.uv.sources]` editable 依赖
- **FDC API**: api.data.gov (API key 可能需要注册)
- **CI**: `.github/workflows/ci.yml`，clone NuSol-T 后跑 `run_ci.sh`
