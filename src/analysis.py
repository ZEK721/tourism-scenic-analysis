"""
分析模块
========
1. 景点热度：某景点作为起点（流出）与终点（流入）的流量之和；
2. 节点中心性：基于 networkx 构建有向图，计算每个节点的度中心性。
所有函数对空数据均返回带标准列的空表，避免上游缺数据时崩溃。
"""

from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd

try:  # 兼容包导入与脚本直接运行
    from src.config import (
        COL_CITY,
        COL_END_SPOT,
        COL_START_SPOT,
        COL_WEIGHT,
    )
except ImportError:  # pragma: no cover
    from config import (  # type: ignore
        COL_CITY,
        COL_END_SPOT,
        COL_START_SPOT,
        COL_WEIGHT,
    )

# 分析结果列定义
HEAT_COLUMNS = ["rank", "spot", "city", "out_weight", "in_weight", "total_weight"]
CENTRALITY_COLUMNS = ["rank", "spot", "city", "degree", "centrality"]

# 中介中心性结果列定义
BETWEENNESS_COLUMNS = ["rank", "spot", "city", "betweenness"]

# 行程结果列定义
ITINERARY_COLUMNS = ["day", "order", "spot", "city", "reason", "heat", "betweenness", "from_prev_weight"]


def compute_spot_heat(df: pd.DataFrame) -> pd.DataFrame:
    """
    计算景点热度排名。

    热度 = 该景点作为起点的流出流量 + 作为终点的流入流量。
    返回列：
        rank          排名（按总热度降序，从 1 开始）
        spot          景点名称
        city          所属城市
        out_weight    流出流量（作为起点）
        in_weight     流入流量（作为终点）
        total_weight  总热度
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=HEAT_COLUMNS)

    # 作为起点：按景点 + 城市统计流出流量
    out_df = (
        df.groupby([COL_START_SPOT, COL_CITY], as_index=False)[COL_WEIGHT]
        .sum()
        .rename(columns={COL_START_SPOT: "spot", COL_CITY: "city", COL_WEIGHT: "out_weight"})
    )
    # 作为终点：按景点 + 城市统计流入流量
    in_df = (
        df.groupby([COL_END_SPOT, COL_CITY], as_index=False)[COL_WEIGHT]
        .sum()
        .rename(columns={COL_END_SPOT: "spot", COL_CITY: "city", COL_WEIGHT: "in_weight"})
    )

    heat = out_df.merge(in_df, on=["spot", "city"], how="outer")
    heat[["out_weight", "in_weight"]] = (
        heat[["out_weight", "in_weight"]].fillna(0).astype(int)
    )
    heat["total_weight"] = heat["out_weight"] + heat["in_weight"]

    # 按总热度降序排名；同一景点同名不同城时分别统计
    heat = (
        heat.sort_values(["total_weight", "spot"], ascending=[False, True])
        .reset_index(drop=True)
    )
    heat.insert(0, "rank", range(1, len(heat) + 1))
    return heat[HEAT_COLUMNS]


def compute_degree_centrality(df: pd.DataFrame) -> pd.DataFrame:
    """
    构建有向图并计算每个节点的度中心性。

    度中心性采用 networkx.degree_centrality：
        对 DiGraph，度中心性 = (入度 + 出度) / (N - 1)
    返回列：
        rank        排名（按中心性降序）
        spot        景点名称
        city        所属城市
        degree      度数（入度 + 出度）
        centrality  度中心性（0 ~ 1）
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=CENTRALITY_COLUMNS)

    # 构建有向图：边权重保留在 weight 属性中，便于后续扩展
    graph = nx.DiGraph()
    city_lookup: dict[str, str] = {}

    for row in df[[COL_START_SPOT, COL_END_SPOT, COL_CITY, COL_WEIGHT]].itertuples(index=False):
        start_spot, end_spot, city, weight = row
        if str(start_spot) == str(end_spot):
            # 自环不影响度中心性，直接跳过，避免图中出现无意义自环
            city_lookup.setdefault(str(start_spot), str(city))
            continue
        graph.add_edge(start_spot, end_spot, weight=float(weight))
        city_lookup.setdefault(str(start_spot), str(city))
        city_lookup.setdefault(str(end_spot), str(city))

    if graph.number_of_nodes() == 0:
        return pd.DataFrame(columns=CENTRALITY_COLUMNS)

    centrality_map = nx.degree_centrality(graph)
    degree_map = dict(graph.degree())

    result = pd.DataFrame({
        "spot": list(centrality_map.keys()),
        "degree": [int(degree_map[spot]) for spot in centrality_map],
        "centrality": [float(value) for value in centrality_map.values()],
    })
    result["city"] = result["spot"].map(lambda spot: city_lookup.get(spot, ""))

    result = (
        result.sort_values(["centrality", "degree", "spot"], ascending=[False, False, True])
        .reset_index(drop=True)
    )
    result.insert(0, "rank", range(1, len(result) + 1))
    return result[CENTRALITY_COLUMNS]


def compute_betweenness_centrality(df: pd.DataFrame) -> pd.DataFrame:
    """
    计算有向图中节点的中介中心性（betweenness centrality）。

    中介中心性反映某景点在游客流动路径中“被经过”的桥梁程度，
    数值越高说明该景点越像网络中的中转枢纽。

    返回列：
        rank          排名（按中介中心性降序）
        spot          景点名称
        city          所属城市
        betweenness   中介中心性（0 ~ 1）
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=BETWEENNESS_COLUMNS)

    graph = nx.DiGraph()
    city_lookup: dict[str, str] = {}

    for row in df[[COL_START_SPOT, COL_END_SPOT, COL_CITY, COL_WEIGHT]].itertuples(index=False):
        start_spot, end_spot, city, weight = row
        if str(start_spot) == str(end_spot):
            city_lookup.setdefault(str(start_spot), str(city))
            continue
        graph.add_edge(start_spot, end_spot, weight=float(weight))
        city_lookup.setdefault(str(start_spot), str(city))
        city_lookup.setdefault(str(end_spot), str(city))

    if graph.number_of_nodes() == 0:
        return pd.DataFrame(columns=BETWEENNESS_COLUMNS)

    # weight 参数在 networkx 中表示“距离/成本”，流量越大应视为越容易经过。
    # 因此使用 1/weight 作为距离权重；权重缺失或异常时回退为 1。
    distance_graph = nx.DiGraph()
    distance_graph.add_nodes_from(graph.nodes())
    for u, v, data in graph.edges(data=True):
        w = float(data.get("weight", 1.0) or 1.0)
        distance_graph.add_edge(u, v, distance=1.0 / max(w, 1.0))

    try:
        betweenness_map = nx.betweenness_centrality(distance_graph, weight="distance", normalized=True)
    except Exception:
        # 极端异常时回退到无权重版本，保证功能可用
        betweenness_map = nx.betweenness_centrality(graph, normalized=True)

    result = pd.DataFrame({
        "spot": list(betweenness_map.keys()),
        "betweenness": [float(value) for value in betweenness_map.values()],
    })
    result["city"] = result["spot"].map(lambda spot: city_lookup.get(spot, ""))

    result = (
        result.sort_values(["betweenness", "spot"], ascending=[False, True])
        .reset_index(drop=True)
    )
    result.insert(0, "rank", range(1, len(result) + 1))
    return result[BETWEENNESS_COLUMNS]


def _normalize_series(values: pd.Series) -> pd.Series:
    """将数值序列归一化到 [0, 1]；全相等时返回 0.5，避免除零。"""
    numeric = pd.to_numeric(values, errors="coerce").fillna(0.0)
    min_v = float(numeric.min())
    max_v = float(numeric.max())
    if max_v - min_v <= 1e-12:
        return pd.Series([0.5] * len(numeric), index=numeric.index, dtype=float)
    return (numeric - min_v) / (max_v - min_v)


def build_spot_value_table(df: pd.DataFrame, max_nodes_for_betweenness: int = 120) -> pd.DataFrame:
    """
    汇总景点热度与中介中心性，计算综合价值分。

    综合分 = 0.6 * 热度归一化 + 0.4 * 中介中心性归一化。
    同时给出“高热度 / 网络枢纽”标签依据（位于前 30% 视为突出）。

    为避免超大网络下中介中心性计算过慢，当节点数过多时，
    先按热度筛出候选节点子图再计算中介中心性。
    """
    heat_df = compute_spot_heat(df)
    if heat_df.empty:
        return pd.DataFrame(columns=[
            "spot", "city", "total_weight", "betweenness", "value_score", "is_high_heat", "is_hub",
        ])

    # 大图优化：仅对热度靠前的候选节点计算中介中心性
    unique_spots = heat_df["spot"].nunique()
    if unique_spots > max_nodes_for_betweenness:
        top_spots = set(heat_df.nlargest(max_nodes_for_betweenness, "total_weight")["spot"].astype(str))
        df_for_bet = df[df[COL_START_SPOT].astype(str).isin(top_spots) & df[COL_END_SPOT].astype(str).isin(top_spots)]
        bet_df = compute_betweenness_centrality(df_for_bet)
        # 对未进入候选子图的节点，中介中心性记为 0（不影响热度主导）
    else:
        bet_df = compute_betweenness_centrality(df)

    if heat_df.empty and bet_df.empty:
        return pd.DataFrame(columns=[
            "spot", "city", "total_weight", "betweenness", "value_score", "is_high_heat", "is_hub",
        ])

    base = heat_df[["spot", "city", "total_weight"]].merge(
        bet_df[["spot", "betweenness"]], on="spot", how="outer"
    )
    # 城市信息以热度表为主，缺失时从中介中心性表补
    if "city" not in base.columns:
        base["city"] = ""
    base["city"] = base["city"].fillna("")
    missing_city = base["city"] == ""
    if missing_city.any():
        city_map = bet_df.set_index("spot")["city"].to_dict()
        base.loc[missing_city, "city"] = base.loc[missing_city, "spot"].map(city_map).fillna("")

    base["total_weight"] = pd.to_numeric(base["total_weight"], errors="coerce").fillna(0).astype(int)
    base["betweenness"] = pd.to_numeric(base["betweenness"], errors="coerce").fillna(0.0)

    heat_norm = _normalize_series(base["total_weight"])
    bet_norm = _normalize_series(base["betweenness"])
    base["value_score"] = 0.6 * heat_norm + 0.4 * bet_norm

    # 前 30%（至少 1 个，且值需大于 0）标记为突出
    n = len(base)
    top_k = max(1, int(np.ceil(n * 0.3)))
    heat_threshold = base["total_weight"].nlargest(top_k).min() if n else 0
    bet_threshold = base["betweenness"].nlargest(top_k).min() if n else 0.0
    base["is_high_heat"] = (base["total_weight"] >= heat_threshold) & (base["total_weight"] > 0)
    base["is_hub"] = (base["betweenness"] >= bet_threshold) & (base["betweenness"] > 0)

    return base.sort_values(["value_score", "total_weight", "betweenness"], ascending=False).reset_index(drop=True)


def _build_flow_graph(df: pd.DataFrame) -> nx.DiGraph:
    """基于筛选后的流动数据构建有向图（边权重为累计流量）。"""
    graph = nx.DiGraph()
    if df is None or df.empty:
        return graph
    grouped = (
        df.groupby([COL_START_SPOT, COL_END_SPOT, COL_CITY], as_index=False)[COL_WEIGHT]
        .sum()
    )
    for row in grouped.itertuples(index=False):
        start_spot, end_spot, city, weight = row
        if str(start_spot) == str(end_spot):
            graph.add_node(str(start_spot), city=str(city))
            continue
        graph.add_edge(str(start_spot), str(end_spot), weight=float(weight), city=str(city))
        graph.nodes[str(start_spot)].setdefault("city", str(city))
        graph.nodes[str(end_spot)].setdefault("city", str(city))
    return graph


def _pick_next_spot(graph: nx.DiGraph, current: str, remaining: set[str], value_map: dict[str, float]) -> tuple[str | None, float]:
    """
    从当前节点出发，沿已有流动边挑选下一个景点。

    优先级：
    1. 出边（当前 -> 候选）中权重高且综合价值高的未访问节点；
    2. 若无出边可达，则考虑入边（候选 -> 当前）；
    3. 若仍无边可达，返回 None（由上层做兜底）。
    """
    candidates: list[tuple[str, float, float]] = []  # (spot, edge_weight, node_value)

    # 1) 出边优先：符合“沿着已有游客流动边拼接游览顺序”
    for _, nxt, data in graph.out_edges(current, data=True):
        if nxt in remaining:
            candidates.append((nxt, float(data.get("weight", 0.0)), float(value_map.get(nxt, 0.0))))

    # 2) 无出边时，退而选择有入边连接的未访问节点
    if not candidates:
        for prev, _, data in graph.in_edges(current, data=True):
            if prev in remaining:
                candidates.append((prev, float(data.get("weight", 0.0)), float(value_map.get(prev, 0.0))))

    if not candidates:
        return None, 0.0

    max_w = max(c[1] for c in candidates) or 1.0
    max_v = max(c[2] for c in candidates) or 1.0
    # 边流量优先（0.7），节点价值辅助（0.3）
    ranked = sorted(
        candidates,
        key=lambda item: (0.7 * (item[1] / max_w) + 0.3 * (item[2] / max_v), item[1], item[2]),
        reverse=True,
    )
    best = ranked[0]
    return best[0], best[1]


def generate_itinerary(df: pd.DataFrame, days: int = 1, max_spots: int | None = None) -> dict:
    """
    基于当前筛选后的游客流动子网络生成游览行程。

    参数：
        df:        筛选后的流动数据。
        days:      1 表示一日游，2 表示两日游。
        max_spots: 最大景点数；不传时按天数自动确定（一日游 4、两日游 6）。

    返回字典：
        {
          "ok": bool,
          "message": str,
          "days": int,
          "spots": DataFrame(ITINERARY_COLUMNS),
          "summary": dict
        }
    """
    result = {
        "ok": False,
        "message": "",
        "days": days,
        "spots": pd.DataFrame(columns=ITINERARY_COLUMNS),
        "summary": {},
    }

    if df is None or df.empty:
        result["message"] = "当前筛选条件下没有流动数据，无法生成行程。请调整城市、季节或同行类型。"
        return result

    days = 2 if int(days) == 2 else 1
    default_max = 4 if days == 1 else 6
    limit = max(2, int(max_spots)) if max_spots is not None else default_max
    # 按天数硬性限制
    limit = min(limit, default_max)

    value_table = build_spot_value_table(df)
    graph = _build_flow_graph(df)

    if value_table.empty or graph.number_of_nodes() < 2:
        result["message"] = "当前筛选后的网络节点太少（少于 2 个景点），无法生成行程。请放宽筛选条件。"
        return result

    available_nodes = set(value_table["spot"].astype(str))
    available_nodes.update([str(n) for n in graph.nodes()])
    if len(available_nodes) < 2:
        result["message"] = "当前筛选后的网络节点太少，无法生成行程。请放宽筛选条件。"
        return result

    limit = min(limit, len(available_nodes))
    if limit < 2:
        result["message"] = "可用景点数量不足，无法生成行程。请放宽筛选条件。"
        return result

    value_map = {str(row.spot): float(row.value_score) for row in value_table.itertuples(index=False)}
    info_map = {
        str(row.spot): {
            "city": str(row.city),
            "heat": int(row.total_weight),
            "betweenness": float(row.betweenness),
            "is_high_heat": bool(row.is_high_heat),
            "is_hub": bool(row.is_hub),
            "value_score": float(row.value_score),
        }
        for row in value_table.itertuples(index=False)
    }

    # 选择起点：综合价值最高，且优先有出边的节点（便于沿边生成）
    ranked_starts = sorted(
        available_nodes,
        key=lambda spot: (
            1 if graph.out_degree(spot) > 0 else 0,
            value_map.get(spot, 0.0),
            info_map.get(spot, {}).get("heat", 0),
        ),
        reverse=True,
    )
    start = ranked_starts[0]
    route: list[str] = [start]
    edge_weights: list[float | None] = [None]
    remaining = set(available_nodes)
    remaining.discard(start)

    while len(route) < limit and remaining:
        current = route[-1]
        next_spot, edge_weight = _pick_next_spot(graph, current, remaining, value_map)
        if next_spot is None:
            # 兜底：网络断开时，选择综合价值最高的未访问景点
            next_spot = max(remaining, key=lambda spot: (value_map.get(spot, 0.0), info_map.get(spot, {}).get("heat", 0)))
            edge_weight = None
        route.append(next_spot)
        edge_weights.append(edge_weight)
        remaining.discard(next_spot)

    if len(route) < 2:
        result["message"] = "当前筛选后的网络节点太少，无法生成可用行程。请放宽筛选条件。"
        return result

    # 组装结构化行程
    rows = []
    split_point = 4 if days == 2 else limit  # 两日游：前 4 个为 Day1，剩余为 Day2
    for idx, spot in enumerate(route, start=1):
        info = info_map.get(spot, {"city": "", "heat": 0, "betweenness": 0.0, "is_high_heat": False, "is_hub": False})
        reasons = []
        if info.get("is_high_heat"):
            reasons.append("高热度")
        if info.get("is_hub"):
            reasons.append("网络枢纽")
        if not reasons:
            reasons.append("综合价值较高")

        # 补充与上一站的衔接说明（不改变“理由”字段的核心含义）
        prev_weight = edge_weights[idx - 1]
        reason_text = "、".join(reasons)
        if idx > 1 and prev_weight is not None and prev_weight > 0:
            reason_text += f"；与上一站存在历史流动（权重 {int(prev_weight)}）"
        elif idx > 1:
            reason_text += "；与上一站无直接强流动边，按综合价值补充"

        day_no = 1 if idx <= split_point else 2
        rows.append({
            "day": day_no,
            "order": idx,
            "spot": spot,
            "city": info.get("city", ""),
            "reason": reason_text,
            "heat": int(info.get("heat", 0)),
            "betweenness": float(info.get("betweenness", 0.0)),
            "from_prev_weight": None if prev_weight is None else int(prev_weight),
        })

    spots_df = pd.DataFrame(rows, columns=ITINERARY_COLUMNS)
    result["ok"] = True
    result["spots"] = spots_df
    result["summary"] = {
        "spot_count": len(spots_df),
        "day1_count": int((spots_df["day"] == 1).sum()),
        "day2_count": int((spots_df["day"] == 2).sum()),
        "total_heat": int(spots_df["heat"].sum()),
    }
    result["message"] = "行程生成成功。"
    return result
