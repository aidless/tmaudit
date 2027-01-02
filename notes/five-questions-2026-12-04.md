# 五问：tmaudit（2026-12-04）

题面：`.agent-memory/prompts/five-questions.md`（唯一载体）。本轮**只审不改**：不修改项目源码/数据/配置，不 commit，不 push；所有复现脚本写在 `/tmp`，不写进项目。机器层基线 `.agent-memory/five-questions/tmaudit.md` 标 `auto`，本文件是升级后的 `full` 版。

verifier（本轮实跑，命令原文 + 关键输出原文；下列每行数字均附命令或路径作为 source）：
- `timeout 120 python3 scripts/resource-guard.py --check` → `EXIT=0`（命令输出；本机负载红线本轮未触发，重活仍一律 `nice -n 10`）。
- `git -C tmaudit status --porcelain` → ` M .github/workflows/pr-checks.yml` + `?? tests/test_repo_hygiene.py`（命令输出）；`git -C tmaudit diff --stat` → `1 file changed, 22 insertions(+), 5 deletions(-)`（命令输出）。这两处是**并发他人改动**，本轮未碰，不得据本文件声称工作树干净。
- `git -C tmaudit rev-parse HEAD` → `5515140a9ca277c0b06fdc15b42df363ed74b3d2`（命令输出）；`git -C tmaudit log -1 --oneline` → `5515140 chore(lint,hygiene): 清理未用导入/无占位 f-string（ruff F401/F541）+ 修 F821/F811 真缺陷；补 .gitattributes/.editorconfig/dependabot`（命令输出）。
- `python3 -V` → `Python 3.12.3`；`python3 -m pytest --version` → `pytest 7.4.4`（命令输出）；`pyproject.toml:10` 声明 `requires-python = ">=3.9"`，`pyproject.toml:7` 声明 `version = "0.5.2"`（文件行）。
- `cd tmaudit && find src -name '*.py' -not -path '*/__pycache__/*' -print0 | xargs -0 wc -l | tail -1` → `5681 total`；`tests` 同命令 → `6225 total`；`find . -name '*.py' -not -path './.git/*' -not -path '*/__pycache__/*' ...` → `15268 total`；`.sh` 同命令 → `55 total`（命令输出）。
- `cd tmaudit && nice -n 10 timeout 120 python3 -m pytest -rs` → `268 passed, 3 skipped in 5.23s`，`PYTEST_EXIT=0`（`/tmp/tmaudit_pytest.log` 输出）。skip 原因：`tests/test_forge_happy.py:92` 与 `:132` 的 `PAPER1/PAPER5_CONSOLIDATED research dir not present`，`tests/test_paper_configs.py:203` 的 `_verify_TEMPLATE.py not found`（命令原文 `-rs` 输出）。
- `cd tmaudit && /usr/bin/time -f 'wall=%e s user=%U sys=%S maxrss=%M KB' nice -n 10 timeout 120 python3 -m tmaudit.cli verify --paper-dir "$TMP" --cache-info`（`$TMP` 为 `examples/sample-paper` 的临时副本）→ `TOTAL: 6 findings (HIGH=0, MEDIUM=1, LOW=5)`，`[WRITE] ... verify_generic.py (78,421 chars)`，`wall=0.45 s user=0.25 sys=0.07 maxrss=24152 KB`，`VERIFY_EXIT=0`（`/tmp/tmaudit_verify.log` 输出）。
- `cd tmaudit && /usr/bin/time -f ... nice -n 10 timeout 120 python3 -m cProfile -s cumulative "$TMP/verify_generic.py"` → `28641 function calls (28029 primitive calls) in 0.120 seconds`，`wall=0.27 s user=0.14 sys=0.09 maxrss=18920 KB`；热点 `re/__init__.py:280(_compile)` `76` 次累计 `0.117 s`、`__init__.py:226(compile)` `72` 次累计 `0.111 s`（`/tmp/tmaudit_prof.log` 输出）。
- `cd tmaudit && nice -n 10 timeout 120 python3 /tmp/tmaudit_dead_scan.py . src tests scripts tmaudit_example_plugin case-studies` → `FILES 47 DEFS 501 ZERO_NAME_USE 306`（本轮临时 AST 扫描脚本 `/tmp/tmaudit_dead_scan.py`，非项目文件；计数含 `__init__`/`__call__` 等 dunder 与 pytest 测试函数，是**上界不是可删量**）。
- `cd tmaudit && nice -n 10 timeout 120 python3 /tmp/tmaudit_fq_repro.py` → `REPRO_EXIT=0`，三条复现输出见 §3（本轮临时脚本 `/tmp/tmaudit_fq_repro.py`，非项目文件）。

---

## 1. 把这段代码的性能提升 100 倍（题面 `.agent-memory/prompts/five-questions.md:29`）<!-- 来源: .agent-memory/prompts/five-questions.md:29 -->

**裁决：不采纳（本轮只审不改，实测提升 0 倍；100 倍目标与底物量纲不匹配）。** 证据：未改任何代码（并发改动见 verifier 的 `git status` 输出，均非本轮产生）；基线见 verifier 的 `wall=0.45 s` 与 `wall=0.27 s`（命令输出）。

- 端到端基线：`verify --paper-dir` 在 `569 chars` 的 sample paper 上 → `TOTAL: 6 findings`、`wall=0.45 s user=0.25 sys=0.07 maxrss=24152 KB`（`/tmp/tmaudit_verify.log` 命令输出；`569 chars` 来自同日志 `Size:   569 chars`）。题面目标 `100` 倍（`.agent-memory/prompts/five-questions.md:29`）意味着约 `4.5 ms`（由 `0.45 s / 100` 得出，来源：前述 time 输出 + 题面行），低于单次 CPython 冷启动 + 一次 78,421 字符脚本落盘的开销（脚本大小来自同日志 `[WRITE] ... (78,421 chars)`）。
- 瓶颈依据（profile 不是猜测）：`cProfile` → `28641 function calls ... in 0.120 seconds`，其中 `re/__init__.py:280(_compile)` 调用 `76` 次累计 `0.117 s`、`__init__.py:226(compile)` `72` 次累计 `0.111 s`（`/tmp/tmaudit_prof.log` 输出）。生成脚本 `src/tmaudit/templates/verify_TEMPLATE.py` 在模块级批量 `re.compile`，每次 fork 后由新子进程重新编译（`src/tmaudit/forge.py:332-340`、`src/tmaudit/cli.py:111-114`）。profile 比直跑慢（`0.120 s` vs `wall=0.27 s`，两个命令输出），只用于定位，不当加速比。
- 真实可达收益：本轮未实施优化，实测倍数 `0`（`git status` 中无本轮源码变更，来源：verifier 的命令输出）。若做「规则表一次编译、跨 paper 复用」是常数级而非 100 倍，且需改变「每篇一个子进程」的执行契约（`src/tmaudit/cli.py:199-204`）；**该收益未测量**，不写为成果。

## 2. 删掉一半代码，同时保留所有功能（题面 `.agent-memory/prompts/five-questions.md:33`）<!-- 来源: .agent-memory/prompts/five-questions.md:33 -->

**裁决：不采纳（可证安全删除量 0 行；静态零引用是上界，逐个看都在承担公开 API 或测试功能）。** 证据：`wc -l` 与测试输出见 verifier；本轮未删任何代码（并发改动见 `git status` 输出）。

- 规模：`src` `5681 total`、`tests` `6225 total`、全仓 Python `15268 total`、shell `55 total`（verifier 中四条 `wc -l` 命令输出）。要删一半即约 `7634` 行（由 `15268 / 2` 得出，来源：前述全仓 `wc -l` 输出）。
- 功能保全判据：`nice -n 10 timeout 120 python3 -m pytest -rs` → `268 passed, 3 skipped in 5.23s`，`PYTEST_EXIT=0`（`/tmp/tmaudit_pytest.log` 输出）；本轮未删测试、未放宽断言（`git status --porcelain` 无本轮测试改动，来源：verifier 命令输出）。
- 死符号扫描：`FILES 47 DEFS 501 ZERO_NAME_USE 306`（`/tmp/tmaudit_dead_scan.py` 命令输出）。逐类看：dunder（`src/tmaudit/cache.py __init__`、`src/tmaudit/plugins.py __call__`，同输出）由协议调用；pytest 测试函数（`tests/test_c6_threshold.py test_c6_flags_three_or_more_occurrences` 等，同输出）由 runner 按名发现；`src/tmaudit/forge.py fork_all`（同输出）是 `forge` 公开 API（签名见 `src/tmaudit/forge.py:372-378`）。无调用 ≠ 无人使用，保守可证安全删除量为 `0` 行（判定依据：上述输出 + `src/tmaudit/forge.py:372-378`）。
- 重复/过度抽象：`src/tmaudit/templates/verify_TEMPLATE.py` `1897` 行（`wc -l src/tmaudit/*.py src/tmaudit/templates/*.py ...` 输出，见 verifier 规模命令来源）是唯一规则载体；`pyproject.toml:73-78` 明确不注册核心 entry-point、每类检查静态接线（`src/tmaudit/templates/verify_TEMPLATE.py:1819-1830`）。拆开它只会制造新的分发面，不是合法瘦身来源。

## 3. 找出所有潜在的边界条件和逻辑漏洞（题面 `.agent-memory/prompts/five-questions.md:37`）<!-- 来源: .agent-memory/prompts/five-questions.md:37 -->

**裁决：采纳（六类已枚举，发现 3 条可复现真漏洞；本轮不修，列待办）。** 方法：按输入域 / 并发 / 失败注入 / 资源上限 / 时序 / 权限逐类扫；「所有」不可证，只报可复现项与已查判据。复现统一来自 `cd tmaudit && nice -n 10 timeout 120 python3 /tmp/tmaudit_fq_repro.py` → `REPRO_EXIT=0`（命令输出）。

**3.1 `--llm-budget` 是死旗：文档承诺的 LLM C7 兜底永远不会触发（输入域 / 配置）— 真漏洞** — `src/tmaudit/cli.py:452-455`、`src/tmaudit/cli.py:484-487`、`src/tmaudit/templates/verify_TEMPLATE.py:1822-1824`、`src/tmaudit/llm_fallback.py:8-11`
```python
# cli.py:452-455（verify）/ cli.py:484-487（audit-all）：只解析，从不传递
p_verify.add_argument('--llm-budget', type=int, default=0, ...)
# verify_TEMPLATE.py:1822-1824：调用点只传 2 个实参，c7_llm_budget 取默认 0
all_findings += run_check(
    'C7', check_c7_citation_context, tex,
    int(CHECKS_CONFIG.get('c7_max_ceremonial', 2)))
```
复现：`grep -n -A2 "'C7', check_c7_citation_context" src/tmaudit/templates/verify_TEMPLATE.py` → 调用点仅 `tex` 与阈值两个实参（命令输出）；本轮复现脚本生成 fork 后命中函数定义 `V1_C7_CALL 'check_c7_citation_context(\n    tex: str,\n    c7_max_ceremonial: int = 2,\n    c7_llm_budget: int = 0,\n) -> ...'`（`/tmp/tmaudit_fq_repro.py` 输出），确认 `c7_llm_budget` 默认 `0`。`src/tmaudit/llm_fallback.py:8-11` 却把 `tmaudit verify --paper 5 --llm-budget 50` 写成启用方式。用户按文档开启并按预算付费预期运行，实际一次 LLM 都不调用（`src/tmaudit/templates/verify_TEMPLATE.py:801` 的 `if c7_llm_budget > 0:` 恒假）。修法：CLI 把预算写进 fork 脚本的 `CHECKS_CONFIG` 或环境变量，调用点显式传第 3 参；验证：`--llm-budget 1` 加本地 stub endpoint 必须收到 `1` 次请求。

**3.2 scipy 缺失时 C8 功效静默取 0.5，欠功效永远不报（失败注入）— 真漏洞** — `src/tmaudit/templates/verify_TEMPLATE.py:1193-1199`、`:1217-1230`、`:1155`、`:1401-1406`
```python
norm = _c8_try_scipy()
if norm is None:
    return 0.5  # fallback: assume adequate power   # :1225-1227
...
_C8_POWER_UNDERPOWERED = 0.50                      # :1155
if power < _C8_POWER_UNDERPOWERED:                  # :1402
```
复现：`python3 /tmp/tmaudit_fq_repro.py`（`sys.modules['scipy'] = None` 后加载生成的 verify 脚本）→ `V2_POWER 0.5 UNDERPOWERED_THRESHOLD 0.5`（命令输出）。返回值恰等于阈值，判据 `power < 0.50` 恒假，`MED: ... underpowered` 分支（`src/tmaudit/templates/verify_TEMPLATE.py:1402-1406`）在依赖缺失时永不触发，报告显示 `C8 [OK]` 而非「未计算」。`pyproject.toml:53-58` 承认无 scipy 时四个 C8 测试会失败，但生产路径选择静默兜底。修法：缺依赖时令 C8 返回 `ERROR/unknown` 并在 `run_check` 记 observation failure（同文件 `:1768` 已有 crashed-check 语义），不用 0.5 充当结果；验证：屏蔽 scipy 后同一论文必须产出 `C8` 非 OK 状态。

**3.3 插件缓存键不含 config/refs.bib，阈值收紧后仍返回陈旧 finding（时序 / 状态）— 真漏洞** — `src/tmaudit/plugins.py:410-416`、`:421-436`、`src/tmaudit/cache.py:90-114`
```python
_cache.plugin_cache_key(paper_n=paper_n, plugin_name=name,
                        plugin_version=plugin_version,
                        main_tex=tex)   # 无 config、无 refs.bib
```
复现：`V3_FINDINGS cfg250_cached= 1 cfg300_cached= 1 cfg300_fresh= 0` 与 `V3_STALE_MESSAGE Abstract is 260 words; limit is 250. Consider trimming.`（`/tmp/tmaudit_fq_repro.py` 输出）。同一 `main.tex` 上把 `c11_long_abstract_threshold` 从 `250` 放宽到 `300`，插件直接跑应为 `0` 条，但缓存命中仍吐出旧的 `1` 条，且消息里的 `limit is 250` 与新配置矛盾。根因：`src/tmaudit/plugins.py:397-398` 明确从 config 读启用项，示例插件 `tmaudit_example_plugin/tmaudit_example_plugin/checks.py:147-151` 也按 config 阈值判定，键却不含 config（`src/tmaudit/cache.py:113`）。修法：键加入 config 的相关字段哈希与 refs.bib 内容哈希，或插件显式声明依赖的 config key；验证：同一 tex 不同阈值下 `audit_plugins` 结果必须不同。

**已查无命中的类（给判据，不是「无需修改」）：**
- 并发：`src/tmaudit/plugins.py:404` 每次调用新建 `CacheDB`，`src/tmaudit/cli.py:111-114` 子进程串行执行；但 `grep -n 'global ' src/tmaudit/*.py` → `src/tmaudit/plugins.py:198: global _LOADER_CACHE, _LOADER_CACHE_LOADED` 与 `:252: global _LOADER_CACHE_LOADED`（命令输出），存在共享可变 loader 缓存；CLI 在三个插件子命令入口调用 `reset_loader_cache()`（`src/tmaudit/cli.py:331,340,368`）作缓解，本轮未做并发注入复现，故不计入 3 条真漏洞。`268 passed`（`/tmp/tmaudit_pytest.log` 输出）未覆盖并发。
- 资源上限：`subprocess.run` 三处（`src/tmaudit/cli.py:111`、`:137`、`:199`）均无 `timeout=`，静态判据明确；本轮未做挂起注入复现，故不计入 3 条真漏洞，进 §5.3 待办。
- 权限：核心包 `grep -n 'subprocess|eval\(|exec\(|shell=True|os\.system' src/tmaudit` 命中 `src/tmaudit/cli.py:111,137,199` 与 `src/tmaudit/templates/compile_check_TEMPLATE.py:47` 共 4 处 `subprocess.run`（命令输出），无 `shell=True`；仓库根 `_act_simulate.py:186-191` 有 `shell=True` 执行 `ci.yml` 的 `run:` 行，但它是开发者本地 CI 模拟器、非安装包路径（`pyproject.toml:87-92` 只打包 `src/tmaudit*`）。`src/tmaudit/cache.py:59` 的 `C:\Users\Public\AppData\Local` 是 Windows `LOCALAPPDATA` 缺省时的硬编码回退，本机 Linux 不命中（`src/tmaudit/cache.py:54-61`）。
- 输入域其余：`--paper` 对 verify/compile/plugins 均有白名单校验（`src/tmaudit/cli.py:76-78`、`:126-128`、`:393-399`）；`--paper N/--paper-dir DIR` 互斥由 `src/tmaudit/cli.py:71-75` 处理。
- 失败注入其余：C8 的 d/p 解析失败同样回落 `0.5`（`src/tmaudit/templates/verify_TEMPLATE.py:1446-1450`），本轮未单独复现，与 3.2 同族，列待办不重复计数。

## 4. 假设你有无限时间，重新审视整个技术方案（题面 `.agent-memory/prompts/five-questions.md:41`）<!-- 来源: .agent-memory/prompts/five-questions.md:41 -->

**裁决：采纳 1 条真该改的方向（把「每篇论文 fork 一份 78,421 字符脚本 + 起子进程」改成规则表进程内复用），不采纳整体重写。** 证据如下。

- 当前方案最贵的决定：`verify` 每次都把 `1897` 行模板实例化成 `verify_generic.py`（`wc -l src/tmaudit/templates/verify_TEMPLATE.py` → `1897`，来源：verifier 规模命令）写成 `78,421 chars`（`/tmp/tmaudit_verify.log` 输出），再以 `subprocess.run([sys.executable, str(target)], cwd=target.parent)` 执行（`src/tmaudit/cli.py:108-114`；`src/tmaudit/forge.py:319-341`）。代价就是每个子进程重新编译全部正则：`cProfile` 中 `re/__init__.py:280(_compile)` `76` 次累计 `0.117 s`（`/tmp/tmaudit_prof.log` 输出），以及每篇论文目录都残留一份生成脚本（README 用临时副本规避：`README.md:50-52`）。
- 如果今天重做：保留 `verify_TEMPLATE.py` 作为唯一规则源，但把 `CHECKS_CONFIG` 作为参数注入同一模块，由 `main(config=...)` 在进程内顺序跑多篇；fork 脚本仅作为可选的「可检查/可编辑产物」（`README.md:50-52`）保留。这不改任何检查结论（`src/tmaudit/templates/verify_TEMPLATE.py:1819-1830` 的判定逻辑不动），只改执行路径与缓存边界。
- 迁移成本与回滚点：影响面为 `src` `5681 total` 行与 `tests` `6225 total` 行（verifier 中 `wc -l` 输出）、`plugin` 缓存契约（`src/tmaudit/plugins.py:410-416`）、以及 zipapp 分发合同（`src/tmaudit/forge.py:40-55`、`pyproject.toml:94-100`）。回滚点是单个 commit：底物 HEAD `5515140a9ca277c0b06fdc15b42df363ed74b3d2`（`git rev-parse HEAD` 输出），`git revert` 即可；但工作树已有他人未提交改动（` M .github/workflows/pr-checks.yml`、`?? tests/test_repo_hygiene.py`，来源：verifier 的 `git status` 输出），回滚前必须与其作者协调。人力和墙钟**未测量**，不写估算数字。
- 真该改 vs 更优雅：真该改 = §3 三条（死旗、C8 fail-open、陈旧缓存）+ 上述执行路径；只更优雅 = 把 `audit-all`/`plugins`/`compile` 合成一个大 CLI，会破坏 `README.md:93-100` 的分类界面与 `pyproject.toml:70-71` 的入口契约，不采纳。
- 交叉检查：方案层的进程内复用只改变第 1 条的计算成本，收益未测量，不能声称 100 倍（`git status` 无本轮源码变更、无优化实测）；第 2 条「删一半」仍不成立，因为 `1897` 行模板是唯一规则源、`6225` 行测试承载 `268 passed`（两个数字来源：verifier 的 `wc -l` 与 pytest 输出）。

## 5. 以顶级工程师的标准，把这个项目重新打磨一遍（题面 `.agent-memory/prompts/five-questions.md:45`）<!-- 来源: .agent-memory/prompts/five-questions.md:45 -->

**裁决：采纳（列出 3 项有判据的差距；本轮只审不改，改动列待办）。**

| # | 现状证据 | 差距 | 改法 | 验证方式 |
|---|---|---|---|---|
| 5.1 | `src/tmaudit/cli.py:452-455`、`:484-487` 解析 `--llm-budget` 但从不传递；`src/tmaudit/templates/verify_TEMPLATE.py:1822-1824` 调用点只传 `tex` 与阈值；`src/tmaudit/llm_fallback.py:8-11` 把它写成启用方式（复现 `V1_C7_CALL ... c7_llm_budget: int = 0`，来源：`/tmp/tmaudit_fq_repro.py` 输出） | 文档承诺的开关在 CLI 路径上不可达，用户以为启用了付费兜底实则一次不调用 | CLI 把预算注入 fork 脚本 `CHECKS_CONFIG`，调用点显式传第 3 参 | `--llm-budget 1` + 本地 stub endpoint 收到恰好 `1` 次请求；默认 `0` 时零请求 |
| 5.2 | `src/tmaudit/templates/verify_TEMPLATE.py:1225-1227` 在 scipy 缺失时返回 `0.5`，恰等于 `:1155` 的 `_C8_POWER_UNDERPOWERED = 0.50`（复现 `V2_POWER 0.5 UNDERPOWERED_THRESHOLD 0.5`，来源：复现脚本输出） | 依赖缺失被静默转成「功效充足」，欠功效检查在缺 scipy 的机器上永不触发 | 缺依赖记为 `unknown`/`ERROR` 并进入 `:1768` 的 crashed-check 语义 | 屏蔽 scipy 后同一论文 C8 非 OK；装有 scipy 时 `268 passed` 基线不变（来源：`/tmp/tmaudit_pytest.log`） |
| 5.3 | `src/tmaudit/cli.py:111`、`:137`、`:199` 三处 `subprocess.run` 无 `timeout=`；`tests/test_forge_happy.py:92`、`:132` 与 `tests/test_paper_configs.py:203` 三条 skip 让本地/远端环境差异吞掉覆盖（`SKIPPED` 原文，来源：`/tmp/tmaudit_pytest.log`） | 子进程挂起时 CLI 无上界；「通过」里含 3 条环境性未测，跟 `268 passed` 混在一起 | 给子进程加可配置 `timeout` 并把 skip 改为显式 `xfail`/环境探测输出 | 注入一个 sleep 脚本必须 exit≠0 并打印超时；ci.yml 在无 research dir 时输出「未测 3 项」而非静默 skip |

不属于本轮的差距：`README.md:47-48` 自述 PyPI `0.5.1` 落后于仓库 `0.5.2`（`pyproject.toml:7` 为 `0.5.2`，两个文件行），属发布节奏不是缺陷；CI 工作流存在（`ls .github/workflows` 输出 `ci.yml` 等，命令输出），本轮未验证远端实跑结果，不写「CI 全绿」。

---

## 待办 / 未做

- **未做（本轮只审不改）**：3.1 CLI 预算透传、3.2 C8 缺依赖不伪装 OK、3.3 插件缓存键纳入 config/refs.bib、5.3 子进程 timeout 与 skip 显式化、第 4 条进程内规则复用。建议顺序：先补 3.1/3.2 的可失败测试，再修 3.1/3.2/3.3，最后做执行路径重构并与 `268 passed`（来源：`/tmp/tmaudit_pytest.log` 输出）对账。
- **做不到**：`100 倍` 性能目标（基线 `wall=0.45 s`，100 倍约 `4.5 ms`，低于一次 fork 落盘 + 子进程启动；实测提升 `0 倍`，来源：`/tmp/tmaudit_verify.log` 输出与 `git status` 无本轮源码变更）；「找出所有边界」的穷尽性证明（六类已枚举，`3` 条可复现漏洞见 §3，来源：`/tmp/tmaudit_fq_repro.py` 输出）；`subprocess.run` 挂起与 C8 d/p 回落 `0.5`（`src/tmaudit/templates/verify_TEMPLATE.py:1446-1450`）本轮未做失败注入复现，不计入真漏洞数。
- **没做**：不改源码/数据/配置、不提交、不 push；工作树中的 ` M .github/workflows/pr-checks.yml`、`?? tests/test_repo_hygiene.py`（来源：`git -C tmaudit status --porcelain` 输出）是并发他人改动，本轮未碰。
- **一句话总结**：先修 `--llm-budget` 死旗和 C8 缺依赖静默取 `0.5`——两者都让审计报告显示「已检查」而实际检查没跑（`src/tmaudit/cli.py:452-455`、`src/tmaudit/templates/verify_TEMPLATE.py:1225-1227`，复现来源：`/tmp/tmaudit_fq_repro.py` 输出）。
