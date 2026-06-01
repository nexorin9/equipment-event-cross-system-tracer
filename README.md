# 设备事件跨系统血缘追踪系统

## 项目概述

设备事件跨系统血缘追踪系统 — 将设备日志（时间戳+设备ID+患者ID）与 HIS 计费、EMR 护理记录对齐，构建「一个临床操作在多个系统中的完整轨迹图谱」，标记时间不一致或数据缺失。

## 核心功能

- **多源数据加载**：支持设备日志、HIS 计费、EMR 护理记录的 CSV 格式加载
- **实体对齐引擎**：基于患者ID+时间窗口将三个数据源的事件进行智能对齐
- **图谱构建**：使用 NetworkX 构建跨系统事件关系图谱
- **交互可视化**：使用 PyVis 生成可交互的 HTML 图谱
- **CLI 工具**：完整的命令行界面，支持完整流程和各个子命令

## 技术栈

- Python 3.8+
- pandas：数据处理
- networkx：图谱构建
- pyvis：交互式可视化
- rich：终端美化输出
- click：命令行界面

## 安装

```bash
pip install -r requirements.txt
```

## 快速开始

```bash
# 加载数据
python main.py load --data-dir data/

# 执行对齐
python main.py align --data-dir data/

# 构建图谱
python main.py build-graph --data-dir data/

# 生成可视化
python main.py visualize --data-dir data/ --output-dir output/

# 完整流程
python main.py full-pipeline --data-dir data/ --output-dir output/
```

## 项目结构

```
equipment-event-cross-system-tracer/
├── .gitignore
├── README.md
├── requirements.txt
├── buymeacoffee.png
├── main.py
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── data_loader.py
│   ├── entity_aligner.py
│   ├── graph_builder.py
│   ├── visualizer.py
│   ├── cli.py
│   └── logger.py
├── data/
│   ├── device_log.csv
│   ├── his_billing.csv
│   ├── emr_nursing.csv
│   └── DATA_DICT.md
├── tests/
│   ├── __init__.py
│   ├── test_data_loader.py
│   ├── test_entity_aligner.py
│   ├── test_graph_builder.py
│   └── test_visualizer.py
├── output/
├── example/
│   ├── run_full_pipeline.sh
│   ├── run_full_pipeline.bat
│   └── sample_commands.md
└── scripts/
    └── generate_demo_data.py
```

## 使用场景

- 信息科：追踪设备异常事件在多个系统中的关联
- 质控办：发现临床操作在 HIS 和护理记录中的时间不一致
- 运维：构建完整的设备事件血缘关系

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
