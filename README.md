# CodeScope

CodeScope 是一个面向研发团队的代码变更影响分析与测试规划工具，用于在需求进入开发阶段后，快速完成影响面识别、任务拆解、修改建议生成、测试方案整理和风险清单输出，帮助团队缩短需求评估与回归准备周期。

它的目标不是替代开发，而是把需求评估、影响分析和回归准备这几类高频但分散的工作整理成一条可重复执行的工程流程，让团队在进入开发前更快看清改动范围、实现重点和验证成本。

## 项目定位

- 面向真实研发流程的变更分析工具，而不是单纯的代码问答脚本
- 聚焦“需求进入开发前”的评估与准备环节
- 输出结构化结果，便于评审、排期、回归和复盘复用

## 仓库概览

- 语言：Python
- 运行方式：CLI
- 输出格式：Markdown / JSON
- 适用对象：后端研发、测试、技术负责人、项目负责人

它适合用于以下场景：

- 需求评审前，快速判断本次改动可能涉及的模块与文件
- 开发排期前，提前整理任务拆分、改造动作和验证重点
- 回归测试前，输出主流程、异常流程和边界场景的测试建议
- 项目复盘时，保留结构化的变更分析记录

## 核心能力

- 读取需求文档并提炼主流程、异常流程与验收重点
- 扫描目标仓库，定位与需求关键词相关的核心文件和函数
- 输出文件级改造建议，包括状态流转、异常处理、日志与幂等控制
- 生成测试计划，覆盖主流程、重复请求、回滚与集成验证场景
- 汇总变更风险，形成结构化分析报告

## 处理流程

```text
需求输入
  -> 需求摘要与任务拆解
  -> 仓库扫描与代码定位
  -> 文件级修改建议生成
  -> 测试方案设计
  -> 风险清单汇总
  -> Markdown / JSON 报告输出
```

## 项目结构

```text
.
├── main.py
├── codescope/
├── sample_repo/
├── sample_requirement.md
├── tests/
├── CONTRIBUTING.md
├── LICENSE
├── ROADMAP.md
└── .gitignore
```

## 快速开始

### 1. 使用默认样例运行

```bash
python main.py --mode rule
```

运行完成后会在 `artifacts/` 目录生成：

- `agent_report.md`
- `agent_report.json`

### 2. 分析自定义需求与仓库

```bash
python main.py --repo your_repo --requirement your_requirement.md --mode auto
```

### 3. 启用模型增强分析

如果已配置外部模型接口，可通过环境变量启用增强分析能力：

```bash
set OPENAI_API_KEY=your_key
set OPENAI_MODEL=gpt-4.1
```

在 `auto` 模式下，系统会优先使用模型接口；未配置时则回退到本地规则引擎。

## 输出内容

生成报告默认包含以下部分：

- 需求摘要
- 成功指标
- 任务拆解
- 目标文件列表
- 修改建议
- 测试计划
- 风险清单

## 示例业务场景

仓库内置了一组订单取消自动退款场景的样例代码，用于演示以下分析流程：

- 已支付订单取消后的退款处理
- 库存回补逻辑识别
- 幂等与重复请求风险检查
- 关键状态变更测试设计

## 测试

```bash
python -m pytest tests/test_workflow.py
```

## 架构说明

```mermaid
flowchart LR
    A["Requirement Input"] --> B["Planner"]
    B --> C["Repository Scanner"]
    C --> D["Impact Locator"]
    D --> E["Change Advisor"]
    E --> F["Test Planner"]
    F --> G["Risk Reviewer"]
    G --> H["Markdown / JSON Report"]
```

## 模块说明

- `main.py`：命令行入口，负责加载参数并触发分析流程
- `codescope/workflow.py`：整体编排层，串联需求分析、代码扫描、建议生成与报告输出
- `codescope/agents.py`：任务拆解、定位、建议、测试规划和风险评审等核心处理逻辑
- `codescope/repo_tools.py`：仓库扫描、关键词提取、文件打分与代码读取工具
- `codescope/llm.py`：外部模型接口封装，用于增强分析结果
- `tests/test_workflow.py`：基础流程验证

## 版本记录

- `v0.1.0`
  初始版本，支持需求解析、影响文件定位、修改建议生成、测试计划输出和 Markdown / JSON 报告导出

## 开发说明

- 版本规划见 [ROADMAP.md](ROADMAP.md)
- 协作规范见 [CONTRIBUTING.md](CONTRIBUTING.md)
- 许可证见 [LICENSE](LICENSE)
