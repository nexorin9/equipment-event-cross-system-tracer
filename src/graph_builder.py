"""图谱构建模块 - 基于对齐结果构建 NetworkX 有向图"""
from dataclasses import dataclass
from typing import List, Dict, Tuple, Set, Optional
from datetime import timedelta

import networkx as nx
import pandas as pd

from .config import GraphSettings, DEFAULT_CONFIG


@dataclass
class GraphStats:
    """图谱统计信息"""
    num_device_nodes: int = 0
    num_his_nodes: int = 0
    num_emr_nodes: int = 0
    num_aligned_edges: int = 0
    num_unmatched_edges: int = 0
    num_inconsistent_edges: int = 0
    num_isolated_nodes: int = 0
    total_nodes: int = 0
    total_edges: int = 0


class GraphBuilder:
    """图谱构建器"""

    def __init__(self, graph_settings: Optional[GraphSettings] = None):
        """初始化图谱构建器

        Args:
            graph_settings: 图谱可视化设置
        """
        self.settings = graph_settings or DEFAULT_CONFIG.graph_settings
        self.graph: Optional[nx.DiGraph] = None
        self.device_df: Optional[pd.DataFrame] = None
        self.his_df: Optional[pd.DataFrame] = None
        self.emr_df: Optional[pd.DataFrame] = None
        self.aligned_pairs: List[Dict] = []
        self.unmatched_device: Optional[pd.DataFrame] = None
        self.unmatched_his: Optional[pd.DataFrame] = None
        self.unmatched_emr: Optional[pd.DataFrame] = None
        self.inconsistent_edges: Set[Tuple[str, str]] = set()

    def build_cross_system_graph(
        self,
        aligned_pairs: List[Dict],
        unmatched_device: pd.DataFrame,
        unmatched_his: pd.DataFrame,
        unmatched_emr: pd.DataFrame
    ) -> nx.DiGraph:
        """构建跨系统图谱

        Args:
            aligned_pairs: 对齐的事件对列表
            unmatched_device: 未匹配的设备事件
            unmatched_his: 未匹配的HIS记录
            unmatched_emr: 未匹配的EMR记录

        Returns:
            NetworkX 有向图
        """
        self.graph = nx.DiGraph()
        self.aligned_pairs = aligned_pairs
        self.unmatched_device = unmatched_device
        self.unmatched_his = unmatched_his
        self.unmatched_emr = unmatched_emr

        # 添加各类型节点（包括已对齐的）
        if unmatched_device is not None and not unmatched_device.empty:
            self.add_device_nodes(self.graph, unmatched_device)
        if unmatched_his is not None and not unmatched_his.empty:
            self.add_his_nodes(self.graph, unmatched_his)
        if unmatched_emr is not None and not unmatched_emr.empty:
            self.add_emr_nodes(self.graph, unmatched_emr)

        # 添加已对齐节点的节点和边
        self._add_aligned_nodes_and_edges(self.graph, aligned_pairs)

        # 添加跨系统边
        self.add_cross_system_edges(self.graph, aligned_pairs)

        return self.graph

    def add_device_nodes(self, graph: nx.DiGraph, device_df: pd.DataFrame) -> None:
        """添加设备事件节点

        Args:
            graph: NetworkX 图
            device_df: 设备日志 DataFrame
        """
        for _, row in device_df.iterrows():
            node_id = f"device_{row.get('log_id', row.name)}"
            node_data = {
                'node_type': 'device',
                'log_id': row.get('log_id'),
                'device_id': row.get('device_id'),
                'patient_id': row.get('patient_id'),
                'timestamp': row.get('timestamp'),
                'event_type': row.get('event_type'),
                'severity': row.get('severity'),
                'device_type': row.get('device_type'),
                'is_aligned': False
            }
            graph.add_node(node_id, **node_data)

    def add_his_nodes(self, graph: nx.DiGraph, his_df: pd.DataFrame) -> None:
        """添加HIS计费节点

        Args:
            graph: NetworkX 图
            his_df: HIS计费 DataFrame
        """
        for _, row in his_df.iterrows():
            node_id = f"his_{row.get('billing_id', row.name)}"
            node_data = {
                'node_type': 'his',
                'billing_id': row.get('billing_id'),
                'patient_id': row.get('patient_id'),
                'operation_time': row.get('operation_time'),
                'operation_type': row.get('operation_type'),
                'charge_item': row.get('charge_item'),
                'department': row.get('department'),
                'is_aligned': False
            }
            graph.add_node(node_id, **node_data)

    def add_emr_nodes(self, graph: nx.DiGraph, emr_df: pd.DataFrame) -> None:
        """添加EMR护理节点

        Args:
            graph: NetworkX 图
            emr_df: EMR护理记录 DataFrame
        """
        for _, row in emr_df.iterrows():
            node_id = f"emr_{row.get('record_id', row.name)}"
            node_data = {
                'node_type': 'emr',
                'record_id': row.get('record_id'),
                'patient_id': row.get('patient_id'),
                'execution_time': row.get('execution_time'),
                'nursing_action': row.get('nursing_action'),
                'vital_signs': row.get('vital_signs'),
                'nurse_id': row.get('nurse_id'),
                'is_aligned': False
            }
            graph.add_node(node_id, **node_data)

    def _add_aligned_nodes_and_edges(
        self,
        graph: nx.DiGraph,
        aligned_pairs: List[Dict]
    ) -> None:
        """添加已对齐节点的节点

        Args:
            graph: NetworkX 图
            aligned_pairs: 对齐的事件对列表
        """
        aligned_device_ids = set()
        aligned_his_ids = set()
        aligned_emr_ids = set()

        for pair in aligned_pairs:
            device_log = pair.get('device_log', {})
            his_record = pair.get('his_record', {})
            emr_record = pair.get('emr_record', {})

            device_id = device_log.get('log_id')
            his_id = his_record.get('billing_id')
            emr_id = emr_record.get('record_id')

            # 添加已对齐的设备节点
            if device_id and device_id not in aligned_device_ids:
                aligned_device_ids.add(device_id)
                node_id = f"device_{device_id}"
                if node_id not in graph.nodes:
                    graph.add_node(node_id, **{
                        'node_type': 'device',
                        'log_id': device_id,
                        'device_id': device_log.get('device_id'),
                        'patient_id': device_log.get('patient_id'),
                        'timestamp': device_log.get('timestamp'),
                        'event_type': device_log.get('event_type'),
                        'severity': device_log.get('severity'),
                        'device_type': device_log.get('device_type'),
                        'is_aligned': True
                    })

            # 添加已对齐的HIS节点
            if his_id and his_id not in aligned_his_ids:
                aligned_his_ids.add(his_id)
                node_id = f"his_{his_id}"
                if node_id not in graph.nodes:
                    graph.add_node(node_id, **{
                        'node_type': 'his',
                        'billing_id': his_id,
                        'patient_id': his_record.get('patient_id'),
                        'operation_time': his_record.get('operation_time'),
                        'operation_type': his_record.get('operation_type'),
                        'charge_item': his_record.get('charge_item'),
                        'department': his_record.get('department'),
                        'is_aligned': True
                    })

            # 添加已对齐的EMR节点
            if emr_id and emr_id not in aligned_emr_ids:
                aligned_emr_ids.add(emr_id)
                node_id = f"emr_{emr_id}"
                if node_id not in graph.nodes:
                    graph.add_node(node_id, **{
                        'node_type': 'emr',
                        'record_id': emr_id,
                        'patient_id': emr_record.get('patient_id'),
                        'execution_time': emr_record.get('execution_time'),
                        'nursing_action': emr_record.get('nursing_action'),
                        'vital_signs': emr_record.get('vital_signs'),
                        'nurse_id': emr_record.get('nurse_id'),
                        'is_aligned': True
                    })

    def add_cross_system_edges(
        self,
        graph: nx.DiGraph,
        aligned_pairs: List[Dict]
    ) -> None:
        """添加跨系统边（基于对齐的事件对）

        Args:
            graph: NetworkX 图
            aligned_pairs: 对齐的事件对列表
        """
        for pair in aligned_pairs:
            device_log = pair.get('device_log', {})
            his_record = pair.get('his_record', {})
            emr_record = pair.get('emr_record', {})

            device_id = device_log.get('log_id')
            his_id = his_record.get('billing_id')
            emr_id = emr_record.get('record_id')

            # 设备-HIS边
            if device_id and his_id:
                device_node = f"device_{device_id}"
                his_node = f"his_{his_id}"
                if device_node in graph.nodes and his_node in graph.nodes:
                    graph.add_edge(device_node, his_node, edge_type='device_his')
                    # 更新节点标记为已对齐
                    graph.nodes[device_node]['is_aligned'] = True
                    graph.nodes[his_node]['is_aligned'] = True

            # 设备-EMR边
            if device_id and emr_id:
                device_node = f"device_{device_id}"
                emr_node = f"emr_{emr_id}"
                if device_node in graph.nodes and emr_node in graph.nodes:
                    graph.add_edge(device_node, emr_node, edge_type='device_emr')
                    # 更新节点标记为已对齐
                    graph.nodes[device_node]['is_aligned'] = True
                    graph.nodes[emr_node]['is_aligned'] = True

            # HIS-EMR边（通过设备作为中介）
            if his_id and emr_id and device_id:
                his_node = f"his_{his_id}"
                emr_node = f"emr_{emr_id}"
                if his_node in graph.nodes and emr_node in graph.nodes:
                    graph.add_edge(his_node, emr_node, edge_type='his_emr')
                    graph.nodes[his_node]['is_aligned'] = True
                    graph.nodes[emr_node]['is_aligned'] = True

    def detect_time_inconsistencies(
        self,
        graph: nx.DiGraph,
        threshold_minutes: float = 5.0
    ) -> Set[Tuple[str, str]]:
        """检测时间不一致的边

        Args:
            graph: NetworkX 图
            threshold_minutes: 时间阈值（分钟），超过该阈值标记为不一致

        Returns:
            不一致的边集合 (source, target)
        """
        self.inconsistent_edges = set()

        for u, v, data in graph.edges(data=True):
            edge_type = data.get('edge_type', '')

            # 获取源节点和目标节点的时间戳
            u_data = graph.nodes.get(u, {})
            v_data = graph.nodes.get(v, {})

            # 根据边类型获取时间戳
            if edge_type == 'device_his':
                u_time = u_data.get('timestamp')
                v_time = v_data.get('operation_time')
            elif edge_type == 'device_emr':
                u_time = u_data.get('timestamp')
                v_time = v_data.get('execution_time')
            elif edge_type == 'his_emr':
                u_time = u_data.get('operation_time')
                v_time = v_data.get('execution_time')
            else:
                continue

            if u_time and v_time:
                # 计算时间差（分钟）
                if isinstance(u_time, str):
                    u_time = pd.to_datetime(u_time)
                if isinstance(v_time, str):
                    v_time = pd.to_datetime(v_time)

                time_diff = abs((v_time - u_time).total_seconds() / 60)

                if time_diff > threshold_minutes:
                    self.inconsistent_edges.add((u, v))
                    # 在边上标记不一致
                    graph.edges[u, v]['is_inconsistent'] = True
                    graph.edges[u, v]['time_diff_minutes'] = time_diff
                else:
                    graph.edges[u, v]['is_inconsistent'] = False
                    graph.edges[u, v]['time_diff_minutes'] = time_diff

        return self.inconsistent_edges

    def get_graph_stats(self, graph: nx.DiGraph) -> GraphStats:
        """获取图谱统计信息

        Args:
            graph: NetworkX 图

        Returns:
            GraphStats 统计对象
        """
        stats = GraphStats()

        # 统计各类型节点
        device_nodes = [n for n, d in graph.nodes(data=True) if d.get('node_type') == 'device']
        his_nodes = [n for n, d in graph.nodes(data=True) if d.get('node_type') == 'his']
        emr_nodes = [n for n, d in graph.nodes(data=True) if d.get('node_type') == 'emr']

        stats.num_device_nodes = len(device_nodes)
        stats.num_his_nodes = len(his_nodes)
        stats.num_emr_nodes = len(emr_nodes)
        stats.total_nodes = graph.number_of_nodes()

        # 统计边
        aligned_edges = []
        for u, v, d in graph.edges(data=True):
            if d.get('edge_type'):
                aligned_edges.append((u, v))

        stats.num_aligned_edges = len(aligned_edges)
        stats.num_inconsistent_edges = len(self.inconsistent_edges) if self.inconsistent_edges else 0
        stats.total_edges = graph.number_of_edges()

        # 统计孤立节点
        stats.num_isolated_nodes = sum(1 for n in graph.nodes() if graph.degree(n) == 0)

        return stats

    def get_patient_subgraph(
        self,
        graph: nx.DiGraph,
        patient_id: str
    ) -> nx.DiGraph:
        """获取指定患者的所有节点和边组成的子图

        Args:
            graph: 完整图谱
            patient_id: 患者ID

        Returns:
            仅包含该患者的子图
        """
        subgraph = nx.DiGraph()

        # 找出该患者的所有节点
        patient_nodes = []
        for node, data in graph.nodes(data=True):
            if data.get('patient_id') == patient_id:
                patient_nodes.append(node)
                subgraph.add_node(node, **data)

        # 添加这些节点之间的边
        for u, v, data in graph.edges(data=True):
            if u in patient_nodes and v in patient_nodes:
                subgraph.add_edge(u, v, **data)

        return subgraph

    def export_to_dict(self, graph: nx.DiGraph) -> Dict:
        """将图谱导出为字典格式（便于序列化为JSON）

        Args:
            graph: NetworkX 图

        Returns:
            包含节点和边的字典
        """
        nodes_data = []
        for node, data in graph.nodes(data=True):
            node_dict = {'id': node, **data}
            # 转换时间戳为字符串
            for key, value in node_dict.items():
                if isinstance(value, (pd.Timestamp, type(None))):
                    node_dict[key] = str(value) if value else None
            nodes_data.append(node_dict)

        edges_data = []
        for u, v, data in graph.edges(data=True):
            edge_dict = {'source': u, 'target': v, **data}
            edges_data.append(edge_dict)

        return {
            'nodes': nodes_data,
            'edges': edges_data,
            'metadata': {
                'num_nodes': graph.number_of_nodes(),
                'num_edges': graph.number_of_edges()
            }
        }