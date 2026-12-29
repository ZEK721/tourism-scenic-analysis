"""
Streamlit 主程序入口
====================
运行方式（在项目根目录执行）：
    streamlit run app.py
"""

import html
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# 保证从任意工作目录启动时都能正确导入 src 包
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analysis import (
    compute_betweenness_centrality,
    compute_degree_centrality,
    compute_spot_heat,
    generate_itinerary,
)  # noqa: E402
from src.config import (  # noqa: E402
    ALL_VALUE,
    DEFAULT_NETWORK_NODES,
    DEFAULT_TOP_N,
    PARTNER_LABELS,
    PARTNER_OPTIONS,
    SEASON_LABELS,
    SEASON_OPTIONS,
)
from src.data_loader import (  # noqa: E402
    DataLoadError,
    get_available_cities,
    load_flow_data,
)
try:
    from src.visualization import (  # noqa: E402
        build_betweenness_bar_figure,
        build_centrality_bar_figure,
        build_flow_network_figure,
        build_heat_bar_figure,
        build_route_network_figure,
    )
except Exception as _import_err:
    import traceback as _traceback
    st.error(f"visualization 导入失败：{_import_err}")
    st.code(_traceback.format_exc())
    st.stop()

# ---------------------------------------------------------------------------
# 页面视觉主题（深海青 + 暖珊瑚，纯 CSS 美化，无需额外依赖）
# ---------------------------------------------------------------------------
APP_CSS = """
:root {
    --primary: #0f4c5c;
    --primary-light: #1d7a8c;
    --accent: #f26b4e;
    --ink: #223846;
    --muted: #617886;
    --line: #e4edf2;
}
[data-testid="stAppViewContainer"] {
    background: linear-gradient(180deg, #f5f9fb 0%, #fcf9f5 100%);
    color: var(--ink);
    font-family: "Microsoft YaHei", "PingFang SC", "SimHei", sans-serif;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1420px; padding-top: 1.2rem; padding-bottom: 3rem; }

/* 顶部横幅 */
.hero {
    position: relative;
    overflow: hidden;
    border-radius: 20px;
    padding: 28px 34px;
    margin-bottom: 18px;
    background: linear-gradient(120deg, #0d3d4c 0%, #176f80 58%, #e8865a 145%);
    box-shadow: 0 12px 30px rgba(15, 76, 92, 0.18);
    color: #ffffff;
}
.hero::before {
    content: "";
    position: absolute;
    width: 260px; height: 260px;
    right: -60px; top: -110px;
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.10);
}
.hero::after {
    content: "";
    position: absolute;
    width: 150px; height: 150px;
    right: 150px; bottom: -100px;
    border-radius: 50%;
    border: 28px solid rgba(255, 255, 255, 0.07);
}
.hero-badge {
    display: inline-block;
    font-size: 0.72rem;
    letter-spacing: 0.14em;
    padding: 4px 12px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.18);
    margin-bottom: 10px;
}
.hero-title {
    font-size: 2rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    line-height: 1.3;
}
.hero-sub {
    margin-top: 8px;
    font-size: 0.94rem;
    opacity: 0.92;
    max-width: 880px;
    line-height: 1.6;
}
.hero-chips { margin-top: 16px; display: flex; flex-wrap: wrap; gap: 10px; }
.hero-chips span {
    font-size: 0.82rem;
    padding: 5px 13px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.22);
}

/* 当前筛选状态条 */
.filter-bar {
    display: flex; flex-wrap: wrap; align-items: center; gap: 10px;
    background: #ffffff;
    border: 1px solid var(--line);
    border-left: 4px solid var(--accent);
    border-radius: 12px;
    padding: 10px 16px;
    margin-bottom: 14px;
    box-shadow: 0 3px 12px rgba(15, 76, 92, 0.05);
    font-size: 0.9rem;
}
.filter-label {
    font-weight: 700;
    color: var(--primary);
    background: #e8f3f5;
    border-radius: 8px;
    padding: 3px 10px;
}
.filter-item { color: var(--muted); }
.filter-item b { color: var(--ink); font-weight: 600; }

/* 侧边栏：深海青背景 + 浅色文字 */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #124c5c 0%, #0d2f3c 100%);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #d8eaef !important;
}
section[data-testid="stSidebar"] hr { border-color: rgba(255, 255, 255, 0.18); }
section[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: rgba(255, 255, 255, 0.10);
    border-color: rgba(255, 255, 255, 0.28);
    color: #ffffff;
}
section[data-testid="stSidebar"] [data-baseweb="select"] input { color: #ffffff !important; }
section[data-testid="stSidebar"] [data-baseweb="select"] svg { fill: #d8eaef; }
section[data-testid="stSidebar"] [data-baseweb="tag"] {
    background-color: rgba(242, 107, 78, 0.30);
    border-color: rgba(242, 107, 78, 0.65);
}
section[data-testid="stSidebar"] [data-baseweb="tag"] span,
section[data-testid="stSidebar"] [data-baseweb="tag"] svg { color: #ffffff; fill: #ffffff; }
section[data-testid="stSidebar"] [data-testid="stAlert"] {
    background: rgba(255, 255, 255, 0.10);
    border-color: rgba(255, 255, 255, 0.25);
    color: #eaf6f8;
}
.side-title { display: flex; align-items: center; gap: 12px; margin: 4px 0 18px; }
.side-icon {
    width: 40px; height: 40px; border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    background: rgba(242, 107, 78, 0.25);
    border: 1px solid rgba(242, 107, 78, 0.5);
    font-size: 1.25rem;
}
.side-main { font-size: 1.2rem; font-weight: 700; color: #ffffff; }
.side-sub { font-size: 0.68rem; letter-spacing: 0.18em; color: rgba(255, 255, 255, 0.55); }

/* 标题与说明文字 */
h1, h2, h3, h4 { color: var(--primary); }
[data-testid="stSubheader"] { color: var(--primary) !important; font-weight: 700 !important; }
[data-testid="stCaptionContainer"] { color: var(--muted) !important; line-height: 1.6; }

/* 标签页：卡片式导航 */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 8px;
    background: #ffffff;
    padding: 8px;
    border: 1px solid var(--line);
    border-radius: 16px;
    box-shadow: 0 4px 18px rgba(15, 76, 92, 0.06);
    margin-bottom: 12px;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    border-radius: 11px;
    padding: 10px 18px;
    color: #57707e;
    font-weight: 600;
    font-size: 0.95rem;
    transition: all 0.2s ease;
}
[data-testid="stTabs"] [data-baseweb="tab"]:hover { background: #eef6f8; color: var(--primary); }
[data-testid="stTabs"] [aria-selected="true"] {
    background: linear-gradient(135deg, #0f4c5c, #1d7a8c) !important;
    color: #ffffff !important;
    box-shadow: 0 4px 12px rgba(15, 76, 92, 0.22);
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stTabs"] [data-baseweb="tab-border"] { display: none; }

/* 指标卡 */
[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid var(--line);
    border-left: 4px solid var(--accent);
    border-radius: 14px;
    padding: 16px 18px;
    box-shadow: 0 4px 16px rgba(15, 76, 92, 0.05);
}
[data-testid="stMetricLabel"] { color: #5c7381 !important; font-size: 0.9rem !important; }
[data-testid="stMetricValue"] { color: var(--primary) !important; font-size: 1.7rem !important; font-weight: 700 !important; }

/* 图表与表格容器 */
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 6px;
    box-shadow: 0 4px 18px rgba(15, 76, 92, 0.05);
}
[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: var(--line) !important;
    border-radius: 14px !important;
    background: #ffffff;
}
[data-testid="stAlert"] { border-radius: 12px !important; border-left-width: 4px !important; }
[data-testid="stRadio"] [role="radiogroup"] { gap: 12px; }

/* 下载按钮 */
[data-testid="stDownloadButton"] button, [data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #f26b4e, #e85d3f) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(242, 107, 78, 0.25);
}

/* 页脚 */
.app-footer {
    margin-top: 28px;
    padding: 16px 20px;
    border-radius: 14px;
    background: #ffffff;
    border: 1px solid var(--line);
    color: var(--muted);
    font-size: 0.82rem;
    line-height: 1.7;
}
.app-footer b { color: var(--primary); }
"""

st.set_page_config(
    page_title="游客流动网络分析平台",
    page_icon="🧭",
    layout="wide",
)

# 注入自定义样式
st.markdown(f"<style>{APP_CSS}</style>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 带缓存的数据读取函数（避免每次交互都重新读取 CSV）
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def cached_city_options() -> list[str]:
    """缓存城市列表。"""
    return get_available_cities()


@st.cache_data(show_spinner="正在加载游客流动数据...")
def cached_flow_data(cities: tuple[str, ...], season: str, partner_type: str) -> pd.DataFrame:
    """缓存筛选结果；参数需可哈希，所以城市列表以元组传入。"""
    return load_flow_data(list(cities), season, partner_type)


# ---------------------------------------------------------------------------
# 表格展示辅助函数
# ---------------------------------------------------------------------------
def flow_preview(df: pd.DataFrame, limit: int = 200) -> pd.DataFrame:
    """将原始字段转为中文表头，便于阅读。"""
    view = df.head(limit).copy()
    view["season"] = view["season"].map(lambda value: SEASON_LABELS.get(value, value))
    view["partner_type"] = view["partner_type"].map(
        lambda value: PARTNER_LABELS.get(value, value)
    )
    view = view.rename(columns={
        "start_spot": "起点景点",
        "end_spot": "终点景点",
        "weight": "流动权重",
        "city": "城市",
        "season": "季节",
        "partner_type": "同行类型",
    })
    return view[["城市", "起点景点", "终点景点", "流动权重", "季节", "同行类型"]]


def heat_table(heat_df: pd.DataFrame, limit: int = 200) -> pd.DataFrame:
    """景点热度表转为中文表头。"""
    return heat_df.head(limit).rename(columns={
        "rank": "排名",
        "spot": "景点",
        "city": "城市",
        "out_weight": "流出流量",
        "in_weight": "流入流量",
        "total_weight": "总热度",
    })


def centrality_table(centrality_df: pd.DataFrame, limit: int = 200) -> pd.DataFrame:
    """节点中心性表转为中文表头。"""
    return centrality_df.head(limit).rename(columns={
        "rank": "排名",
        "spot": "景点",
        "city": "城市",
        "degree": "度数（入度+出度）",
        "centrality": "度中心性",
    })


# ---------------------------------------------------------------------------
# 页面标题与数据加载
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
      <div class="hero-badge">🧭 CHINA TOURIST MOBILITY NETWORK</div>
      <div class="hero-title">游客流动网络分析平台</div>
      <div class="hero-sub">
        基于北大游客流动网络数据集，探索同城景点之间的游客转移关系、热度格局与枢纽节点，
        并自动生成可参考的旅行路线。
      </div>
      <div class="hero-chips">
        <span>🗺️ 360 座城市</span>
        <span>📍 20,487 个景点</span>
        <span>🔥 景点热度</span>
        <span>📐 中心性分析</span>
        <span>🧳 智能行程</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

try:
    city_options = cached_city_options()
except DataLoadError as exc:
    st.error(str(exc))
    st.stop()

# ---------------------------------------------------------------------------
# 侧边栏筛选组件
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div class="side-title">
          <div class="side-icon">🎛️</div>
          <div>
            <div class="side-main">分析筛选</div>
            <div class="side-sub">FILTER PANEL</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    selected_cities = st.multiselect(
        "城市（可多选）",
        options=city_options,
        default=[],
        help="不选择表示全部城市；支持输入关键词搜索。",
    )
    st.caption("说明：城市筛选决定分析范围；行程生成功能建议选择 1 个城市。")
    st.caption(f"共 {len(city_options)} 个城市可选，不选表示全部城市。")

    season = st.selectbox(
        "季节",
        options=SEASON_OPTIONS,
        index=0,
        format_func=lambda value: f"{value}（{SEASON_LABELS.get(value, value)}）",
        help="按出发季节筛选游客流动数据；all 表示使用完整网络数据。",
    )
    st.caption("说明：季节反映出行时间维度，不同季节热门景点和流动路径可能不同。")

    partner_type = st.selectbox(
        "同行类型",
        options=PARTNER_OPTIONS,
        index=0,
        format_func=lambda value: f"{value}（{PARTNER_LABELS.get(value, value)}）",
        help="按同行人群筛选；all 表示使用完整网络数据。",
    )
    st.caption("说明：同行类型反映出行人群差异（独自/家庭/朋友），可用于观察不同人群偏好。")

    st.divider()
    if season != ALL_VALUE and partner_type != ALL_VALUE:
        st.warning("季节和同行类型不能同时交叉筛选：当前将优先按季节筛选，同行类型选择将被忽略。")
    elif season != ALL_VALUE:
        st.caption("提示：已按具体季节筛选；如需按同行类型筛选，请将季节切回 all。")
    elif partner_type != ALL_VALUE:
        st.caption("提示：已按同行类型筛选；如需按季节筛选，请将同行类型切回 all。")
    else:
        st.caption("说明：原始数据按季节、同行类型分别统计，两者不支持交叉筛选；若同时选择具体值，将优先按季节筛选。")

# ---------------------------------------------------------------------------
# 按筛选条件取数
# ---------------------------------------------------------------------------
try:
    df = cached_flow_data(tuple(selected_cities), season, partner_type)
except DataLoadError as exc:
    st.error(str(exc))
    st.stop()

# 展示数据加载提示（如空结果、无法交叉筛选等）
notice = df.attrs.get("notice") if hasattr(df, "attrs") else None
if notice:
    st.info(notice)

city_text = "、".join(selected_cities) if selected_cities else "全部城市"
season_text = html.escape(str(SEASON_LABELS.get(season, season)))
partner_text = html.escape(str(PARTNER_LABELS.get(partner_type, partner_type)))
city_display = html.escape(city_text if len(city_text) <= 40 else city_text[:40] + "…")
st.markdown(
    f'<div class="filter-bar">'
    f'<span class="filter-label">当前筛选</span>'
    f'<span class="filter-item">🏙️ 城市：<b>{city_display}</b></span>'
    f'<span class="filter-item">🍃 季节：<b>{season_text}</b></span>'
    f'<span class="filter-item">👥 同行类型：<b>{partner_text}</b></span>'
    f'</div>',
    unsafe_allow_html=True,
)

# 预先计算分析结果（各 Tab 共用，避免重复计算）
heat_df = compute_spot_heat(df)
centrality_df = compute_degree_centrality(df)

# ---------------------------------------------------------------------------
# Tab 布局
# ---------------------------------------------------------------------------
tab_overview, tab_network, tab_heat, tab_centrality, tab_itinerary = st.tabs([
    "📋 数据概览",
    "🕸️ 游客流动网络图",
    "🔥 景点热度排名",
    "📐 节点中心性分析",
    "🧳 自动出行计划",
])

# ============================ Tab1：数据概览 ============================
with tab_overview:
    st.subheader("数据概览")

    col_records, col_spots, col_flow, col_avg = st.columns(4)
    total_records = len(df)
    spot_count = (
        pd.concat([df["start_spot"], df["end_spot"]]).nunique() if not df.empty else 0
    )
    total_weight = int(df["weight"].sum()) if not df.empty else 0
    avg_weight = float(df["weight"].mean()) if not df.empty else 0.0
    col_records.metric("总流动记录数", f"{total_records:,}", help="当前筛选条件下的景点流动边记录条数。")
    col_spots.metric("涉及景点数量", f"{spot_count:,}", help="当前筛选结果中出现过的景点总数（起点+终点去重）。")
    col_flow.metric("总流动权重", f"{total_weight:,}", help="所有流动记录的权重总和，可理解为总体流动热度。")
    col_avg.metric("平均边权重", f"{avg_weight:.2f}", help="每条流动记录的平均权重，反映单条路径的平均热度。")

    if df.empty:
        st.warning("当前筛选条件下没有数据，请调整侧边栏筛选条件。")
    else:
        st.markdown("#### 数据预览")
        st.caption(f"仅展示前 {min(200, total_records)} 条记录，共 {total_records:,} 条。字段说明：起点/终点为同城景点，流动权重为历史游客转移次数。")
        st.dataframe(
            flow_preview(df),
            width="stretch",
            hide_index=True,
            height=420,
        )

# ========================= Tab2：游客流动网络图 =========================
with tab_network:
    st.subheader("游客流动网络图")
    st.caption(
        f"节点为景点，连线为同城景点间的游客转移（方向由起点指向终点）；"
        f"为保证可读性，默认展示热度前 {DEFAULT_NETWORK_NODES} 个景点。"
        "鼠标悬浮节点或连线中点可查看城市、流动权重等信息。"
    )

    # 数据过少时给出提示，避免绘图报错
    valid_spot_count = (
        pd.concat([df["start_spot"], df["end_spot"]]).nunique() if not df.empty else 0
    )
    if df.empty or valid_spot_count < 2:
        st.warning(
            "筛选后数据过少（有效景点不足 2 个），无法绘制游客流动网络图。"
            "请放宽城市、季节或同行类型筛选条件。"
        )
    else:
        with st.container(border=True):
            st.caption("🎛️ 网络显示设置")
            c1, c2, c3 = st.columns(3)
            min_weight = int(df["weight"].min()) if not df.empty else 1
            max_weight = int(df["weight"].max()) if not df.empty else 1
            weight_threshold = c1.slider("最小流动权重", min_value=min_weight, max_value=max_weight, value=min_weight, step=1, help="过滤掉权重小于该值的流动边，减少弱连接噪声。")
            top_edges = c2.slider("最多显示边数（按权重）", min_value=20, max_value=500, value=200, step=10, help="只保留权重最高的前 N 条边，避免网络图过于拥挤。")
            top_nodes = c3.slider("最多显示节点数（按热度）", min_value=10, max_value=80, value=DEFAULT_NETWORK_NODES, step=5, help="只展示热度最高的前 N 个景点节点，提高可读性。")

        filtered_network_df = df[df["weight"] >= weight_threshold].copy()
        if not filtered_network_df.empty:
            filtered_network_df = filtered_network_df.nlargest(top_edges, "weight")

        net_nodes = pd.concat([filtered_network_df["start_spot"], filtered_network_df["end_spot"]]).nunique() if not filtered_network_df.empty else 0
        st.caption(f"当前网络：{len(filtered_network_df):,} 条边，{net_nodes:,} 个节点（过滤后）")

        network_fig = build_flow_network_figure(filtered_network_df, top_n=top_nodes)
        if network_fig is None:
            st.warning(
                "筛选后没有可用的景点间流动关系，无法绘制网络图。"
                "请尝试降低最小流动权重、增加边数上限，或调整筛选条件。"
            )
        else:
            st.plotly_chart(network_fig, width="stretch")
            st.caption("节点大小与颜色深浅表示景点热度；悬浮连线中点可查看方向与权重。")

# ========================= Tab3：景点热度排名 ==========================
with tab_heat:
    st.subheader("景点热度排名")
    st.caption("热度 = 该景点作为起点的流出流量 + 作为终点的流入流量。")

    if heat_df.empty:
        st.warning("当前筛选条件下没有可统计的景点热度数据，请调整筛选条件。")
    else:
        heat_fig = build_heat_bar_figure(heat_df, top_n=DEFAULT_TOP_N)
        if heat_fig is not None:
            st.plotly_chart(heat_fig, width="stretch")

        st.markdown("#### 热度排名表")
        st.caption(f"共 {len(heat_df):,} 个景点，最多展示前 200 条。")
        st.dataframe(
            heat_table(heat_df),
            width="stretch",
            hide_index=True,
            height=420,
            column_config={
                "排名": st.column_config.NumberColumn(width="small"),
                "总热度": st.column_config.NumberColumn(format="%d"),
                "流入流量": st.column_config.NumberColumn(format="%d"),
                "流出流量": st.column_config.NumberColumn(format="%d"),
            },
        )

# ======================== Tab4：节点中心性分析 =========================
with tab_centrality:
    st.subheader("节点中心性分析")
    st.caption(
        "基于 networkx 构建有向图：度中心性反映连接广度，中介中心性反映“桥梁/中转”作用。"
        "行程推荐会同时参考热度与中介中心性。"
    )

    metric_type = st.radio("选择中心性指标", options=["degree", "betweenness"], horizontal=True,
                           format_func=lambda x: "度中心性（连接广度）" if x == "degree" else "中介中心性（桥梁枢纽）",
                           help="度中心性看连接数量；中介中心性看是否处于游客流动路径的关键中转位置。")
    st.caption("说明：度中心性高=连接景点多；中介中心性高=更像“必经枢纽”。")

    if metric_type == "degree":
        if centrality_df.empty:
            st.warning("当前筛选条件下没有可计算中心性的节点，请调整筛选条件。")
        else:
            st.markdown("#### 度中心性排名表")
            st.caption(f"共 {len(centrality_df):,} 个节点，最多展示前 200 条。")
            st.dataframe(
                centrality_table(centrality_df),
                width="stretch",
                hide_index=True,
                height=420,
                column_config={
                    "排名": st.column_config.NumberColumn(width="small"),
                    "度数（入度+出度）": st.column_config.NumberColumn(format="%d"),
                    "度中心性": st.column_config.NumberColumn(format="%.4f"),
                },
            )
            centrality_fig = build_centrality_bar_figure(centrality_df, top_n=DEFAULT_TOP_N)
            if centrality_fig is not None:
                st.plotly_chart(centrality_fig, width="stretch")
    else:
        bet_df = compute_betweenness_centrality(df)
        if bet_df.empty:
            st.warning("当前筛选条件下没有可计算中介中心性的节点，请调整筛选条件。")
        else:
            st.markdown("#### 中介中心性排名表")
            st.caption(f"共 {len(bet_df):,} 个节点，最多展示前 200 条。")
            bet_show = bet_df.head(200).rename(columns={"rank": "排名", "spot": "景点", "city": "城市", "betweenness": "中介中心性"})
            st.dataframe(
                bet_show,
                width="stretch",
                hide_index=True,
                height=420,
                column_config={
                    "排名": st.column_config.NumberColumn(width="small"),
                    "中介中心性": st.column_config.NumberColumn(format="%.4f"),
                },
            )
            bet_fig = build_betweenness_bar_figure(bet_df, top_n=DEFAULT_TOP_N)
            if bet_fig is not None:
                st.plotly_chart(bet_fig, width="stretch")


# ======================== Tab5：自动出行计划 =========================
with tab_itinerary:
    st.subheader("自动出行计划")
    st.caption(
        "基于当前筛选后的游客流动子网络，综合景点热度与中介中心性挑选高价值节点，"
        "并沿历史流动边（优先高流量路径）拼接游览顺序。"
    )
    st.info(
        "说明：本行程基于历史游客流动网络生成，仅反映游客偏好路径，"
        "不包含地理位置、开放时间、门票信息。"
    )

    with st.container(border=True):
        st.caption("🧳 行程设置")
        day_option = st.radio(
            "选择行程天数",
            options=["one_day", "two_day"],
            format_func=lambda x: "一日游（最多 4 个景点）" if x == "one_day" else "两日游（最多 6 个景点）",
            horizontal=True,
            help="一日游适合快速打卡核心景点；两日游会在更大范围内串联高价值景点。",
        )
        st.caption("说明：系统会综合景点热度与中介中心性选点，并沿历史高流量路径安排顺序。")
        days = 1 if day_option == "one_day" else 2

        # 行程按单城市生成更合理（原始流动边为同城），避免跨城混合导致跳转
        itinerary_df = df
        itinerary_city = None
        if len(selected_cities) == 0:
            st.warning("请先在左侧侧边栏选择 1 个城市，再生成出行计划（本数据集仅包含同城景点流动）。")
            itinerary_df = df.iloc[0:0].copy()
        elif len(selected_cities) > 1:
            itinerary_city = st.selectbox("选择要生成行程的城市（从已勾选城市中选择）", options=selected_cities, index=0)
            itinerary_df = df[df["city"].astype(str) == str(itinerary_city)].copy()
        else:
            itinerary_city = selected_cities[0]
            itinerary_df = df[df["city"].astype(str) == str(itinerary_city)].copy()

    # 基本可行性检查
    valid_spot_count_it = (
        pd.concat([itinerary_df["start_spot"], itinerary_df["end_spot"]]).nunique() if not itinerary_df.empty else 0
    )
    if len(selected_cities) == 0:
        pass
    elif itinerary_df.empty or valid_spot_count_it < 2:
        st.warning(
            "筛选后数据过少（有效景点不足 2 个），无法生成行程。"
            "请放宽城市、季节或同行类型筛选条件。"
        )
    else:
        if itinerary_city:
            st.caption(f"当前生成城市：{itinerary_city}")
        try:
            plan = generate_itinerary(itinerary_df, days=days)
        except Exception as exc:
            st.error(f"行程生成失败：{exc}")
            plan = {"ok": False, "message": "行程生成失败，请稍后重试或调整筛选条件。", "spots": pd.DataFrame()}

        if not plan.get("ok"):
            st.warning(plan.get("message", "当前筛选条件下无法生成行程，请调整筛选条件。"))
        else:
            spots_plan = plan["spots"].copy()
            summary = plan.get("summary", {})
            c1, c2, c3 = st.columns(3)
            c1.metric("行程景点数", f"{summary.get('spot_count', len(spots_plan))}", help="本次行程包含的景点总数。")
            c2.metric("覆盖天数", f"{days} 天", help="一日游/两日游的行程天数。")
            c3.metric("景点累计热度", f"{summary.get('total_heat', 0):,}", help="行程中所有景点热度之和，反映整体热度水平。")

            # 分天展示
            for day_no in sorted(spots_plan["day"].unique()):
                day_df = spots_plan[spots_plan["day"] == day_no].copy()
                day_label = "Day 1" if day_no == 1 else "Day 2"
                st.markdown(f"#### {day_label} 推荐路线")
                route_text = " → ".join(day_df["spot"].astype(str).tolist())
                st.success(f"游览顺序：{route_text}")

                show_df = day_df[["order", "spot", "city", "reason", "heat", "betweenness"]].rename(columns={
                    "order": "游览顺序",
                    "spot": "景点",
                    "city": "城市",
                    "reason": "推荐理由",
                    "heat": "景点热度",
                    "betweenness": "中介中心性",
                })
                st.dataframe(
                    show_df,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "游览顺序": st.column_config.NumberColumn(width="small"),
                        "景点热度": st.column_config.NumberColumn(format="%d"),
                        "中介中心性": st.column_config.NumberColumn(format="%.4f"),
                    },
                )

            st.caption(
                "推荐理由说明：“高热度”表示该景点在当前筛选网络中的流入/流出总量位居前列；"
                "“网络枢纽”表示该景点中介中心性较高，在游客流动路径中承担连接作用。"
            )

            # 路线可视化
            st.markdown("#### 路线网络可视化")
            route_spots = spots_plan["spot"].astype(str).tolist()
            route_fig = build_route_network_figure(itinerary_df, route_spots, title=f"{itinerary_city} 行程路线网络图")
            if route_fig is None:
                st.info("当前数据不足，无法绘制路线网络图。")
            else:
                st.plotly_chart(route_fig, width="stretch")
                st.caption("橙色高亮为推荐路线及顺序，浅蓝色为同城背景网络节点。")

            # 导出行程 CSV
            export_df = spots_plan.rename(columns={
                "day": "天数",
                "order": "游览顺序",
                "spot": "景点",
                "city": "城市",
                "reason": "推荐理由",
                "heat": "景点热度",
                "betweenness": "中介中心性",
                "from_prev_weight": "与上一站流动权重",
            })
            csv_bytes = export_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
            file_city = str(itinerary_city or "全部城市")
            st.download_button(
                label="下载行程 CSV",
                data=csv_bytes,
                file_name=f"itinerary_{file_city}_{days}day.csv",
                mime="text/csv",
                help="导出当前行程表，便于写入报告或进一步编辑。",
            )

# ---------------------------------------------------------------------------
# 页脚
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="app-footer">
      <b>数据来源：</b>Zheng, Y., Wang, J., Zhang, Y. et al.
      A dataset of tourist mobility networks across China derived from online travel blogs.
      Sci Data 13, 443 (2026). 数据托管于 Figshare，CC BY 4.0 协议。<br>
      <b>使用提示：</b>平台仅基于历史游客流动网络进行分析，行程推荐不含地理位置、开放时间与门票信息。
    </div>
    """,
    unsafe_allow_html=True,
)
