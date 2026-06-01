"""图谱构建模块单元测试"""
import pytest
from datetime import timedelta
import pandas as pd
import networkx as nx

from src.graph_builder import GraphBuilder, GraphStats


class TestGraphBuilder:
    """测试 GraphBuilder 类"""

    def test_graph_builder_init(self):
        """测试 GraphBuilder 初始化"""
        builder = GraphBuilder()
        assert builder.graph is None
        assert builder.settings is not None

    def test_add_device_nodes(self):
        """测试添加设备节点"""
        builder = GraphBuilder()
        graph = nx.DiGraph()

        device_data = pd.DataFrame([
            {
                'log_id': 'L001',
                'device_id': 'D001',
                'patient_id': 'P001',
                'timestamp': pd.Timestamp('2024-01-01 10:00:00'),
                'event_type': 'alarm',
                'severity': 'critical',
                'device_type': 'monitor'
            },
            {
                'log_id': 'L002',
                'device_id': 'D002',
                'patient_id': 'P002',
                'timestamp': pd.Timestamp('2024-01-01 11:00:00'),
                'event_type': 'disconnect',
                'severity': 'warning',
                'device_type': 'pump'
            }
        ])

        builder.add_device_nodes(graph, device_data)

        assert graph.number_of_nodes() == 2
        assert 'device_L001' in graph.nodes
        assert 'device_L002' in graph.nodes
        assert graph.nodes['device_L001']['node_type'] == 'device'
        assert graph.nodes['device_L001']['device_id'] == 'D001'
        assert graph.nodes['device_L001']['is_aligned'] is False

    def test_add_his_nodes(self):
        """测试添加 HIS 节点"""
        builder = GraphBuilder()
        graph = nx.DiGraph()

        his_data = pd.DataFrame([
            {
                'billing_id': 'B001',
                'patient_id': 'P001',
                'operation_time': pd.Timestamp('2024-01-01 10:05:00'),
                'operation_type': '检查',
                'charge_item': '血常规',
                'department': '检验科'
            }
        ])

        builder.add_his_nodes(graph, his_data)

        assert graph.number_of_nodes() == 1
        assert 'his_B001' in graph.nodes
        assert graph.nodes['his_B001']['node_type'] == 'his'
        assert graph.nodes['his_B001']['charge_item'] == '血常规'

    def test_add_emr_nodes(self):
        """测试添加 EMR 节点"""
        builder = GraphBuilder()
        graph = nx.DiGraph()

        emr_data = pd.DataFrame([
            {
                'record_id': 'R001',
                'patient_id': 'P001',
                'execution_time': pd.Timestamp('2024-01-01 10:03:00'),
                'nursing_action': '给药',
                'vital_signs': 'BP:120/80',
                'nurse_id': 'N001'
            }
        ])

        builder.add_emr_nodes(graph, emr_data)

        assert graph.number_of_nodes() == 1
        assert 'emr_R001' in graph.nodes
        assert graph.nodes['emr_R001']['node_type'] == 'emr'
        assert graph.nodes['emr_R001']['nursing_action'] == '给药'

    def test_add_cross_system_edges(self):
        """测试添加跨系统边"""
        builder = GraphBuilder()
        graph = nx.DiGraph()

        # 添加节点
        graph.add_node('device_L001', node_type='device', log_id='L001', patient_id='P001', is_aligned=False)
        graph.add_node('his_B001', node_type='his', billing_id='B001', patient_id='P001', is_aligned=False)
        graph.add_node('emr_R001', node_type='emr', record_id='R001', patient_id='P001', is_aligned=False)

        aligned_pairs = [
            {
                'device_log': {'log_id': 'L001', 'device_id': 'D001', 'patient_id': 'P001', 'timestamp': pd.Timestamp('2024-01-01 10:00:00')},
                'his_record': {'billing_id': 'B001', 'patient_id': 'P001'},
                'emr_record': {'record_id': 'R001', 'patient_id': 'P001'}
            }
        ]

        builder.add_cross_system_edges(graph, aligned_pairs)

        assert graph.number_of_edges() == 3  # device->his, device->emr, his->emr
        assert graph.has_edge('device_L001', 'his_B001')
        assert graph.has_edge('device_L001', 'emr_R001')
        assert graph.has_edge('his_B001', 'emr_R001')

    def test_build_cross_system_graph(self):
        """测试构建完整图谱"""
        builder = GraphBuilder()

        # 准备数据
        unmatched_device = pd.DataFrame([
            {'log_id': 'L001', 'device_id': 'D001', 'patient_id': 'P001',
             'timestamp': pd.Timestamp('2024-01-01 10:00:00'), 'event_type': 'alarm',
             'severity': 'critical', 'device_type': 'monitor'}
        ])

        unmatched_his = pd.DataFrame([
            {'billing_id': 'B001', 'patient_id': 'P001',
             'operation_time': pd.Timestamp('2024-01-01 10:05:00'),
             'operation_type': '检查', 'charge_item': '血常规', 'department': '检验科'}
        ])

        unmatched_emr = pd.DataFrame([
            {'record_id': 'R001', 'patient_id': 'P001',
             'execution_time': pd.Timestamp('2024-01-01 10:03:00'),
             'nursing_action': '给药', 'vital_signs': 'BP:120/80', 'nurse_id': 'N001'}
        ])

        aligned_pairs = [
            {
                'device_log': {'log_id': 'L001', 'device_id': 'D001', 'patient_id': 'P001', 'timestamp': pd.Timestamp('2024-01-01 10:00:00'), 'event_type': 'alarm', 'severity': 'critical', 'device_type': 'monitor'},
                'his_record': {'billing_id': 'B001', 'patient_id': 'P001', 'operation_time': pd.Timestamp('2024-01-01 10:05:00'), 'operation_type': '检查', 'charge_item': '血常规', 'department': '检验科'},
                'emr_record': {'record_id': 'R001', 'patient_id': 'P001', 'execution_time': pd.Timestamp('2024-01-01 10:03:00'), 'nursing_action': '给药', 'vital_signs': 'BP:120/80', 'nurse_id': 'N001'}
            }
        ]

        graph = builder.build_cross_system_graph(
            aligned_pairs, unmatched_device, unmatched_his, unmatched_emr
        )

        assert graph.number_of_nodes() == 3
        assert graph.number_of_edges() == 3

    def test_detect_time_inconsistencies(self):
        """测试时间不一致检测"""
        builder = GraphBuilder()
        graph = nx.DiGraph()

        # 添加节点和边
        graph.add_node('device_L001', node_type='device', timestamp=pd.Timestamp('2024-01-01 10:00:00'), is_aligned=True)
        graph.add_node('his_B001', node_type='his', operation_time=pd.Timestamp('2024-01-01 10:10:00'), is_aligned=True)
        graph.add_edge('device_L001', 'his_B001', edge_type='device_his')

        inconsistent = builder.detect_time_inconsistencies(graph, threshold_minutes=5.0)

        assert len(inconsistent) == 1
        assert ('device_L001', 'his_B001') in inconsistent
        assert graph.edges['device_L001', 'his_B001']['is_inconsistent'] is True

    def test_get_graph_stats(self):
        """测试图谱统计"""
        builder = GraphBuilder()
        graph = nx.DiGraph()

        # 添加节点
        graph.add_node('device_L001', node_type='device', is_aligned=False)
        graph.add_node('device_L002', node_type='device', is_aligned=False)
        graph.add_node('his_B001', node_type='his', is_aligned=False)
        graph.add_edge('device_L001', 'his_B001', edge_type='device_his')

        builder.inconsistent_edges = set()
        stats = builder.get_graph_stats(graph)

        assert stats.num_device_nodes == 2
        assert stats.num_his_nodes == 1
        assert stats.num_emr_nodes == 0
        assert stats.total_nodes == 3
        assert stats.total_edges == 1
        assert stats.num_aligned_edges == 1

    def test_get_patient_subgraph(self):
        """测试获取患者子图"""
        builder = GraphBuilder()
        graph = nx.DiGraph()

        graph.add_node('device_L001', node_type='device', patient_id='P001')
        graph.add_node('device_L002', node_type='device', patient_id='P002')
        graph.add_node('his_B001', node_type='his', patient_id='P001')
        graph.add_edge('device_L001', 'his_B001')

        subgraph = builder.get_patient_subgraph(graph, 'P001')

        assert subgraph.number_of_nodes() == 2
        assert subgraph.number_of_edges() == 1
        assert 'device_L001' in subgraph.nodes
        assert 'his_B001' in subgraph.nodes
        assert 'device_L002' not in subgraph.nodes

    def test_export_to_dict(self):
        """测试导出为字典"""
        builder = GraphBuilder()
        graph = nx.DiGraph()

        graph.add_node('device_L001', node_type='device', log_id='L001', patient_id='P001')
        graph.add_node('his_B001', node_type='his', billing_id='B001', patient_id='P001')
        graph.add_edge('device_L001', 'his_B001', edge_type='device_his')

        exported = builder.export_to_dict(graph)

        assert 'nodes' in exported
        assert 'edges' in exported
        assert 'metadata' in exported
        assert len(exported['nodes']) == 2
        assert len(exported['edges']) == 1
        assert exported['metadata']['num_nodes'] == 2


if __name__ == '__main__':
    pytest.main([__file__, '-v'])