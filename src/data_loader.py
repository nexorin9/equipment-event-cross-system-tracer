"""数据加载模块 - 加载设备日志、HIS 计费、EMR 护理记录"""
import pandas as pd
from pathlib import Path
from typing import Dict, Tuple


class DataLoaderError(Exception):
    """数据加载异常"""
    pass


def load_device_log(path: str) -> pd.DataFrame:
    """加载设备日志

    Args:
        path: device_log.csv 文件路径

    Returns:
        DataFrame with columns: log_id, device_id, patient_id, timestamp, event_type, severity, device_type

    Raises:
        DataLoaderError: 文件读取失败时
    """
    try:
        df = pd.read_csv(path)
        required_cols = ['log_id', 'device_id', 'patient_id', 'timestamp', 'event_type', 'severity', 'device_type']
        missing = set(required_cols) - set(df.columns)
        if missing:
            raise DataLoaderError(f"设备日志缺少必要字段: {missing}")
        # 转换时间戳
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df
    except FileNotFoundError:
        raise DataLoaderError(f"文件不存在: {path}")
    except pd.errors.EmptyDataError:
        raise DataLoaderError(f"文件为空: {path}")
    except Exception as e:
        raise DataLoaderError(f"读取设备日志失败: {e}")


def load_his_billing(path: str) -> pd.DataFrame:
    """加载 HIS 计费数据

    Args:
        path: his_billing.csv 文件路径

    Returns:
        DataFrame with columns: billing_id, patient_id, operation_time, operation_type, charge_item, department, operator

    Raises:
        DataLoaderError: 文件读取失败时
    """
    try:
        df = pd.read_csv(path)
        required_cols = ['billing_id', 'patient_id', 'operation_time', 'operation_type', 'charge_item', 'department', 'operator']
        missing = set(required_cols) - set(df.columns)
        if missing:
            raise DataLoaderError(f"HIS 计费数据缺少必要字段: {missing}")
        # 转换时间戳
        df['operation_time'] = pd.to_datetime(df['operation_time'])
        return df
    except FileNotFoundError:
        raise DataLoaderError(f"文件不存在: {path}")
    except pd.errors.EmptyDataError:
        raise DataLoaderError(f"文件为空: {path}")
    except Exception as e:
        raise DataLoaderError(f"读取 HIS 计费数据失败: {e}")


def load_emr_nursing(path: str) -> pd.DataFrame:
    """加载 EMR 护理记录

    Args:
        path: emr_nursing.csv 文件路径

    Returns:
        DataFrame with columns: record_id, patient_id, execution_time, nursing_action, vital_signs, nurse_id

    Raises:
        DataLoaderError: 文件读取失败时
    """
    try:
        df = pd.read_csv(path)
        required_cols = ['record_id', 'patient_id', 'execution_time', 'nursing_action', 'vital_signs', 'nurse_id']
        missing = set(required_cols) - set(df.columns)
        if missing:
            raise DataLoaderError(f"EMR 护理记录缺少必要字段: {missing}")
        # 转换时间戳
        df['execution_time'] = pd.to_datetime(df['execution_time'])
        return df
    except FileNotFoundError:
        raise DataLoaderError(f"文件不存在: {path}")
    except pd.errors.EmptyDataError:
        raise DataLoaderError(f"文件为空: {path}")
    except Exception as e:
        raise DataLoaderError(f"读取 EMR 护理记录失败: {e}")


def load_all_data(data_dir: str) -> Dict[str, pd.DataFrame]:
    """一次性加载三个数据源

    Args:
        data_dir: 数据目录路径

    Returns:
        dict with keys: 'device_log', 'his_billing', 'emr_nursing'
    """
    data_path = Path(data_dir)

    device_log_path = data_path / "device_log.csv"
    his_billing_path = data_path / "his_billing.csv"
    emr_nursing_path = data_path / "emr_nursing.csv"

    result = {}

    if device_log_path.exists():
        result['device_log'] = load_device_log(str(device_log_path))
    else:
        raise DataLoaderError(f"设备日志文件不存在: {device_log_path}")

    if his_billing_path.exists():
        result['his_billing'] = load_his_billing(str(his_billing_path))
    else:
        raise DataLoaderError(f"HIS 计费文件不存在: {his_billing_path}")

    if emr_nursing_path.exists():
        result['emr_nursing'] = load_emr_nursing(str(emr_nursing_path))
    else:
        raise DataLoaderError(f"EMR 护理记录文件不存在: {emr_nursing_path}")

    return result


def get_data_summary(data: Dict[str, pd.DataFrame]) -> Dict[str, Dict]:
    """获取数据摘要统计

    Args:
        data: load_all_data 返回的字典

    Returns:
        包含各数据源统计信息的字典
    """
    summary = {}
    for name, df in data.items():
        summary[name] = {
            'records': len(df),
            'patients': df['patient_id'].nunique(),
            'time_range': (df.iloc[:, 3].min(), df.iloc[:, 3].max()) if len(df) > 0 else (None, None)
        }
    return summary