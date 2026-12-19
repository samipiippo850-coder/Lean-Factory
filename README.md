# Lean Factory

**An interactive Lean 4 environment for learning proof tactics.**

Lean Factory 研究一个问题：当 Lean 给出当前目标和可用假设时，智能体能否学会选择下一条证明指令（tactic），直到 Lean 接受整个证明？

这个公开版提供 Gymnasium 环境、交互式证明工作台和命令行示例。你可以亲自选择 tactic，查看目标如何变化，也可以用 Python 策略控制同一个环境。所有步骤都由本机 Lean 4 检查，无需模型账号。

## 试着完成一个证明

```lean
example (A B C : Prop) : A → B → B ∧ (A ∨ C) := by
  intro
  intro
  apply And.intro
  assumption
  left
  assumption
```

从已知的 A 和 B 出发，先把结论拆成 B 与 A ∨ C 两个目标。第一个目标可以直接引用假设。第二个目标选择左侧的 A，就能再次引用假设完成证明。

在工作台里，试着在第一步选择 `assumption`。Lean 会解释为什么这一步无法完成证明。已接受的步骤保持不变，你可以改用 `intro` 继续。完成后可以下载 `.lean` 文件。

## 在本地运行

安装 [Lean 和 elan](https://lean-lang.org/install/)，准备 Python 3.11 或 3.12。在仓库目录下执行以下命令，建议使用独立的 Python 虚拟环境。

```bash
elan toolchain install leanprover/lean4:v4.19.0
lean --version
python -m pip install -r requirements.txt
python -X utf8 demo.py
python -m streamlit run studio.py --server.address 127.0.0.1
```

命令行示例用固定的指令序列演示证明过程。看到 `Proof accepted by Lean.` 表示验证通过。如果系统找不到 `lean`，可将环境变量 `LEAN_BIN` 指向可执行文件。运行 `python -m unittest test_env` 检查环境。

## 用 Python 接入策略

```python
from lean_factory import LeanEnv

with LeanEnv() as env:
    obs, info = env.reset()
    print(info["goal"])
    action = env.actions.index("intro")
    obs, reward, terminated, truncated, info = env.step(action)
    print(info["error"] or info["goal"])
```

`env.actions` 列出可选指令。策略可以读取 `info["goal"]`，选择动作索引，再根据 Lean 的反馈继续。`terminated` 表示证明完成，`truncated` 表示步数已用尽。环境会在本机执行 Lean，请只使用可信的定理源码。

## 我们如何用 Qwen 训练证明策略

在研究项目中，我们使用 Qwen 作为策略模型，在 PyTRIO 上开展了监督微调（SFT）和强化学习（GRPO）训练。监督微调让模型从示范证明中学习如何根据目标提出 tactic。强化学习阶段，模型与 Lean 逐步交互，使用验证反馈更新策略。

```mermaid
flowchart LR
    A[当前证明目标] --> B[Qwen 选择 tactic]
    B --> C[Lean 检查]
    C -->|还有目标或返回错误| A
    C -->|全部目标关闭| D[证明完成]
```

评估时，我们在相同的证明任务上对照不同阶段的模型，分别检查单步指令能否执行、完整证明能否通过 Lean 验证。

本仓库展示交互环境。演示使用手写策略，未加载 Qwen。训练代码、数据、模型权重、训练配置和实验结果均未发布。
