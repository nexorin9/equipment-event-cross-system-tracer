"""可视化模块 - 使用 pyvis 生成交互式 HTML 图谱"""
import json
from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional

from pyvis.network import Network
import networkx as nx

from .config import GraphSettings, DEFAULT_CONFIG


class Visualizer:
    """交互式图谱可视化器"""

    def __init__(
        self,
        graph: nx.DiGraph,
        output_dir: str = "output",
        graph_settings: Optional[GraphSettings] = None
    ):
        """初始化可视化器

        Args:
            graph: NetworkX 有向图
            output_dir: 输出目录
            graph_settings: 图谱可视化设置
        """
        self.graph = graph
        self.output_dir = Path(output_dir)
        self.settings = graph_settings or DEFAULT_CONFIG.graph_settings
        self.inconsistent_edges: Set[Tuple[str, str]] = set()

        # 确保输出目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 初始化 pyvis 网络
        self.net = Network(
            directed=True,
            bgcolor=self.settings.bg_color if hasattr(self.settings, 'bg_color') else "#ffffff",
            font_color="#333333",
            height="750px",
            width="100%",
            filter_menu=False,
            select_menu=True
        )

        # 禁用物理引擎（便于布局控制）
        if not self.settings.physics_enabled:
            self.net.set_options("""
            var options = {
                "physics": {
                    "enabled": false
                }
            }
            """)
        else:
            self.net.set_options("""
            var options = {
                "physics": {
                    "enabled": true,
                    "forceAtlas2Based": {
                        "gravitationalConstant": -50,
                        "centralGravity": 0.01,
                        "springLength": 200,
                        "springConstant": 0.08
                    },
                    "maxVelocity": 50,
                    "solver": "forceAtlas2Based",
                    "timestep": 0.35,
                    "stabilization": {
                        "iterations": 150,
                        "updateInterval": 25
                    }
                }
            }
            """)

    def configure_node_styles(self) -> None:
        """根据节点类型设置节点颜色、大小"""
        for node_id, data in self.graph.nodes(data=True):
            node_type = data.get('node_type', 'unknown')
            is_aligned = data.get('is_aligned', False)

            # 根据节点类型设置颜色
            if node_type == 'device':
                color = self.settings.device_node_color
            elif node_type == 'his':
                color = self.settings.his_node_color
            elif node_type == 'emr':
                color = self.settings.emr_node_color
            else:
                color = self.settings.unmatched_node_color

            # 未对齐节点使用灰色
            if not is_aligned:
                color = self.settings.unmatched_node_color

            # 设置节点大小（根据 severity 或其他属性）
            size = self.settings.node_size_min
            if node_type == 'device':
                severity = data.get('severity', 'info')
                if severity == 'critical':
                    size = self.settings.node_size_max
                elif severity == 'warning':
                    size = (self.settings.node_size_min + self.settings.node_size_max) // 2

            # 标题（tooltip）
            title = self._build_node_tooltip(node_id, data)

            # 形状
            shape = "dot"
            if node_type == 'device':
                shape = "diamond"
            elif node_type == 'his':
                shape = "square"
            elif node_type == 'emr':
                shape = "triangle"

            self.net.add_node(
                node_id,
                label=self._get_node_label(node_id, data),
                title=title,
                color=color,
                size=size,
                shape=shape,
                **{
                    'font': {'size': self.settings.font_size}
                }
            )

    def _build_node_tooltip(self, node_id: str, data: Dict) -> str:
        """构建节点的 tooltip 文本

        Args:
            node_id: 节点ID
            data: 节点数据

        Returns:
            HTML 格式的 tooltip
        """
        node_type = data.get('node_type', 'unknown')
        lines = [f"<b>类型:</b> {node_type.upper()}", f"<b>ID:</b> {node_id}"]

        if node_type == 'device':
            lines.extend([
                f"<b>设备ID:</b> {data.get('device_id', 'N/A')}",
                f"<b>患者ID:</b> {data.get('patient_id', 'N/A')}",
                f"<b>时间:</b> {data.get('timestamp', 'N/A')}",
                f"<b>事件:</b> {data.get('event_type', 'N/A')}",
                f"<b>严重度:</b> {data.get('severity', 'N/A')}",
                f"<b>设备类型:</b> {data.get('device_type', 'N/A')}"
            ])
        elif node_type == 'his':
            lines.extend([
                f"<b>计费ID:</b> {data.get('billing_id', 'N/A')}",
                f"<b>患者ID:</b> {data.get('patient_id', 'N/A')}",
                f"<b>操作时间:</b> {data.get('operation_time', 'N/A')}",
                f"<b>操作类型:</b> {data.get('operation_type', 'N/A')}",
                f"<b>收费项目:</b> {data.get('charge_item', 'N/A')}",
                f"<b>科室:</b> {data.get('department', 'N/A')}"
            ])
        elif node_type == 'emr':
            lines.extend([
                f"<b>记录ID:</b> {data.get('record_id', 'N/A')}",
                f"<b>患者ID:</b> {data.get('patient_id', 'N/A')}",
                f"<b>执行时间:</b> {data.get('execution_time', 'N/A')}",
                f"<b>护理操作:</b> {data.get('nursing_action', 'N/A')}",
                f"<b>生命体征:</b> {data.get('vital_signs', 'N/A')}",
                f"<b>护士ID:</b> {data.get('nurse_id', 'N/A')}"
            ])

        lines.append(f"<b>已对齐:</b> {'是' if data.get('is_aligned') else '否'}")
        return "<br>".join(lines)

    def _get_node_label(self, node_id: str, data: Dict) -> str:
        """获取节点的显示标签

        Args:
            node_id: 节点ID
            data: 节点数据

        Returns:
            标签字符串
        """
        node_type = data.get('node_type', '')
        if node_type == 'device':
            return f"DEV:{data.get('device_id', node_id.split('_')[1] if '_' in node_id else node_id)}"
        elif node_type == 'his':
            return f"HIS:{data.get('charge_item', node_id.split('_')[1] if '_' in node_id else node_id)[:10]}"
        elif node_type == 'emr':
            return f"EMR:{data.get('nursing_action', node_id.split('_')[1] if '_' in node_id else node_id)}"
        return node_id

    def configure_edge_styles(self) -> None:
        """根据边类型设置边的颜色、宽度"""
        for u, v, data in self.graph.edges(data=True):
            edge_type = data.get('edge_type', '')
            is_inconsistent = data.get('is_inconsistent', False)

            # 设置颜色
            if is_inconsistent:
                color = self.settings.inconsistent_edge_color
            else:
                color = self.settings.consistent_edge_color

            # 设置宽度
            width = 1.0
            if is_inconsistent:
                width = 3.0
            time_diff = data.get('time_diff_minutes', 0)
            if time_diff > 0:
                width = min(max(width, float(time_diff) * 0.5), self.settings.edge_width_max)

            # 边的标题
            title = self._build_edge_tooltip(u, v, data)

            # 箭头配置
            arrows = "to"
            if edge_type == 'his_emr':
                arrows = "to"

            self.net.add_edge(
                u, v,
                color=color,
                width=width,
                arrows=arrows,
                title=title,
                **{
                    'smooth': {'enabled': True, 'type': 'continuous'}
                }
            )

    def _build_edge_tooltip(self, u: str, v: str, data: Dict) -> str:
        """构建边的 tooltip 文本

        Args:
            u: 源节点ID
            v: 目标节点ID
            data: 边数据

        Returns:
            HTML 格式的 tooltip
        """
        edge_type = data.get('edge_type', 'unknown')
        lines = [f"<b>边类型:</b> {edge_type}"]

        time_diff = data.get('time_diff_minutes')
        if time_diff is not None:
            lines.append(f"<b>时间差:</b> {time_diff:.2f} 分钟")

        is_inconsistent = data.get('is_inconsistent', False)
        lines.append(f"<b>状态:</b> {'不一致' if is_inconsistent else '一致'}")

        return "<br>".join(lines)

    def highlight_inconsistencies(self, inconsistent_edges: Set[Tuple[str, str]]) -> None:
        """高亮标记不一致边

        Args:
            inconsistent_edges: 不一致的边集合
        """
        self.inconsistent_edges = inconsistent_edges

    def render(self, output_path: str) -> str:
        """生成交互式 HTML 文件

        Args:
            output_path: 输出文件路径

        Returns:
            输出文件的绝对路径
        """
        # 清空网络
        self.net.nodes = []
        self.net.edges = []

        # 配置节点和边
        self.configure_node_styles()
        self.configure_edge_styles()

        # 生成 HTML
        output_file = Path(output_path)
        self.net.save_graph(str(output_file))

        return str(output_file.absolute())

    def generate_summary_report(self) -> str:
        """生成图谱统计摘要

        Returns:
            摘要文本
        """
        if self.graph is None:
            return "图谱为空"

        # 统计各类型节点
        device_nodes = [n for n, d in self.graph.nodes(data=True) if d.get('node_type') == 'device']
        his_nodes = [n for n, d in self.graph.nodes(data=True) if d.get('node_type') == 'his']
        emr_nodes = [n for n, d in self.graph.nodes(data=True) if d.get('node_type') == 'emr']

        aligned_nodes = [n for n, d in self.graph.nodes(data=True) if d.get('is_aligned')]
        isolated_nodes = [n for n in self.graph.nodes() if self.graph.degree(n) == 0]

        # 统计边
        total_edges = self.graph.number_of_edges()
        inconsistent_edges = sum(1 for u, v, d in self.graph.edges(data=True) if d.get('is_inconsistent'))

        lines = [
            "=" * 50,
            "图谱统计摘要",
            "=" * 50,
            f"总节点数: {self.graph.number_of_nodes()}",
            f"  - 设备节点: {len(device_nodes)}",
            f"  - HIS节点: {len(his_nodes)}",
            f"  - EMR节点: {len(emr_nodes)}",
            f"总边数: {total_edges}",
            f"不一致边数: {inconsistent_edges}",
            f"已对齐节点数: {len(aligned_nodes)}",
            f"孤立节点数: {len(isolated_nodes)}",
            "=" * 50
        ]

        return "\n".join(lines)

    def export_graph_json(self, output_path: str) -> str:
        """导出图谱为 JSON 格式

        Args:
            output_path: 输出文件路径

        Returns:
            输出文件的绝对路径
        """
        from .graph_builder import GraphBuilder

        builder = GraphBuilder()
        graph_dict = builder.export_to_dict(self.graph)

        output_file = Path(output_path)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(graph_dict, f, ensure_ascii=False, indent=2, default=str)

        return str(output_file.absolute())

    def generate_patient_html(self, patient_id: str, patient_graph: nx.DiGraph) -> str:
        """为指定患者生成独立的 HTML 图谱

        Args:
            patient_id: 患者ID
            patient_graph: 患者子图

        Returns:
            输出文件的绝对路径
        """
        # 创建独立的可视化器
        patient_viz = Visualizer(
            patient_graph,
            output_dir=str(self.output_dir),
            graph_settings=self.settings
        )

        output_path = self.output_dir / f"patient_{patient_id}_graph.html"
        return patient_viz.render(str(output_path))