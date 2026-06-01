"""可视化模块单元测试"""
import pytest
from pathlib import Path
import pandas as pd
import networkx as nx
import json

from src.visualizer import Visualizer
from src.config import GraphSettings


class TestVisualizer:
    """测试 Visualizer 类"""

    def test_visualizer_init(self):
        """测试 Visualizer 初始化"""
        graph = nx.DiGraph()
        viz = Visualizer(graph, output_dir="output")
        assert viz.graph is graph
        assert viz.output_dir == Path("output")
        assert viz.settings is not None

    def test_build_node_tooltip_device(self):
        """测试设备节点 tooltip 构建"""
        graph = nx.DiGraph()
        graph.add_node("device_L001", node_type="device", device_id="D001",
                      patient_id="P001", timestamp="2024-01-01 10:00:00",
                      event_type="alarm", severity="critical", device_type="monitor")
        viz = Visualizer(graph)
        tooltip = viz._build_node_tooltip("device_L001", graph.nodes["device_L001"])
        assert "<b>类型:</b> DEVICE" in tooltip
        assert "<b>设备ID:</b> D001" in tooltip
        assert "<b>事件:</b> alarm" in tooltip
        assert "<b>严重度:</b> critical" in tooltip

    def test_build_node_tooltip_his(self):
        """测试 HIS 节点 tooltip 构建"""
        graph = nx.DiGraph()
        graph.add_node("his_B001", node_type="his", billing_id="B001",
                      patient_id="P001", operation_time="2024-01-01 10:05:00",
                      operation_type="检查", charge_item="血常规", department="检验科")
        viz = Visualizer(graph)
        tooltip = viz._build_node_tooltip("his_B001", graph.nodes["his_B001"])
        assert "<b>类型:</b> HIS" in tooltip
        assert "<b>收费项目:</b> 血常规" in tooltip
        assert "<b>科室:</b> 检验科" in tooltip

    def test_build_node_tooltip_emr(self):
        """测试 EMR 节点 tooltip 构建"""
        graph = nx.DiGraph()
        graph.add_node("emr_R001", node_type="emr", record_id="R001",
                      patient_id="P001", execution_time="2024-01-01 10:03:00",
                      nursing_action="给药", vital_signs="BP:120/80", nurse_id="N001")
        viz = Visualizer(graph)
        tooltip = viz._build_node_tooltip("emr_R001", graph.nodes["emr_R001"])
        assert "<b>类型:</b> EMR" in tooltip
        assert "<b>护理操作:</b> 给药" in tooltip
        assert "<b>生命体征:</b> BP:120/80" in tooltip

    def test_build_edge_tooltip(self):
        """测试边 tooltip 构建"""
        graph = nx.DiGraph()
        graph.add_node("device_L001", node_type="device")
        graph.add_node("his_B001", node_type="his")
        graph.add_edge("device_L001", "his_B001", edge_type="device_his",
                      time_diff_minutes=2.5, is_inconsistent=False)
        viz = Visualizer(graph)
        tooltip = viz._build_edge_tooltip("device_L001", "his_B001",
                                         graph.edges["device_L001", "his_B001"])
        assert "<b>边类型:</b> device_his" in tooltip
        assert "<b>时间差:</b> 2.50 分钟" in tooltip
        assert "<b>状态:</b> 一致" in tooltip

    def test_build_edge_tooltip_inconsistent(self):
        """测试不一致边 tooltip"""
        graph = nx.DiGraph()
        graph.add_node("device_L001", node_type="device")
        graph.add_node("his_B001", node_type="his")
        graph.add_edge("device_L001", "his_B001", edge_type="device_his",
                      time_diff_minutes=10.0, is_inconsistent=True)
        viz = Visualizer(graph)
        tooltip = viz._build_edge_tooltip("device_L001", "his_B001",
                                         graph.edges["device_L001", "his_B001"])
        assert "<b>状态:</b> 不一致" in tooltip

    def test_get_node_label(self):
        """测试节点标签获取"""
        graph = nx.DiGraph()
        graph.add_node("device_L001", node_type="device", device_id="D001")
        graph.add_node("his_B001", node_type="his", charge_item="血常规检查")
        graph.add_node("emr_R001", node_type="emr", nursing_action="给药")
        viz = Visualizer(graph)

        label1 = viz._get_node_label("device_L001", graph.nodes["device_L001"])
        assert "DEV:" in label1
        assert "D001" in label1

        label2 = viz._get_node_label("his_B001", graph.nodes["his_B001"])
        assert "HIS:" in label2

        label3 = viz._get_node_label("emr_R001", graph.nodes["emr_R001"])
        assert "EMR:" in label3

    def test_render_creates_html(self, tmp_path):
        """测试 HTML 文件生成"""
        graph = nx.DiGraph()
        graph.add_node("device_L001", node_type="device", device_id="D001",
                      patient_id="P001", timestamp="2024-01-01 10:00:00",
                      event_type="alarm", severity="critical", device_type="monitor",
                      is_aligned=True)
        graph.add_node("his_B001", node_type="his", billing_id="B001",
                      patient_id="P001", is_aligned=True)
        graph.add_edge("device_L001", "his_B001", edge_type="device_his",
                      is_inconsistent=False)

        output_dir = tmp_path / "output"
        output_dir.mkdir()

        viz = Visualizer(graph, output_dir=str(output_dir))
        output_path = viz.render(str(output_dir / "test_graph.html"))

        assert Path(output_path).exists()
        content = Path(output_path).read_text(encoding='utf-8')
        assert "device_L001" in content
        assert "his_B001" in content
        assert "<div id=\"mynetwork\">" in content or "mynetwork" in content

    def test_generate_summary_report(self):
        """测试统计摘要生成"""
        graph = nx.DiGraph()
        graph.add_node("device_L001", node_type="device", is_aligned=False)
        graph.add_node("device_L002", node_type="device", is_aligned=False)
        graph.add_node("his_B001", node_type="his", is_aligned=True)
        graph.add_node("emr_R001", node_type="emr", is_aligned=False)
        graph.add_edge("device_L001", "his_B001", edge_type="device_his",
                      is_inconsistent=False)

        viz = Visualizer(graph)
        report = viz.generate_summary_report()

        assert "图谱统计摘要" in report
        assert "总节点数: 4" in report
        assert "设备节点: 2" in report
        assert "HIS节点: 1" in report
        assert "EMR节点: 1" in report

    def test_export_graph_json(self, tmp_path):
        """测试 JSON 导出"""
        graph = nx.DiGraph()
        graph.add_node("device_L001", node_type="device", log_id="L001",
                      patient_id="P001", timestamp="2024-01-01 10:00:00",
                      event_type="alarm", severity="critical", device_type="monitor",
                      is_aligned=True)
        graph.add_node("his_B001", node_type="his", billing_id="B001",
                      patient_id="P001", is_aligned=True)
        graph.add_edge("device_L001", "his_B001", edge_type="device_his")

        output_dir = tmp_path / "output"
        output_dir.mkdir()

        viz = Visualizer(graph, output_dir=str(output_dir))
        output_path = viz.export_graph_json(str(output_dir / "graph.json"))

        assert Path(output_path).exists()
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        assert "nodes" in data
        assert "edges" in data
        assert len(data["nodes"]) == 2
        assert len(data["edges"]) == 1

    def test_highlight_inconsistencies(self):
        """测试高亮不一致边"""
        graph = nx.DiGraph()
        viz = Visualizer(graph)

        inconsistent_edges = {("A", "B"), ("C", "D")}
        viz.highlight_inconsistencies(inconsistent_edges)

        assert viz.inconsistent_edges == inconsistent_edges


if __name__ == '__main__':
    pytest.main([__file__, '-v'])