"""实体对齐引擎 - 基于患者ID+时间窗口将三个数据源的事件对齐"""
from dataclasses import dataclass
from datetime import timedelta
from typing import List, Dict, Tuple, Optional

import pandas as pd


@dataclass
class PatientTimeWindow:
    """患者时间窗口"""
    patient_id: str
    start_time: pd.Timestamp
    end_time: pd.Timestamp

    def contains(self, timestamp: pd.Timestamp) -> bool:
        """检查时间戳是否在窗口内"""
        return self.start_time <= timestamp <= self.end_time

    def duration_minutes(self) -> float:
        """返回窗口持续时间（分钟）"""
        return (self.end_time - self.start_time).total_seconds() / 60


def align_with_time_window(
    df1: pd.DataFrame,
    df2: pd.DataFrame,
    time_window_minutes: int = 5,
    ts_col1: str = "timestamp",
    ts_col2: str = "timestamp",
    patient_col: str = "patient_id"
) -> pd.DataFrame:
    """
    基于时间窗口对齐两个数据源的事件

    Returns:
        DataFrame with columns from both dataframes, plus 'time_diff_minutes'
    """
    if df1.empty or df2.empty:
        return pd.DataFrame()

    results = []

    # 按患者ID分组处理
    for patient_id in df1[patient_col].unique():
        df1_patient = df1[df1[patient_col] == patient_id].copy()
        df2_patient = df2[df2[patient_col] == patient_id].copy()

        if df2_patient.empty:
            continue

        for _, row1 in df1_patient.iterrows():
            ts1 = row1[ts_col1]
            if not isinstance(ts1, pd.Timestamp):
                ts1 = pd.to_datetime(ts1)

            # 计算时间窗口
            window_start = ts1 - timedelta(minutes=time_window_minutes)
            window_end = ts1 + timedelta(minutes=time_window_minutes)

            # 找到窗口内的所有匹配事件
            mask = (
                (df2_patient[ts_col2] >= window_start) &
                (df2_patient[ts_col2] <= window_end)
            )

            matched = df2_patient[mask].copy()
            if not matched.empty:
                matched["time_diff_minutes"] = (
                    (matched[ts_col2] - ts1).dt.total_seconds() / 60
                ).abs()

                # 为df1的每条记录创建匹配
                for _, row2 in matched.iterrows():
                    result_row = row1.to_dict()
                    for col in matched.columns:
                        if col not in df1.columns:
                            result_row[col] = row2[col]
                    results.append(result_row)

    if not results:
        return pd.DataFrame()

    return pd.DataFrame(results)


def align_device_his(
    device_df: pd.DataFrame,
    his_df: pd.DataFrame,
    time_window_minutes: int = 5
) -> pd.DataFrame:
    """
    设备日志与HIS计费对齐

    Args:
        device_df: 设备日志 DataFrame
        his_df: HIS计费 DataFrame
        time_window_minutes: 时间窗口（分钟）

    Returns:
        对齐后的 DataFrame
    """
    return align_with_time_window(
        device_df,
        his_df,
        time_window_minutes=time_window_minutes,
        ts_col1="timestamp",
        ts_col2="operation_time",
        patient_col="patient_id"
    )


def align_device_emr(
    device_df: pd.DataFrame,
    emr_df: pd.DataFrame,
    time_window_minutes: int = 5
) -> pd.DataFrame:
    """
    设备日志与EMR护理记录对齐

    Args:
        device_df: 设备日志 DataFrame
        emr_df: EMR护理记录 DataFrame
        time_window_minutes: 时间窗口（分钟）

    Returns:
        对齐后的 DataFrame
    """
    return align_with_time_window(
        device_df,
        emr_df,
        time_window_minutes=time_window_minutes,
        ts_col1="timestamp",
        ts_col2="execution_time",
        patient_col="patient_id"
    )


def build_aligned_pairs(
    device_df: pd.DataFrame,
    his_df: pd.DataFrame,
    emr_df: pd.DataFrame,
    time_window_minutes: int = 5
) -> Tuple[List[Dict], pd.DataFrame, pd.DataFrame]:
    """
    构建三源对齐的事件对

    Returns:
        Tuple of (aligned_pairs_list, unmatched_device_df, unmatched_his_df, unmatched_emr_df)
        aligned_pairs_list: List of dicts with device_log, his_record, emr_record keys
    """
    # 设备-HIS对齐
    device_his_aligned = align_device_his(device_df, his_df, time_window_minutes)
    # 设备-EMR对齐
    device_emr_aligned = align_device_emr(device_df, emr_df, time_window_minutes)

    # 找出未匹配的事件
    aligned_device_ids = set()
    aligned_his_ids = set()
    aligned_emr_ids = set()

    aligned_pairs = []

    if not device_his_aligned.empty:
        for _, row in device_his_aligned.iterrows():
            device_id = row.get("log_id") or row.get("device_id")
            his_id = row.get("billing_id")
            if device_id:
                aligned_device_ids.add(device_id)
            if his_id:
                aligned_his_ids.add(his_id)

    if not device_emr_aligned.empty:
        for _, row in device_emr_aligned.iterrows():
            device_id = row.get("log_id") or row.get("device_id")
            emr_id = row.get("record_id")
            if device_id:
                aligned_device_ids.add(device_id)
            if emr_id:
                aligned_emr_ids.add(emr_id)

    # 设备ID可能在两个对齐中都出现，去重
    device_ids_in_his = set(device_his_aligned.get("log_id", [])) if not device_his_aligned.empty else set()
    device_ids_in_emr = set(device_emr_aligned.get("log_id", [])) if not device_emr_aligned.empty else set()

    # 构建三源对齐对
    for _, device_row in device_his_aligned.iterrows():
        device_id = device_row.get("log_id")
        if device_id and device_id in device_ids_in_emr:
            # 同时在HIS和EMR中有匹配
            his_id = device_row.get("billing_id")
            # 找对应的EMR记录
            emr_match = device_emr_aligned[
                device_emr_aligned["log_id"] == device_id
            ]
            if not emr_match.empty:
                emr_row = emr_match.iloc[0]
                aligned_pairs.append({
                    "device_log": device_row.to_dict(),
                    "his_record": device_row.to_dict(),  # HIS字段已在row中
                    "emr_record": emr_row.to_dict()
                })
                if his_id:
                    aligned_his_ids.add(his_id)
                aligned_emr_ids.add(emr_row.get("record_id"))

    # 计算未匹配事件
    all_device_ids = set(device_df["log_id"].unique()) if "log_id" in device_df.columns else set()
    all_his_ids = set(his_df["billing_id"].unique()) if "billing_id" in his_df.columns else set()
    all_emr_ids = set(emr_df["record_id"].unique()) if "record_id" in emr_df.columns else set()

    unmatched_device = device_df[
        ~device_df["log_id"].isin(aligned_device_ids)
    ] if "log_id" in device_df.columns else device_df

    unmatched_his = his_df[
        ~his_df["billing_id"].isin(aligned_his_ids)
    ] if "billing_id" in his_df.columns else his_df

    unmatched_emr = emr_df[
        ~emr_df["record_id"].isin(aligned_emr_ids)
    ] if "record_id" in emr_df.columns else emr_df

    return aligned_pairs, unmatched_device, unmatched_his, unmatched_emr


def find_unmatched_events(
    df: pd.DataFrame,
    matched_pairs: List[Dict],
    side: str = "device"
) -> pd.DataFrame:
    """
    找出未匹配的事件

    Args:
        df: 原始DataFrame
        matched_pairs: 对齐的事件对列表
        side: 'device', 'his', 或 'emr'
    """
    if not matched_pairs:
        return df

    matched_ids = set()

    for pair in matched_pairs:
        if side == "device" and "device_log" in pair:
            log_id = pair["device_log"].get("log_id")
            if log_id:
                matched_ids.add(log_id)
        elif side == "his" and "his_record" in pair:
            his_id = pair["his_record"].get("billing_id")
            if his_id:
                matched_ids.add(his_id)
        elif side == "emr" and "emr_record" in pair:
            emr_id = pair["emr_record"].get("record_id")
            if emr_id:
                matched_ids.add(emr_id)

    # 根据不同类型选择ID列
    id_col_map = {
        "device": "log_id",
        "his": "billing_id",
        "emr": "record_id"
    }

    id_col = id_col_map.get(side)
    if id_col and id_col in df.columns:
        return df[~df[id_col].isin(matched_ids)]

    return df