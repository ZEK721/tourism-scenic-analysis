"""
可视化模块
==========
使用 plotly 绘制：
1. 交互式游客流动网络图（悬浮节点 / 连线中点显示权重）；
2. 景点热度横向柱状图；
3. 节点度中心性横向柱状图。

所有图表统一配置中文字体与简洁白色风格，保证中文正常显示。
"""

from __future__ import annotations

import networkx as nx
import numpy as np
import plotly.graph_objects as go

try:  # 兼容包导入与脚本直接运行
    from src.analysis import compute_spot_heat
    from src.config import (
        ACCENT_COLOR,
    BACKGROUND_COLOR,
        BETWEENNESS_COLORSCALE,
        CHINESE_FONT_FAMILY,
        COL_END_SPOT,
        COL_START_SPOT,
        COL_WEIGHT,
        DEFAULT_NETWORK_NODES,
        DEFAULT_TOP_N,
        DEGREE_COLORSCALE,
        EDGE_COLOR,
        GRID_COLOR,
        HEAT_COLORSCALE,
        HIGH_HEAT_NODE_COLOR,
        NETWORK_LAYOUT_SEED,
        NODE_COLOR,
        PRIMARY_COLOR,
        TEXT_COLOR,
        TITLE_COLOR,
    )
except ImportError:  # pragma: no cover
    from analysis import compute_spot_heat  # type: ignore
    from config import (  # type: ignore
        ACCENT_COLOR,
        BACKGROUND_COLOR,
        BETWEENNESS_COLORSCALE,
        CHINESE_FONT_FAMILY,
        COL_END_SPOT,
        COL_START_SPOT,
        COL_WEIGHT,
        DEFAULT_NETWORK_NODES,
        DEFAULT_TOP_N,
        DEGREE_COLORSCALE,
        EDGE_COLOR,
        GRID_COLOR,
        HEAT_COLORSCALE,
        HIGH_HEAT_NODE_COLOR,
        NETWORK_LAYOUT_SEED,
        NODE_COLOR,
        PRIMARY_COLOR,
        TEXT_COLOR,
        TITLE_COLOR,
    )


def _apply_base_layout(fig: go.Figure, title: str, height: int) -> go.Figure:
    """统一图表风格：中文字体、标题位置、图例位置与悬浮提示样式。"""
    fig.update_layout(
        title=dict(
            text=title,
            x=0.01,
            xanchor="left",
            font=dict(family=CHINESE_FONT_FAMILY, size=17, color=TITLE_COLOR),
        ),
        template="plotly_white",
        font=dict(family=CHINESE_FONT_FAMILY, size=12, color=TEXT_COLOR),
        hoverlabel=dict(
            bgcolor=TITLE_COLOR,
            bordercolor=GRID_COLOR,
            font=dict(family=CHINESE_FONT_FAMILY, size=12, color="#FFFFFF"),
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                    font=dict(family=CHINESE_FONT_FAMILY, size=11, color=TEXT_COLOR)),
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        margin=dict(l=10, r=30, t=60, b=40),
        height=height,
    )
    return fig


def build_flow_network_figure(
    df,
    top_n: int = DEFAULT_NETWORK_NODES,
    seed: int = NETWORK_LAYOUT_SEED,
) -> go.Figure | None:
    """
    绘制交互式游客流动网络图。

    参数：
        df:     筛选后的流动数据（需包含 start_spot / end_spot / weight / city）。
        top_n:  按景点热度取前 N 个节点，避免节点过多导致图面拥挤、浏览器卡顿。
        seed:   布局随机种子，保证每次刷新图形位置稳定。

    返回：
        plotly Figure；若数据不足（少于 2 个有效节点或没有连线）则返回 None，
        由上层页面给出友好提示。
    """
    if df is None or len(df) == 0:
        return None

    # 计算景点热度，用于挑选核心节点、决定节点大小与颜色
    heat = compute_spot_heat(df)
    if heat.empty:
        return None

    # 同名景点可能分布在多个城市，网络图中按景点名合并显示
    spot_heat = (
        heat.groupby("spot", as_index=False)
        .agg(
            total_weight=("total_weight", "sum"),
            out_weight=("out_weight", "sum"),
            in_weight=("in_weight", "sum"),
            city=(("city", lambda values: "、".join(sorted(set(values))))),
        )
    )

    top_spots = spot_heat.nlargest(top_n, "total_weight")
    selected_spots = set(top_spots["spot"])
    if len(selected_spots) < 2:
        return None

    # 仅保留两端都在核心节点集合内的边，并按 起点-终点 聚合权重
    edges = df[
        df[COL_START_SPOT].isin(selected_spots) & df[COL_END_SPOT].isin(selected_spots)
    ]
    edges = (
        edges.groupby([COL_START_SPOT, COL_END_SPOT], as_index=False)[COL_WEIGHT]
        .sum()
    )
    if edges.empty:
        return None

    # 构建有向图
    graph = nx.DiGraph()
    for start_spot, end_spot, weight in edges.itertuples(index=False):
        if start_spot == end_spot:
            continue
        graph.add_edge(start_spot, end_spot, weight=float(weight))

    if graph.number_of_nodes() < 2 or graph.number_of_edges() == 0:
        return None

    # spring 布局：按权重让强连接节点更靠近
    node_count = graph.number_of_nodes()
    k = 1.8 / np.sqrt(node_count) if node_count > 1 else 1.0
    positions = nx.spring_layout(graph, seed=seed, k=k, iterations=100, weight="weight")

    nodes = list(graph.nodes())
    coordinates = np.array([positions[node] for node in nodes], dtype=float)

    # 归一化到大致 [-1, 1] 范围；极端情况（所有点重合）改用圆环布局
    coordinates -= coordinates.mean(axis=0)
    span = float(np.ptp(coordinates, axis=0).max()) if len(coordinates) > 1 else 0.0
    if span <= 1e-9:
        angles = np.linspace(0, 2 * np.pi, len(nodes), endpoint=False)
        coordinates = np.column_stack([np.cos(angles), np.sin(angles)])
    else:
        coordinates = coordinates / span * 2

    position_map = {node: coordinates[index] for index, node in enumerate(nodes)}
    spot_info = top_spots.set_index("spot")

    # --------------------------- 绘制边 ---------------------------
    line_x: list[float | None] = []
    line_y: list[float | None] = []
    mid_x: list[float] = []
    mid_y: list[float] = []
    edge_text: list[str] = []

    for start_spot, end_spot, data in graph.edges(data=True):
        x0, y0 = position_map[start_spot]
        x1, y1 = position_map[end_spot]
        line_x.extend([x0, x1, None])
        line_y.extend([y0, y1, None])
        # 连线中点放置小圆点，便于鼠标悬浮查看流向与权重
        mid_x.append((x0 + x1) / 2)
        mid_y.append((y0 + y1) / 2)
        edge_text.append(
            f"{start_spot} → {end_spot}<br>流动权重：{int(data.get('weight', 0)):,}"
        )

    fig = go.Figure()

    # 连线本体（不参与悬浮，避免与中点提示重复）
    fig.add_trace(
        go.Scatter(
            x=line_x,
            y=line_y,
            mode="lines",
            line=dict(color="rgba(138, 154, 155, 0.45)", width=1.2),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # 连线中点：悬浮显示「起点 → 终点」和权重
    fig.add_trace(
        go.Scatter(
            x=mid_x,
            y=mid_y,
            mode="markers",
            marker=dict(size=6, color=EDGE_COLOR, opacity=0.55),
            text=edge_text,
            hovertemplate="%{text}<extra></extra>",
            showlegend=False,
        )
    )

    # --------------------------- 绘制节点 ---------------------------
    node_heat = np.array([float(spot_info.loc[node, "total_weight"]) for node in nodes])
    max_heat = float(node_heat.max()) if node_heat.size else 1.0
    if max_heat <= 0:
        max_heat = 1.0
    ratio = np.sqrt(node_heat / max_heat)
    node_sizes = 14 + 34 * ratio
    # 高热度节点（前 25%）用暖金，其余节点用低饱和深青，避免过多颜色
    high_heat_threshold = float(np.quantile(node_heat, 0.75)) if node_heat.size else 0.0
    node_colors = [
        HIGH_HEAT_NODE_COLOR if value >= high_heat_threshold else NODE_COLOR
        for value in node_heat
    ]

    customdata = [
        [
            str(spot_info.loc[node, "city"]),
            int(spot_info.loc[node, "out_weight"]),
            int(spot_info.loc[node, "in_weight"]),
            int(spot_info.loc[node, "total_weight"]),
        ]
        for node in nodes
    ]

    fig.add_trace(
        go.Scatter(
            x=coordinates[:, 0],
            y=coordinates[:, 1],
            mode="markers+text",
            text=nodes,
            textposition="top center",
            textfont=dict(size=9, color=TEXT_COLOR),
            marker=dict(
                size=node_sizes,
                color=node_colors,
                showscale=False,
                line=dict(color="white", width=1.5),
            ),
            customdata=customdata,
            hovertemplate=(
                "<b>%{text}</b><br>"
                "城市：%{customdata[0]}<br>"
                "总热度：%{customdata[3]:,}<br>"
                "流出流量：%{customdata[1]:,}<br>"
                "流入流量：%{customdata[2]:,}"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )

    _apply_base_layout(fig, f"游客流动网络图（热度前 {len(nodes)} 个景点）", 680)
    fig.update_layout(
        hovermode="closest",
        dragmode="pan",
        showlegend=False,
        margin=dict(l=20, r=20, t=60, b=20),
    )
    fig.update_xaxes(visible=False, fixedrange=False)
    fig.update_yaxes(visible=False, fixedrange=False, scaleanchor="x", scaleratio=1)
    return fig


def build_heat_bar_figure(heat_df, top_n: int = DEFAULT_TOP_N) -> go.Figure | None:
    """绘制景点热度排名横向柱状图（展示热度前 top_n 的景点）。"""
    if heat_df is None or heat_df.empty:
        return None

    data = heat_df.nlargest(top_n, "total_weight").sort_values("total_weight")
    customdata = data[["city", "out_weight", "in_weight"]].to_numpy()

    fig = go.Figure(
        go.Bar(
            x=data["total_weight"],
            y=data["spot"],
            orientation="h",
            marker=dict(
                color=data["total_weight"],
                colorscale=HEAT_COLORSCALE,
                showscale=False,
                line=dict(color=GRID_COLOR, width=0.5),
            ),
            text=[f"{value:,}" for value in data["total_weight"]],
            textposition="outside",
            textfont=dict(color=TEXT_COLOR),
            cliponaxis=False,
            customdata=customdata,
            hovertemplate=(
                "景点：%{y}<br>"
                "城市：%{customdata[0]}<br>"
                "总热度：%{x:,}<br>"
                "流出流量：%{customdata[1]:,}<br>"
                "流入流量：%{customdata[2]:,}"
                "<extra></extra>"
            ),
        )
    )

    height = max(420, 26 * len(data) + 120)
    _apply_base_layout(fig, f"景点热度排名 TOP {len(data)}", height)
    fig.update_layout(
        bargap=0.3,
        margin=dict(l=10, r=70, t=60, b=40),
    )
    fig.update_xaxes(title_text="总热度（流入 + 流出流量）", gridcolor=GRID_COLOR, title=dict(font=dict(color=TEXT_COLOR)))
    fig.update_yaxes(title_text="", automargin=True)
    return fig


def build_centrality_bar_figure(centrality_df, top_n: int = DEFAULT_TOP_N) -> go.Figure | None:
    """绘制节点度中心性排名横向柱状图（展示中心性前 top_n 的景点）。"""
    if centrality_df is None or centrality_df.empty:
        return None

    data = centrality_df.nlargest(top_n, "centrality").sort_values("centrality")
    customdata = data[["city", "degree"]].to_numpy()

    fig = go.Figure(
        go.Bar(
            x=data["centrality"],
            y=data["spot"],
            orientation="h",
            marker=dict(
                color=data["centrality"],
                colorscale=DEGREE_COLORSCALE,
                showscale=False,
                line=dict(color=GRID_COLOR, width=0.5),
            ),
            text=[f"{value:.4f}" for value in data["centrality"]],
            textposition="outside",
            textfont=dict(color=TEXT_COLOR),
            cliponaxis=False,
            customdata=customdata,
            hovertemplate=(
                "景点：%{y}<br>"
                "城市：%{customdata[0]}<br>"
                "度中心性：%{x:.4f}<br>"
                "度数（入度+出度）：%{customdata[1]}"
                "<extra></extra>"
            ),
        )
    )

    height = max(420, 26 * len(data) + 120)
    _apply_base_layout(fig, f"节点度中心性排名 TOP {len(data)}", height)
    fig.update_layout(
        bargap=0.3,
        margin=dict(l=10, r=90, t=60, b=40),
    )
    fig.update_xaxes(title_text="度中心性", gridcolor=GRID_COLOR, title=dict(font=dict(color=TEXT_COLOR)))
    fig.update_yaxes(title_text="", automargin=True)
    return fig


def build_betweenness_bar_figure(bet_df, top_n: int = DEFAULT_TOP_N) -> go.Figure | None:
    """绘制节点中介中心性排名横向柱状图。"""
    if bet_df is None or bet_df.empty:
        return None
    data = bet_df.nlargest(top_n, "betweenness").sort_values("betweenness")
    fig = go.Figure(
        go.Bar(
            x=data["betweenness"],
            y=data["spot"],
            orientation="h",
            marker=dict(
                color=data["betweenness"],
                colorscale=BETWEENNESS_COLORSCALE,
                showscale=False,
                line=dict(color=GRID_COLOR, width=0.5),
            ),
            text=[f"{value:.4f}" for value in data["betweenness"]],
            textposition="outside",
            textfont=dict(color=TEXT_COLOR),
            cliponaxis=False,
            customdata=data[["city"]].to_numpy(),
            hovertemplate=(
                "景点：%{y}<br>"
                "城市：%{customdata[0]}<br>"
                "中介中心性：%{x:.4f}"
                "<extra></extra>"
            ),
        )
    )
    height = max(420, 26 * len(data) + 120)
    _apply_base_layout(fig, f"节点中介中心性排名 TOP {len(data)}", height)
    fig.update_layout(bargap=0.3, margin=dict(l=10, r=90, t=60, b=40))
    fig.update_xaxes(title_text="中介中心性", gridcolor=GRID_COLOR, title=dict(font=dict(color=TEXT_COLOR)))
    fig.update_yaxes(title_text="", automargin=True)
    return fig


def build_route_network_figure(df, route: list[str], title: str = "行程路线网络图") -> go.Figure | None:
    """在子网络中高亮显示推荐行程路线（按顺序）。"""
    if df is None or df.empty or not route or len(route) < 2:
        return None

    heat = compute_spot_heat(df)
    if heat.empty:
        return None
    spot_heat = (
        heat.groupby("spot", as_index=False)
        .agg(total_weight=("total_weight", "sum"), city=("city", lambda v: "、".join(sorted(set(v)))))
    )
    route_unique = list(dict.fromkeys([str(x) for x in route]))
    top_bg = spot_heat[~spot_heat["spot"].isin(route_unique)].nlargest(20, "total_weight")["spot"].tolist()
    selected = list(dict.fromkeys(route_unique + top_bg))
    selected_set = set(selected)

    edges = df[df[COL_START_SPOT].isin(selected_set) & df[COL_END_SPOT].isin(selected_set)].copy()
    edges = edges.groupby([COL_START_SPOT, COL_END_SPOT], as_index=False)[COL_WEIGHT].sum()
    graph = nx.DiGraph()
    for s_node, t_node, w in edges.itertuples(index=False):
        if s_node == t_node:
            continue
        graph.add_edge(str(s_node), str(t_node), weight=float(w))
    for n in selected:
        graph.add_node(n)
    if graph.number_of_nodes() < 2:
        return None

    pos = nx.spring_layout(graph, seed=NETWORK_LAYOUT_SEED, k=1.8 / np.sqrt(max(graph.number_of_nodes(), 1)), iterations=100, weight="weight")
    nodes = list(graph.nodes())
    coords = np.array([pos[n] for n in nodes], dtype=float)
    coords -= coords.mean(axis=0)
    span = float(np.ptp(coords, axis=0).max()) if len(coords) > 1 else 0.0
    if span <= 1e-9:
        ang = np.linspace(0, 2 * np.pi, len(nodes), endpoint=False)
        coords = np.column_stack([np.cos(ang), np.sin(ang)])
    else:
        coords = coords / span * 2
    pmap = {n: coords[i] for i, n in enumerate(nodes)}

    fig = go.Figure()
    # 背景边
    bx, by = [], []
    for u, v in graph.edges():
        x0, y0 = pmap[u]; x1, y1 = pmap[v]
        bx += [x0, x1, None]; by += [y0, y1, None]
    fig.add_trace(go.Scatter(x=bx, y=by, mode="lines", line=dict(color="rgba(138, 154, 155, 0.45)", width=1), hoverinfo="skip", showlegend=False, name="背景流动"))

    # 路线边（高亮）
    rx, ry, rtext, rmid_x, rmid_y = [], [], [], [], []
    for i in range(len(route_unique) - 1):
        a, b = route_unique[i], route_unique[i + 1]
        if graph.has_edge(a, b):
            w = graph.edges[a, b].get("weight", 0)
            label = f"第{i+1}站 → 第{i+2}站：{a} → {b}<br>历史流动权重：{int(w)}"
        elif graph.has_edge(b, a):
            w = graph.edges[b, a].get("weight", 0)
            label = f"第{i+1}站 → 第{i+2}站：{a} → {b}<br>（反向边权重：{int(w)}）"
        else:
            label = f"第{i+1}站 → 第{i+2}站：{a} → {b}<br>无直接流动边（按综合价值衔接）"
        if a in pmap and b in pmap:
            x0, y0 = pmap[a]; x1, y1 = pmap[b]
            rx += [x0, x1, None]; ry += [y0, y1, None]
            rmid_x.append((x0 + x1) / 2); rmid_y.append((y0 + y1) / 2); rtext.append(label)
    fig.add_trace(go.Scatter(x=rx, y=ry, mode="lines", line=dict(color=ACCENT_COLOR, width=3), hoverinfo="skip", name="推荐路线"))
    if rmid_x:
        fig.add_trace(go.Scatter(x=rmid_x, y=rmid_y, mode="markers", marker=dict(size=8, color=ACCENT_COLOR), text=rtext, hovertemplate="%{text}<extra></extra>", name="路线顺序"))

    # 节点
    info = spot_heat.set_index("spot")["total_weight"].to_dict() if not spot_heat.empty else {}
    node_x, node_y, node_text, node_color, node_size, custom = [], [], [], [], [], []
    for n in nodes:
        x, y = pmap[n]
        node_x.append(x); node_y.append(y); node_text.append(n)
        in_route = n in route_unique
        node_color.append(ACCENT_COLOR if in_route else NODE_COLOR)
        node_size.append(22 if in_route else 10)
        order = route_unique.index(n) + 1 if in_route else "-"
        custom.append([order, int(info.get(n, 0)), "路线景点" if in_route else "背景景点"])
    fig.add_trace(go.Scatter(
        x=node_x, y=node_y, mode="markers+text", text=node_text, textposition="top center",
        marker=dict(size=node_size, color=node_color, line=dict(color="white", width=1.5)),
        customdata=custom,
        hovertemplate="<b>%{text}</b><br>顺序：%{customdata[0]}<br>热度：%{customdata[1]}<br>类型：%{customdata[2]}<extra></extra>",
        showlegend=False,
    ))

    _apply_base_layout(fig, title, 620)
    fig.update_layout(showlegend=True, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    return fig
