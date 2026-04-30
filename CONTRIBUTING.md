# Contributing

## 开发环境

- Python 3.13+
- 建议使用虚拟环境运行依赖与测试

## 本地运行

```bash
python main.py --mode rule
```

## 测试

```bash
python -m pytest tests/test_workflow.py
```

## 提交建议

- 保持模块职责单一，优先在 `codescope/` 目录内按能力拆分代码
- 新增分析逻辑时，尽量同步补充测试用例
- 对外文案优先保持工程化、产品化表达，避免临时演示性质的描述

## 推荐改进方向

- 新语言和新项目结构的识别规则
- 更精细的文件打分与命中理由
- 更贴近实际研发流程的测试计划模板
