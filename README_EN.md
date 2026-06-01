# Equipment Event Cross-System Lineage Tracker

## Project Overview

Equipment Event Cross-System Lineage Tracker — aligns device logs (timestamp + device ID + patient ID) with HIS billing and EMR nursing records, constructing a "complete trajectory graph of a single clinical operation across multiple systems" and flagging time inconsistencies or data gaps.

## Core Features

- **Multi-Source Data Loading**: Supports CSV format loading for device logs, HIS billing, and EMR nursing records
- **Entity Alignment Engine**: Intelligently aligns events from three data sources based on patient ID + time window
- **Graph Construction**: Uses NetworkX to build cross-system event relationship graphs
- **Interactive Visualization**: Uses PyVis to generate interactive HTML graphs
- **CLI Tool**: Complete command-line interface supporting full workflow and individual subcommands

## Tech Stack

- Python 3.8+
- pandas: Data processing
- networkx: Graph construction
- pyvis: Interactive visualization
- rich: Terminal output beautification
- click: Command-line interface

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```bash
# Load data
python main.py load --data-dir data/

# Execute alignment
python main.py align --data-dir data/

# Build graph
python main.py build-graph --data-dir data/

# Generate visualization
python main.py visualize --data-dir data/ --output-dir output/

# Full pipeline
python main.py full-pipeline --data-dir data/ --output-dir output/
```

## Project Structure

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

## Use Cases

- **Information Center**: Track device abnormal events across multiple systems
- **Quality Control Office**: Discover time inconsistencies in clinical operations between HIS and nursing records
- **Operations & Maintenance**: Build complete equipment event lineage relationships