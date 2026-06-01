"""命令行入口模块 - 使用 click 实现命令行界面"""
import sys
from pathlib import Path
from typing import Optional

import click
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from .data_loader import load_all_data, get_data_summary, DataLoaderError
from .entity_aligner import build_aligned_pairs, align_device_his, align_device_emr
from .graph_builder import GraphBuilder
from .visualizer import Visualizer


console = Console()


@click.group()
@click.option('--data-dir', default='data', help='数据目录路径')
@click.option('--output-dir', default='output', help='输出目录路径')
@click.pass_context
def cli(ctx, data_dir, output_dir):
    """设备事件跨系统血缘追踪系统

    将设备日志与 HIS 计费、EMR 护理记录对齐，构建完整的临床操作轨迹图谱。
    """
    ctx.ensure_object(dict)
    ctx.obj['data_dir'] = data_dir
    ctx.obj['output_dir'] = output_dir
    Path(output_dir).mkdir(parents=True, exist_ok=True)


@cli.command()
@click.pass_context
def load(ctx):
    """加载并展示数据摘要"""
    data_dir = ctx.obj['data_dir']

    with console.status(f"[bold green]正在加载数据 from {data_dir}..."):
        try:
            data = load_all_data(data_dir)
        except DataLoaderError as e:
            console.print(f"[red]错误: {e}[/red]")
            sys.exit(1)

    summary = get_data_summary(data)

    console.print("\n[bold green]数据加载成功![/bold green]\n")

    # 设备日志统计
    device_summary = summary.get('device_log', {})
    table = Table(title="📊 数据统计")
    table.add_column("数据源", style="cyan")
    table.add_column("记录数", style="yellow")
    table.add_column("患者数", style="magenta")
    table.add_column("时间范围", style="green")

    for name, stats in summary.items():
        time_range = stats.get('time_range', (None, None))
        start_time = time_range[0]
        end_time = time_range[1]
        time_str = "N/A"
        if start_time and end_time:
            time_str = f"{start_time} ~ {end_time}"
        table.add_row(
            name.upper(),
            str(stats.get('records', 0)),
            str(stats.get('patients', 0)),
            time_str
        )

    console.print(table)


@cli.command()
@click.option('--time-window', default=5, help='时间窗口（分钟）')
@click.pass_context
def align(ctx, time_window):
    """执行对齐并输出配对统计"""
    data_dir = ctx.obj['data_dir']

    with console.status(f"[bold green]正在执行事件对齐..."):
        try:
            data = load_all_data(data_dir)
        except DataLoaderError as e:
            console.print(f"[red]错误: {e}[/red]")
            sys.exit(1)

        device_df = data['device_log']
        his_df = data['his_billing']
        emr_df = data['emr_nursing']

        aligned_pairs, unmatched_device, unmatched_his, unmatched_emr = build_aligned_pairs(
            device_df, his_df, emr_df, time_window_minutes=time_window
        )

    # 显示统计结果
    panel_content = f"""
[yellow]对齐配对数:[/yellow] {len(aligned_pairs)}

[cyan]设备日志:[/cyan]
  总记录数: {len(device_df)}
  未匹配: {len(unmatched_device)}

[cyan]HIS计费:[/cyan]
  总记录数: {len(his_df)}
  未匹配: {len(unmatched_his)}

[cyan]EMR护理记录:[/cyan]
  总记录数: {len(emr_df)}
  未匹配: {len(unmatched_emr)}
    """

    console.print(Panel(panel_content, title="对齐统计结果", border_style="green"))
    console.print(f"\n[bold green]✓[/bold green] 时间窗口: {time_window} 分钟")


@cli.command()
@click.option('--time-window', default=5, help='时间窗口（分钟）')
@click.option('--threshold', default=5.0, help='时间不一致阈值（分钟）')
@click.pass_context
def build_graph(ctx, time_window, threshold):
    """构建图谱并输出统计"""
    data_dir = ctx.obj['data_dir']

    with console.status(f"[bold green]正在构建图谱..."):
        try:
            data = load_all_data(data_dir)
        except DataLoaderError as e:
            console.print(f"[red]错误: {e}[/red]")
            sys.exit(1)

        device_df = data['device_log']
        his_df = data['his_billing']
        emr_df = data['emr_nursing']

        # 执行对齐
        aligned_pairs, unmatched_device, unmatched_his, unmatched_emr = build_aligned_pairs(
            device_df, his_df, emr_df, time_window_minutes=time_window
        )

        # 构建图谱
        builder = GraphBuilder()
        graph = builder.build_cross_system_graph(
            aligned_pairs, unmatched_device, unmatched_his, unmatched_emr
        )

        # 检测时间不一致
        inconsistent = builder.detect_time_inconsistencies(graph, threshold_minutes=threshold)
        stats = builder.get_graph_stats(graph)

    # 显示统计
    panel_content = f"""
[yellow]图谱节点:[/yellow] {stats.total_nodes}
  - 设备节点: {stats.num_device_nodes}
  - HIS节点: {stats.num_his_nodes}
  - EMR节点: {stats.num_emr_nodes}

[yellow]图谱边:[/yellow] {stats.total_edges}
  - 对齐边: {stats.num_aligned_edges}
  - 不一致边: {stats.num_inconsistent_edges}

[yellow]孤立节点:[/yellow] {stats.num_isolated_nodes}
[yellow]已对齐节点:[/yellow] {stats.total_nodes - stats.num_isolated_nodes}
    """

    console.print(Panel(panel_content, title="图谱构建结果", border_style="cyan"))
    console.print(f"\n[bold green]✓[/bold green] 图谱构建完成")


@cli.command()
@click.option('--time-window', default=5, help='时间窗口（分钟）')
@click.option('--threshold', default=5.0, help='时间不一致阈值（分钟）')
@click.pass_context
def visualize(ctx, time_window, threshold):
    """生成交互式 HTML 图谱"""
    data_dir = ctx.obj['data_dir']
    output_dir = ctx.obj['output_dir']

    with console.status(f"[bold green]正在生成交互式图谱..."):
        try:
            data = load_all_data(data_dir)
        except DataLoaderError as e:
            console.print(f"[red]错误: {e}[/red]")
            sys.exit(1)

        device_df = data['device_log']
        his_df = data['his_billing']
        emr_df = data['emr_nursing']

        # 执行对齐
        aligned_pairs, unmatched_device, unmatched_his, unmatched_emr = build_aligned_pairs(
            device_df, his_df, emr_df, time_window_minutes=time_window
        )

        # 构建图谱
        builder = GraphBuilder()
        graph = builder.build_cross_system_graph(
            aligned_pairs, unmatched_device, unmatched_his, unmatched_emr
        )

        # 检测时间不一致
        inconsistent = builder.detect_time_inconsistencies(graph, threshold_minutes=threshold)

        # 生成可视化
        viz = Visualizer(graph, output_dir=output_dir)
        viz.highlight_inconsistencies(inconsistent)
        output_path = viz.render(Path(output_dir) / "cross_system_graph.html")

    console.print(f"\n[bold green]✓[/bold green] HTML 图谱已生成: {output_path}")

    # 显示摘要
    summary = viz.generate_summary_report()
    console.print(f"\n[cyan]图谱统计:[/cyan]\n{summary}")


@cli.command()
@click.option('--time-window', default=5, help='时间窗口（分钟）')
@click.option('--threshold', default=5.0, help='时间不一致阈值（分钟）')
@click.pass_context
def full_pipeline(ctx, time_window, threshold):
    """执行完整流程（load -> align -> build -> visualize）"""
    data_dir = ctx.obj['data_dir']
    output_dir = ctx.obj['output_dir']

    console.print("[bold cyan]开始执行完整流程...[/bold cyan]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:

        # Step 1: Load data
        task1 = progress.add_task("[yellow]加载数据...", total=1)
        try:
            data = load_all_data(data_dir)
        except DataLoaderError as e:
            console.print(f"[red]错误: {e}[/red]")
            sys.exit(1)
        progress.update(task1, completed=1)

        # Step 2: Align events
        task2 = progress.add_task("[yellow]对齐事件...", total=1)
        device_df = data['device_log']
        his_df = data['his_billing']
        emr_df = data['emr_nursing']

        aligned_pairs, unmatched_device, unmatched_his, unmatched_emr = build_aligned_pairs(
            device_df, his_df, emr_df, time_window_minutes=time_window
        )
        progress.update(task2, completed=1)

        # Step 3: Build graph
        task3 = progress.add_task("[yellow]构建图谱...", total=1)
        builder = GraphBuilder()
        graph = builder.build_cross_system_graph(
            aligned_pairs, unmatched_device, unmatched_his, unmatched_emr
        )
        inconsistent = builder.detect_time_inconsistencies(graph, threshold_minutes=threshold)
        stats = builder.get_graph_stats(graph)
        progress.update(task3, completed=1)

        # Step 4: Visualize
        task4 = progress.add_task("[yellow]生成 HTML...", total=1)
        viz = Visualizer(graph, output_dir=output_dir)
        viz.highlight_inconsistencies(inconsistent)
        output_path = viz.render(Path(output_dir) / "cross_system_graph.html")
        progress.update(task4, completed=1)

    # 显示结果摘要
    console.print("\n[bold green]=====================================[/bold green]")
    console.print("[bold green]完整流程执行成功![/bold green]")
    console.print("[bold green]=====================================[/bold green]\n")

    summary_table = Table(title="📊 执行结果摘要")
    summary_table.add_column("指标", style="cyan")
    summary_table.add_column("数值", style="yellow")

    summary_table.add_row("总节点数", str(stats.total_nodes))
    summary_table.add_row("总边数", str(stats.total_edges))
    summary_table.add_row("对齐配对数", str(len(aligned_pairs)))
    summary_table.add_row("不一致边数", str(stats.num_inconsistent_edges))
    summary_table.add_row("HTML 文件", output_path)

    console.print(summary_table)


@cli.command()
@click.option('--time-window', default=5, help='时间窗口（分钟）')
@click.option('--threshold', default=5.0, help='时间不一致阈值（分钟）')
@click.pass_context
def report(ctx, time_window, threshold):
    """生成文本摘要报告"""
    data_dir = ctx.obj['data_dir']
    output_dir = ctx.obj['output_dir']

    with console.status(f"[bold green]正在生成报告..."):
        try:
            data = load_all_data(data_dir)
        except DataLoaderError as e:
            console.print(f"[red]错误: {e}[/red]")
            sys.exit(1)

        device_df = data['device_log']
        his_df = data['his_billing']
        emr_df = data['emr_nursing']

        # 执行对齐
        aligned_pairs, unmatched_device, unmatched_his, unmatched_emr = build_aligned_pairs(
            device_df, his_df, emr_df, time_window_minutes=time_window
        )

        # 构建图谱
        builder = GraphBuilder()
        graph = builder.build_cross_system_graph(
            aligned_pairs, unmatched_device, unmatched_his, unmatched_emr
        )

        # 检测时间不一致
        inconsistent = builder.detect_time_inconsistencies(graph, threshold_minutes=threshold)
        stats = builder.get_graph_stats(graph)

        # 生成摘要报告
        viz = Visualizer(graph, output_dir=output_dir)
        summary = viz.generate_summary_report()

    # 保存报告
    report_path = Path(output_dir) / "report.txt"
    report_content = f"""
================================================================================
                    设备事件跨系统血缘追踪报告
================================================================================

生成时间: {pd.Timestamp.now()}

--------------------------------------------------------------------------------
                              数据统计
--------------------------------------------------------------------------------
设备日志: {len(device_df)} 条记录, {device_df['patient_id'].nunique()} 位患者
HIS计费: {len(his_df)} 条记录, {his_df['patient_id'].nunique()} 位患者
EMR护理: {len(emr_df)} 条记录, {emr_df['patient_id'].nunique()} 位患者

--------------------------------------------------------------------------------
                              对齐统计
--------------------------------------------------------------------------------
时间窗口: {time_window} 分钟
对齐配对数: {len(aligned_pairs)}
未匹配设备: {len(unmatched_device)}
未匹配HIS: {len(unmatched_his)}
未匹配EMR: {len(unmatched_emr)}

--------------------------------------------------------------------------------
                              图谱统计
--------------------------------------------------------------------------------
{summary}

--------------------------------------------------------------------------------
                           发现的问题
--------------------------------------------------------------------------------
时间不一致边数: {len(inconsistent)}
不一致边列表:
"""

    for u, v in inconsistent:
        edge_data = graph.edges.get((u, v), {})
        time_diff = edge_data.get('time_diff_minutes', 0)
        report_content += f"  - {u} -> {v} (时间差: {time_diff:.2f} 分钟)\n"

    if not inconsistent:
        report_content += "  (无)\n"

    report_content += """
================================================================================
                                报告结束
================================================================================
"""

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content)

    console.print(f"\n[bold green]✓[/bold green] 报告已保存: {report_path}")


if __name__ == '__main__':
    cli()