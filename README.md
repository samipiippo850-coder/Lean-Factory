<h1 align="center">Lean Factory</h1>

<p align="center">
  <strong>在 Lean 4 中比较 AI 证明策略，逐步追查模型如何出错、如何恢复。</strong><br>
  Compare proof agents in Lean 4 and trace how they recover from failed tactics.
</p>

<p align="center">
  <a href="https://samipiippo850-coder.github.io/Lean-Factory/"><strong>在线体验 · Try the demo</strong></a>　/　
  <a href="https://samipiippo850-coder.github.io/Lean-Factory/replay.html">证明实录 · Replays</a>　/　
  <a href="#en">English</a>　/　
  <a href="#setup">安装 · Setup</a>　/　
  <a href="#data">实验数据 · Results</a>
</p>

[![Lean Factory v2.5 — Qwen and two local agents proving multiplication commutativity](examples/live.png)](https://samipiippo850-coder.github.io/Lean-Factory/)

<a href="https://samipiippo850-coder.github.io/Lean-Factory/"><img align="right" src="examples/demo-qr.png" width="138" alt="扫码体验 / Scan to open the demo"></a>

**一分钟体验**　打开[在线工作台](https://samipiippo850-coder.github.io/Lean-Factory/)，点击橙色的 `exact hp`，再点最后一步的同名指令。第一次需要证明整个合取命题，最后只剩下 `P`。同一条指令为何先失败、后成功，关键就在当前目标。

**Quick tour**　Open the [workbench](https://samipiippo850-coder.github.io/Lean-Factory/) and select the orange `exact hp`, then the same tactic at the end. The first goal is a conjunction. The last goal is just `P`, which `hp` proves directly.

<br clear="right">

## 同一道题，三种策略

自然数乘法交换律只需要一行 Lean 证明。可如果只看最终脚本，就看不到智能体曾经尝试过什么。

```lean
example (x y : Nat) : x * y = y * x := by
  exact Nat.mul_comm _ _
```

| 智能体 | 一次实际运行中的动作 | 最终保留的证明 | 演示得分 |
|---|---|---|---:|
| Qwen3.5-4B | 直接引用乘法交换律 | `exact Nat.mul_comm _ _` | +1.00 |
| 目标优先 | 用 `ring` 化简 | `ring` | +1.00 |
| 深度优先 | `simp` 和 `omega` 先后失败，随后改用 `ring` | `ring` | +0.60 |

两种本地策略最终交给 Lean 的脚本完全相同，深度优先多尝试了两次。Lean Factory 保留执行前后的目标、动作和回退记录，方便区分工具拒绝、Lean 验证失败和云端超时。最终脚本还要经过整体验证。

### 选择使用方式

| 想做什么 | 入口 | 需要什么 |
|---|---|---|
| 观察证明路径、调整奖励 | [在线教学版](https://samipiippo850-coder.github.io/Lean-Factory/) 或 [离线 HTML](examples/offline.html) | 浏览器 |
| 回看 Qwen 与本地策略的成功案例 | [四道证明实录](https://samipiippo850-coder.github.io/Lean-Factory/replay.html) 或 [离线实录](examples/replay.html) | 浏览器 |
| 输入新目标，查看 Lean 实时反馈 | [本机工作台](#setup) | Lean 4、Mathlib、Pantograph |
| 接入自己的模型 | [Qwen 推理配置](#cloud) | 本机工作台与 PyTRIO 采样检查点 |
| 核对历史实验数字 | [逐次记录](results/paired.csv) 与 [复算脚本](summarize.py) | Python 标准库 |

**试一次回退**　在本机页面点“分支回退”，选择两种本地策略。对 `P → Q ∨ P`，目标优先引入假设后直接选右支。深度优先先尝试左支。点击第 4 至 6 步，查看它如何撤销 `left`、选择 `right`，再用 `assumption` 完成证明。

在线版只回放已验证的教学轨迹。下载仓库后可双击两个 HTML 文件断网使用。实时版接受单字母命题和自然数、整数、实数上的受限目标表达式。任意 Lean 源码、完整训练流水线和模型权重不在本次发布范围内。

<a id="en"></a>

## English

Lean Factory records the goal before and after each tactic, keeps failed attempts visible and checks the completed script in Lean. This lets you distinguish an unsupported action from a Lean error or a cloud timeout.

In one run on `x * y = y * x`, Qwen3.5-4B used `exact Nat.mul_comm _ _`. The goal-directed policy solved it with `ring`. Depth-first search tried `simp` and `omega` before succeeding with `ring`. The two local policies produced identical final scripts, but only the trace reveals the two extra attempts.

- **Explore in a browser.** The [teaching workbench](https://samipiippo850-coder.github.io/Lean-Factory/) replays verified examples and lets you change rewards. The [recorded runs](https://samipiippo850-coder.github.io/Lean-Factory/replay.html) show selected successes. Download [offline.html](examples/offline.html) and [replay.html](examples/replay.html) to use them without a network connection.
- **Verify new goals.** Follow [Setup](#setup). The Chinese-language UI accepts single-letter propositions and restricted expressions over natural numbers, integers and reals. Choose 分支回退 (branch recovery) and both local agents. For `P → Q ∨ P`, inspect steps 4–6 to see depth-first search undo `left`, choose `right` and finish with `assumption`.
- **Compare models.** Bring your own [PyTRIO sampling checkpoint](#cloud) or [recompute the published results](#data) with Python alone. The release includes the environments and inference adapter. It excludes the private training pipeline, prompts, credentials and weights.

<a id="setup"></a>

## 安装与运行 / Setup

Python 3.11–3.12, Git, [elan](https://lean-lang.org/install/). 先激活 Python 虚拟环境，再执行以下命令。Activate a Python virtual environment before running these commands.

~~~sh
git clone https://github.com/samipiippo850-coder/Lean-Factory.git
cd Lean-Factory
elan toolchain install leanprover/lean4:v4.19.0
python -m pip install -r requirements.txt
python -X utf8 demo.py
python -m unittest test_env test_live25
~~~

### 基础工作台 / Gymnasium studio

~~~sh
python -m streamlit run studio.py --server.address 127.0.0.1
~~~

### 实时证明 / Live verification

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

<a id="cloud"></a>

### 可选云端推理 / Optional Qwen inference

安装 `python -m pip install pytrio==0.2.13`，按 PyTRIO SDK 要求在本机配置凭据，设置 `QWEN_BASE_MODEL` 和 `QWEN_CHECKPOINT` 后重启。选择 Qwen 会将公开目标、证明状态和动作历史发送到 PyTRIO，可能计费。请勿提交凭据、私密题目或检查点地址。

Install the SDK above, configure its credentials locally, set both environment variables to your Qwen model ID and matching sampling checkpoint, then restart. Selecting Qwen sends the goal, state and action history to PyTRIO and may incur fees. Keep secrets and checkpoint identifiers out of Git. Local policies require no cloud account.

<a id="data"></a>

## 实验数据 / Results

**GRPO 在第一步多完成了 4 次证明，到第四步却比 SFT 少完成 2 次。** 首步之后，SFT 又完成了 66 次，GRPO 完成了 60 次。每种方法都在 44 道不同的题上至少成功过一次。

**GRPO solved four more trials than SFT on the first step but finished two behind.** After step one, SFT solved 66 additional trials and GRPO solved 60. Each method solved 44 distinct problems at least once.

[逐次结果 / Paired trials](results/paired.csv) · [彩排记录 / Rehearsal](results/rehearsal.csv) · [复算 / Recompute](summarize.py)

~~~sh
python -X utf8 summarize.py
~~~

70 道 miniF2F 历史短题 × 3 个训练种子 × 3 个推理种子，每组 630 次，共 1,890 次。下表为各步累计通过次数。

70 previously used miniF2F problems × 3 training seeds × 3 inference seeds per method. The counts below are cumulative. The 1,890 trials are repeated measurements on 70 problems.

| 方法 / Method | Step 1 | Step 2 | Step 3 | Step 4 | 通过率 / Final |
|---|---:|---:|---:|---:|---:|
| SFT | 321 | 355 | 381 | 387 | 61.43% |
| GRPO | 325 | 360 | 379 | 385 | 61.11% |
| OPD | 317 | 348 | 368 | 379 | 60.16% |

当双方首步都失败时，SFT 与 GRPO 分别恢复了 32/238 和 30/238 次。另一组配对中，SFT 与 OPD 分别恢复了 35/243 和 28/243 次。两组题目组合不同，首步错误也可能不同，不能据此确定算法排名。

Among 238 paired trials where SFT and GRPO both failed initially, they recovered 32 and 30 times respectively. For SFT and OPD the counts were 35 and 28 out of 243. These subsets differ and the first failed actions can differ too. The results do not establish a reliable ranking.

<details>
<summary>训练与评测配置 / Training and evaluation settings</summary>

- 学生 / Student: Qwen3.5-4B. SFT: LoRA rank 16, 6 steps, batch 16, Adam LR 0.00008. GRPO: 2 rounds, 6 groups per round, 4 trajectories per group, LR 0.000015. OPD 教师 / teacher: Qwen3.8-27B.
- 历史评测 / Historical evaluation: training seeds 101, 202, 303; inference seeds 17, 42, 2026; temperature 0.8, 16 tokens per step, 4 steps per trial. 每组至少一次解出 44 题。Each method solved 44 distinct problems at least once.
- 现场推理 / Live sampling: temperature 0.25, up to 64 tokens per step. 与历史训练评测分开统计。The live checkpoint and sampling protocol differ from the historical comparison.

</details>

<details>
<summary>现场彩排与异常记录 / Live runs and interruptions</summary>

| 现场目标 / Live goal | 策略 / Agent | 通过 / Solved per start | 其余结果 / Other outcomes |
|---|---|---:|---|
| `x * y = y * x` | Qwen | 4/5 | 1 cloud timeout |
| x + 0 = x | Qwen | 2/3 | 1 stopped |
| x + y = y + x | Qwen | 1/3 | 2 stopped after repeated rejected actions |
| P → Q ∨ P | Local pair | 5/5 | Both verified in each run |

彩排表仅统计修复后已启动的尝试。另有一次并发冲突未启动，修复前 9 次云端调用未得到有效动作。这些是演示选题记录，不能推断泛化能力。

The rehearsal table counts starts after the fix. One busy request never started. Nine earlier cloud attempts returned no valid action before the fix. These small samples informed demo selection only.

演示计分独立于训练奖励。推进 +0.10，失败 −0.20，回退本身 0，整证通过 +1.00。

Demo scoring is separate from training rewards. Progress earns +0.10, failure costs 0.20, rollback itself scores zero and a verified proof earns +1.00.

</details>

<details>
<summary>CSV 字段说明 / Data dictionary</summary>

| Field | 中文 | English |
|---|---|---|
| `name`, `train`, `infer` | 定理名、训练种子、推理种子 | Pairing key across methods |
| `ok`, `first` | 最终通过、首步直接完成 | Solved by the end, solved immediately |
| `failed`, `recovered` | 首步失败、首错后通过 | Failed initially, recovered after initial failure |
| `multi`, `steps` | 成功脚本保留多步、总尝试步数 | Multiple retained tactics in a successful script, total attempts |
| `batch`, `trial` | 彩排场次标识 | Rehearsal session key |
| `group_seconds` | 整组耗时，跨智能体不重复累加 | Shared session duration. Count once per group. |

</details>

## 代码导航 / Code map

| 模块 / Component | 源码 / Source |
|---|---|
| Gymnasium 环境 / Base environment | [lean_factory.py](lean_factory.py) · [demo.py](demo.py) |
| Lean 状态与回退 / State and rollback | [proof16.py](proof16.py) · [pantograph_backend.py](pantograph_backend.py) |
| 策略与推理 / Policies and sampling | [arena25.py](arena25.py) · [qwen25.py](qwen25.py) |
| 实时工作台 / Live workbench | [live25.py](live25.py) · [live25.html](live25.html) |
| 测试 / Tests | [Gymnasium](test_env.py) · [WebUI adapter](test_live25.py) · [Lean integration](test_lean25.py) |
