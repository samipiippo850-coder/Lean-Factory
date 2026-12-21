# Lean Factory

**让模型在 Lean 4 中逐步证明定理，回看每次失败与恢复。**

**Inspect how an agent proves a Lean 4 theorem, one tactic at a time.**

[中文](#zh) · [English](#en) · [安装 / Setup](#setup) · [数据 / Data](#data)

## [在线体验 / Open demo](https://samipiippo850-coder.github.io/Lean-Factory/)

<a href="https://samipiippo850-coder.github.io/Lean-Factory/"><img src="examples/demo-qr.png" alt="扫码体验 Lean Factory / Scan to open Lean Factory" width="225" height="225"></a>

扫码或点击上方链接，直接在浏览器中查看证明路径、错误恢复与奖励试算。无需安装 Lean 或登录。也可以打开 [Qwen 与本地策略的实录](https://samipiippo850-coder.github.io/Lean-Factory/replay.html)。

Scan or click to explore proof paths, recovery and rewards in your browser. No Lean installation or account required. [View recorded Qwen and local runs](https://samipiippo850-coder.github.io/Lean-Factory/replay.html).

在线教学版仅回放已验证的例题。验证新题或调用 Qwen 请使用下方本地版。

The hosted demo replays verified examples. Use the local setup below for new proofs or live Qwen inference.

![Lean Factory v2.5 — Qwen and two local agents proving multiplication commutativity](examples/live.png)

<a id="zh"></a>
## 中文

Lean Factory 把智能体的选择与 Lean 的判断放在同一条时间线上。输入一个目标，选择 Qwen 或两种本地策略，查看每个动作执行前后的目标、失败、回退和奖励。全部目标关闭后，工作台用 Lean 再次检查完整证明。

### 三种体验方式

- **无需安装**：下载仓库后在浏览器打开 [证明实录](examples/replay.html) 或 [教学工作台](examples/offline.html)。前者精选成功场次，后者可逐步查看证明路径、数据集、智能体、奖励实验、训练管理与评测中心。离线页面仅用于教学，不能启动训练或验证新题。
- **本机实时验证**：按下方安装说明运行 WebUI。推荐先点“分支回退”，选择两种本地策略。已知 P，要证明 P → Q ∨ P 中的析取目标。目标优先直接选右支，深度优先先选左支，连续失败后回退，改用右支。点击第 4 至 6 步可查看目标如何恢复。
- **云端 Qwen 对照**：配置自己的 PyTRIO 采样检查点，选择“乘法交换”，同时勾选三个智能体。它们从同一目标依次独立运行。上图这次 Qwen 使用 `exact Nat.mul_comm _ _`，本地目标优先策略使用 `ring`，两份证明均通过。云端结果与延迟会变化。

现场版支持单字母命题、自然数、整数和实数的受限目标表达式，不能直接粘贴任意 Lean 源码。工具拒绝表示未送入 Lean，验证失败表示动作没有通过，超时表示未得到完整响应。页面使用独立演示计分，推进 +0.10、失败 −0.20、回退本身 0、完整证明复核通过 +1.00。

### 实验发现

历史 miniF2F 短题评测中，每组 630 次。相比 SFT，GRPO 首步多完成 4 次，最终少完成 2 次。双方首步都失败的 238 次中，SFT 恢复 32 次，GRPO 恢复 30 次。OPD 与 SFT 共同首错的 243 次中分别恢复 28 和 35 次。共同首错不保证错误动作相同。差异集中于少数题目，现有数据不足以确定算法排名。

<a id="en"></a>
## English

Lean Factory pairs each agent decision with the proof state returned by Lean. Compare Qwen with two local policies, inspect failed tactics and rollbacks, and review the final script. Once all goals close, the workbench checks the complete proof again in Lean.

### Three ways to try it

- **Offline**. Download the repository and open the [recorded proofs](examples/replay.html) or [teaching workbench](examples/offline.html) in a browser. The former shows selected successes. The latter covers proof paths, datasets, agents, rewards, training and evaluation with teaching examples. Neither runs training or verifies new inputs.
- **Live local verification**. Follow the setup below. Select 分支回退 (branch recovery) and both local policies. For `P → Q ∨ P`, the goal-directed policy chooses the right branch after introducing P. Depth-first search tries the left branch, fails twice and backtracks. Inspect steps 4–6 to see how it recovers.
- **Qwen comparison**. Configure your own PyTRIO sampling checkpoint. Select 乘法交换 (multiplication commutativity) and all three agents. They run sequentially from the same goal. In the screenshot, Qwen used `exact Nat.mul_comm _ _` and the goal-directed policy used `ring`. Both passed verification. Latency and outputs vary.

The live UI is in Chinese. It accepts restricted expressions with single-letter propositions and variables over natural numbers, integers or reals. An unsupported action is rejected before Lean runs. A failed tactic and a cloud timeout are separate outcomes. Demo scores award +0.10 for progress, −0.20 for failure, zero for rollback itself and +1.00 for a verified proof.

### Findings

On the historical miniF2F subset, GRPO solved four more trials on step one than SFT but finished with two fewer verified proofs. Of 238 paired trials where both failed initially, SFT recovered 32 and GRPO recovered 30. Among 243 shared initial failures for SFT and OPD, they recovered 35 and 28 respectively. Initial failures can involve different actions. The differences cluster on a few problems and do not establish a reliable ranking.

<a id="setup"></a>
## 安装与运行 / Setup

Python 3.11–3.12, Git, [elan](https://lean-lang.org/install/). 在仓库根目录的虚拟环境执行。Run from the repository root in a virtual environment.

~~~sh
elan toolchain install leanprover/lean4:v4.19.0
python -m pip install -r requirements.txt
python -X utf8 demo.py
python -m unittest test_env test_live25
~~~

原版 Gymnasium 工作台 / Original Gymnasium studio:

~~~sh
python -m streamlit run studio.py --server.address 127.0.0.1
~~~

实时版还需要匹配版本的 Mathlib 和 Pantograph。首次构建需要网络、磁盘空间和本机编译工具。The live workbench also needs matching Mathlib and Pantograph builds. The initial build needs network access, disk space and a native toolchain.

~~~sh
git clone --branch v4.19.0 --depth 1 https://github.com/leanprover-community/mathlib4.git .tools/mathlib
cd .tools/mathlib
lake exe cache get
cd ../..
git clone https://github.com/stanford-centaur/Pantograph.git .tools/Pantograph
cd .tools/Pantograph
git checkout 3d65f6a69ee097108e11afa9df17893e0d94e6bc
lake build repl
cd ../..
python -X utf8 live25.py --open
~~~

[本机页面 / Local UI](http://127.0.0.1:8628/) · 等待 Lean 就绪。只在可信本机运行，一次一个证明请求。Wait for Lean to load. Keep this single-session service on trusted localhost. Existing installations can set absolute paths via `LEAN_BIN`, `MATHLIB_DIR`, `PANTOGRAPH_DIR`. Set `RUN_LEAN25=1` before running `python -m unittest test_lean25` for real Lean integration checks.

**可选云端推理 / Optional cloud inference**

安装 `python -m pip install pytrio==0.2.13`，按 PyTRIO SDK 要求在本机配置凭据，设置 `QWEN_BASE_MODEL` 和 `QWEN_CHECKPOINT` 后重启。选择 Qwen 会将公开目标、证明状态和动作历史发送到 PyTRIO，可能计费。请勿提交凭据、私密题目或检查点地址。

Install the SDK above, configure its credentials locally, set both environment variables to your Qwen model ID and matching sampling checkpoint, then restart. Selecting Qwen sends the goal, state and action history to PyTRIO and may incur fees. Keep secrets and checkpoint identifiers out of Git. Local policies require no cloud account.

<a id="data"></a>
## 实验数据 / Evaluation data

[逐次结果 / Paired trials](results/paired.csv) · [彩排记录 / Rehearsal](results/rehearsal.csv) · [复算 / Recompute](summarize.py)

~~~sh
python -X utf8 summarize.py
~~~

70 道历史短题 × 3 个训练种子 × 3 个推理种子，每组 630 次，共 1,890 次。下表为各步累计通过次数。

70 previously used problems × 3 training seeds × 3 inference seeds per method. The counts below are cumulative. The 1,890 trials are repeated measurements on 70 problems.

| 方法 / Method | Step 1 | Step 2 | Step 3 | Step 4 | 通过率 / Final |
|---|---:|---:|---:|---:|---:|
| SFT | 321 | 355 | 381 | 387 | 61.43% |
| GRPO | 325 | 360 | 379 | 385 | 61.11% |
| OPD | 317 | 348 | 368 | 379 | 60.16% |

- 学生 / Student: Qwen3.5-4B. SFT: LoRA rank 16, 6 steps, batch 16, Adam LR 0.00008. GRPO: 2 rounds, 6 groups per round, 4 trajectories per group, LR 0.000015. OPD 教师 / teacher: Qwen3.8-27B.
- 历史评测 / Historical evaluation: training seeds 101, 202, 303; inference seeds 17, 42, 2026; temperature 0.8, 16 tokens per step, 4 steps per trial. 每组至少一次解出 44 题。Each method solved 44 distinct problems at least once.
- 现场推理 / Live sampling: temperature 0.25, up to 64 tokens per step. 与历史训练评测分开统计。The live checkpoint and sampling protocol differ from the historical comparison.

| 现场目标 / Live goal | 策略 / Agent | 通过 / Solved per start | 其余结果 / Other outcomes |
|---|---|---:|---|
| x * y = y * x | Qwen | 4/5 | 1 cloud timeout |
| x + 0 = x | Qwen | 2/3 | 1 stopped |
| x + y = y + x | Qwen | 1/3 | 2 stopped after repeated rejected actions |
| P → Q ∨ P | Local pair | 5/5 | Both verified in each run |

彩排表仅统计修复后已启动的尝试。另有一次并发冲突未启动，修复前 9 次云端调用未得到有效动作。这些是演示选题记录，不能推断泛化能力。

The rehearsal table counts starts after the fix. One busy request never started. Nine earlier cloud attempts returned no valid action before the fix. These small samples informed demo selection only.

**字段 / Fields**: `name, train, infer` 共同标识配对 / identify a pair. `ok` 最终通过 / solved, `first` 首步闭合 / solved immediately, `failed` 首步失败 / first action failed, `recovered` 首错后通过 / recovered, `multi` 成功保留多步 / multiple retained tactics in a solved proof, `steps` 总尝试步数 / attempted steps. In the rehearsal log, `batch,trial` identify a session and `group_seconds` is shared across its agents. Do not sum it across rows.

本发布包含环境、推理适配器、演示页面与评测数据。训练服务内部代码、原始提示、模型权重和私有检查点不随仓库分发。

This release includes the environments, inference adapter, demo pages and evaluation outcomes. It excludes private training infrastructure, raw prompts, weights and hosted checkpoints.
