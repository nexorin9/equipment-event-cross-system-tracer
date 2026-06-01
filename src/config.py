"""配置文件 - 设备事件跨系统血缘追踪系统"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any


@dataclass
class GraphSettings:
    """图谱可视化设置"""
    node_size_min: int = 20
    node_size_max: int = 60
    edge_width_min: float = 0.5
    edge_width_max: float = 5.0
    device_node_color: str = "#FF6B6B"
    his_node_color: str = "#4ECDC4"
    emr_node_color: str = "#45B7D1"
    unmatched_node_color: str = "#95A5A6"
    consistent_edge_color: str = "#2ECC71"
    inconsistent_edge_color: str = "#E74C3C"
    font_size: int = 12
    physics_enabled: bool = True


@dataclass
class Config:
    """主配置类"""
    # 数据目录（相对于项目根目录）
    data_dir: Path = field(default_factory=lambda: Path("data"))

    # 输出目录
    output_dir: Path = field(default_factory=lambda: Path("output"))

    # 时间窗口分钟数（用于事件对齐）
    time_window_minutes: int = 5

    # 图谱设置
    graph_settings: GraphSettings = field(default_factory=GraphSettings)

    # 日志设置
    log_dir: Path = field(default_factory=lambda: Path("logs"))
    log_level: str = "INFO"

    # 数据文件路径
    device_log_file: str = "device_log.csv"
    his_billing_file: str = "his_billing.csv"
    emr_nursing_file: str = "emr_nursing.csv"


# 默认配置实例
DEFAULT_CONFIG = Config()


def get_config() -> Config:
    """获取默认配置"""
    return DEFAULT_CONFIG


def update_config(**kwargs) -> Config:
    """更新配置（返回新实例）"""
    config = Config()
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    return config
