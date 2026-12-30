"""
Streamlit 主程序入口
====================
运行方式（在项目根目录执行）：
    streamlit run app.py
"""

import math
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
# 页面视觉主题（低饱和深青 + 暖灰 + 金色，简洁学术风格）
# 仅通过 CSS 调整样式，不改变组件与业务逻辑；深色模式下固定为浅色主题
# ---------------------------------------------------------------------------
APP_CSS = """
:root, [data-theme="light"], [data-theme="dark"] {
    --bg-page: #F7F5F0;
    --bg-main: #FFFFFF;
    --bg-sidebar: #1F3A3D;
    --primary: #2F5D62;
    --primary-dark: #1F3A3D;
    --primary-hover: #264B50;
    --accent: #C9A86A;
    --text-main: #222222;
    --text-muted: #666666;
    --border: #E5E1D8;
    --row-alt: #FAF8F3;
    --success: #4E7A5A;
    --warning: #B0833A;
    --error: #A84B4B;
    --font-stack: "Inter", "Source Han Sans SC", "Noto Sans CJK SC", "思源黑体",
                  "Microsoft YaHei", "PingFang SC", sans-serif;
    color-scheme: light;
}

/* 全局背景与主内容区 */
[data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background-color: var(--bg-page) !important;
}
[data-testid="stHeader"] { background-color: transparent !important; }
[data-testid="stAppViewContainer"] {
    color: var(--text-main);
    font-family: var(--font-stack);
}
.block-container {
    max-width: 1400px;
    background-color: var(--bg-main);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(31, 58, 61, 0.04);
    padding: 28px 36px 48px;
    margin-top: 8px;
}

/* 标题：左侧 4px 金色装饰线，无渐变 */
[data-testid="stAppViewContainer"] h1,
[data-testid="stAppViewContainer"] h2,
[data-testid="stAppViewContainer"] h3,
[data-testid="stAppViewContainer"] h4 {
    color: var(--primary-dark) !important;
    font-family: var(--font-stack);
    border-left: 4px solid var(--accent);
    padding-left: 12px;
    line-height: 1.4;
    font-weight: 600;
}
[data-testid="stAppViewContainer"] h1, [data-testid="stTitle"] {
    font-size: 30px !important;
    margin: 0 0 8px 0;
}
[data-testid="stAppViewContainer"] h2, [data-testid="stSubheader"] {
    font-size: 24px !important;
    margin: 8px 0 14px 0;
}
[data-testid="stAppViewContainer"] h3 { font-size: 19px !important; }
[data-testid="stAppViewContainer"] h4 { font-size: 17px !important; }
[data-testid="stCaptionContainer"], [data-testid="stAppViewContainer"] p {
    color: var(--text-muted) !important;
    line-height: 1.65;
}
[data-testid="stAppViewContainer"] strong, [data-testid="stAppViewContainer"] b {
    color: var(--text-main);
}

/* 卡片通用：白底、暖灰边框、12px 圆角、轻阴影 */
[data-testid="stMetric"],
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"],
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: var(--bg-main) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    box-shadow: 0 2px 6px rgba(31, 58, 61, 0.04) !important;
}

/* 指标卡 */
[data-testid="stMetric"] { padding: 16px 18px; }
[data-testid="stMetricLabel"] { color: var(--text-muted) !important; font-size: 0.88rem !important; }
[data-testid="stMetricValue"] { color: var(--primary-dark) !important; font-size: 1.6rem !important; font-weight: 600 !important; }

/* 标签页：未选中灰色，选中深青文字 + 金色下划线 */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background-color: transparent !important;
    border-bottom: 1px solid var(--border);
    gap: 18px;
    padding: 0 0 2px 0;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background: transparent !important;
    border-radius: 0 !important;
    padding: 10px 6px !important;
    color: var(--text-muted) !important;
    font-weight: 500;
    font-size: 0.96rem;
}
[data-testid="stTabs"] [data-baseweb="tab"]:hover { color: var(--primary-dark) !important; }
[data-testid="stTabs"] [aria-selected="true"] {
    color: var(--primary-dark) !important;
    font-weight: 600 !important;
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    background-color: var(--accent) !important;
    height: 3px !important;
    border-radius: 2px 2px 0 0;
}
[data-testid="stTabs"] [data-baseweb="tab-border"] { border-color: var(--border) !important; }

/* 输入框、下拉框、单选框与滑块（主内容区） */
[data-testid="stTextInput"] input,
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {
    background-color: var(--bg-main) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text-main) !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div:focus-within {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 1px var(--primary) !important;
}
[data-testid="stRadio"] [role="radiogroup"] { gap: 16px; }
[data-testid="stRadio"] [role="radio"] { color: var(--text-main); }
[data-testid="stRadio"] [aria-checked="true"] { color: var(--primary-dark) !important; font-weight: 600; }
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] {
    border-color: var(--primary) !important;
    background-color: var(--bg-main) !important;
}

/* 主按钮：深青底白字、8px 圆角，悬停变深 */
[data-testid="stBaseButton-primary"],
[data-testid="stDownloadButton"] button,
.stButton button[kind="primary"] {
    background-color: var(--primary) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--primary) !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    box-shadow: none !important;
}
[data-testid="stBaseButton-primary"]:hover,
[data-testid="stDownloadButton"] button:hover,
.stButton button[kind="primary"]:hover {
    background-color: var(--primary-hover) !important;
    border-color: var(--primary-hover) !important;
    color: #FFFFFF !important;
}

/* 提示框：浅色背景 + 较深文字，避免深色块与高对比 */
[data-testid="stAlert"] {
    border-radius: 8px !important;
    border-left-width: 4px !important;
    box-shadow: none !important;
    color: var(--text-main) !important;
}
[data-testid="stAlert"][data-baseweb="notification"][kind="info"] {
    background-color: #F2F5F4 !important;
    border-left-color: var(--primary) !important;
}
[data-testid="stAlert"][data-baseweb="notification"][kind="success"] {
    background-color: #EEF3EF !important;
    border-left-color: var(--success) !important;
}
[data-testid="stAlert"][data-baseweb="notification"][kind="warning"] {
    background-color: #FAF4E8 !important;
    border-left-color: var(--warning) !important;
}
[data-testid="stAlert"][data-baseweb="notification"][kind="error"] {
    background-color: #F8EFEF !important;
    border-left-color: var(--error) !important;
}

/* 表格：深青表头 + 白/暖灰交替行 + 暖灰边框 */
[data-testid="stDataFrame"] { padding: 4px; }
[data-testid="stDataFrame"] .tui-grid-header-cell,
[data-testid="stDataFrame"] .tui-grid-header,
[data-testid="stTable"] thead th,
table th {
    background-color: var(--primary-dark) !important;
    color: #FFFFFF !important;
    border-color: var(--border) !important;
    font-weight: 500 !important;
}
[data-testid="stDataFrame"] .tui-grid-cell,
[data-testid="stTable"] tbody td,
table td {
    background-color: #FFFFFF !important;
    color: var(--text-main) !important;
    border-color: var(--border) !important;
}
[data-testid="stDataFrame"] .tui-grid-row:nth-child(even) .tui-grid-cell,
[data-testid="stTable"] tbody tr:nth-child(even) td,
table tbody tr:nth-child(even) td {
    background-color: var(--row-alt) !important;
}

/* 侧边栏：#1F3A3D 纯色，浅色文字，选中项以金色标识 */
section[data-testid="stSidebar"] {
    background-color: var(--bg-sidebar) !important;
    border-right: 1px solid #2E4E51;
    color: #F2F0EA;
    font-family: var(--font-stack);
}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
section[data-testid="stSidebar"] span {
    color: #E6ECEA !important;
}
section[data-testid="stSidebar"] [data-testid="stHeader"] { background-color: var(--bg-sidebar) !important; }
section[data-testid="stSidebar"] hr { border-color: rgba(201, 168, 106, 0.35); }
section[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: #29484B !important;
    border: 1px solid #436466 !important;
    border-radius: 8px !important;
    color: #FFFFFF !important;
}
section[data-testid="stSidebar"] [data-baseweb="select"] input { color: #FFFFFF !important; }
section[data-testid="stSidebar"] [data-baseweb="select"] svg { fill: #E6ECEA; }
section[data-testid="stSidebar"] [data-baseweb="tag"] {
    background-color: rgba(201, 168, 106, 0.22) !important;
    border: 1px solid var(--accent) !important;
}
section[data-testid="stSidebar"] [data-baseweb="tag"] span,
section[data-testid="stSidebar"] [data-baseweb="tag"] svg {
    color: var(--accent) !important;
    fill: var(--accent) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] [aria-checked="true"],
section[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"] {
    color: var(--accent) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] [aria-checked="true"] [role="radio"] div {
    border-color: var(--accent) !important;
    background-color: var(--accent) !important;
}
section[data-testid="stSidebar"] [data-testid="stAlert"] {
    background-color: rgba(255, 255, 255, 0.08) !important;
    border-color: rgba(201, 168, 106, 0.45) !important;
    color: #F2F0EA !important;
}

/* 下拉菜单与悬浮卡片固定浅色 */
[data-baseweb="popover"], [data-baseweb="menu"] {
    background-color: var(--bg-main) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-main) !important;
}
[data-baseweb="option"] { color: var(--text-main) !important; }
[data-baseweb="option"][aria-selected="true"] {
    background-color: #F2F5F4 !important;
    color: var(--primary-dark) !important;
}

/* 深色模式下固定浅色主题，避免样式不稳定 */
[data-theme="dark"] {
    --background-color: #F7F5F0;
    --secondary-background-color: #FFFFFF;
    --text-color: #222222;
}
[data-theme="dark"] [data-testid="stAppViewContainer"],
[data-theme="dark"] .block-container,
[data-theme="dark"] [data-testid="stMetric"],
[data-theme="dark"] [data-testid="stPlotlyChart"],
[data-theme="dark"] [data-testid="stDataFrame"] {
    background-color: var(--bg-main) !important;
    color: var(--text-main) !important;
}

/* 模块间距 */
[data-testid="stVerticalBlock"] > div { margin-bottom: 6px; }
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] { margin-top: 8px; margin-bottom: 12px; }
hr[data-testid="stDivider"] { border-color: var(--border); }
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


@st.cache_data(show_spinner=False)
def cached_spot_coords() -> dict[tuple[str, str], tuple[float, float]]:
    """加载原始节点表中的景点经纬度（GCJ-02），用于行程距离估算（仅展示层使用）。"""
    nodes_path = PROJECT_ROOT / "data" / "raw_data" / "01_Full Network" / "Nodes_Full_Network.csv"
    if not nodes_path.exists():
        return {}
    nodes = pd.read_csv(nodes_path, usecols=["Name_ZH", "City_ZH", "Latitude_GCJ02", "Longitude_GCJ02"])
    nodes = nodes.dropna(subset=["Name_ZH", "City_ZH", "Latitude_GCJ02", "Longitude_GCJ02"])
    # 同城同名景点取首条坐标（展示层估算用）
    nodes = nodes.drop_duplicates(subset=["City_ZH", "Name_ZH"], keep="first")
    coords: dict[tuple[str, str], tuple[float, float]] = {}
    for row in nodes.itertuples(index=False):
        coords[(str(row.City_ZH), str(row.Name_ZH))] = (float(row.Latitude_GCJ02), float(row.Longitude_GCJ02))
    return coords


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """使用经纬度计算两点直线距离（公里），仅用于展示估算。"""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def estimate_leg(city: str, spot_a: str, spot_b: str, coords: dict[tuple[str, str], tuple[float, float]]) -> dict:
    """估算相邻景点之间的直线距离与通行时间（展示层）。"""
    a = coords.get((str(city), str(spot_a)))
    b = coords.get((str(city), str(spot_b)))
    if not a or not b:
        return {"distance_km": None, "minutes": None, "mode": "未知", "text": f"{spot_a} → {spot_b}：暂无坐标，无法估算距离与时间"}
    dist = haversine_km(a[0], a[1], b[0], b[1])
    if dist <= 1.5:
        mode = "步行"
        speed = 4.5
    else:
        mode = "市区通行"
        speed = 12.0
    minutes = int(round(dist / speed * 60))
    minutes = max(1, minutes)
    return {
        "distance_km": round(dist, 1),
        "minutes": minutes,
        "mode": mode,
        "text": f"{spot_a} → {spot_b}：直线约 {dist:.1f} km，{mode}约 {minutes} 分钟",
    }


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
        "centrality": "枢纽程度",
    })


# ---------------------------------------------------------------------------
# 页面标题与数据加载
# ---------------------------------------------------------------------------
st.title("🧭 游客流动网络分析平台")
st.caption(
    "基于北大游客流动网络数据集（China tourist mobility networks），"
    "分析同城景点之间的游客转移关系、景点热度与节点中心性。"
)

try:
    city_options = cached_city_options()
except DataLoadError as exc:
    st.error(str(exc))
    st.stop()

# ---------------------------------------------------------------------------
# 一键体验状态与页签索引（用 session_state 保存，避免复制渲染逻辑）
# ---------------------------------------------------------------------------
TAB_LABELS = [
    "📋 数据概览",
    "🕸️ 游客流动网络图",
    "🔥 景点热度排名",
    "📐 节点中心性分析",
    "🧳 自动出行计划",
]
ITINERARY_TAB_INDEX = 4
TABS_WIDGET_KEY = "main_tabs"

# 三项筛选值、页签索引、行程天数均在 session_state 中初始化
for _key, _default in [
    ("filter_cities", []),
    ("filter_season", ALL_VALUE),
    ("filter_partner_type", ALL_VALUE),
    ("active_tab_index", 0),
    ("itinerary_day_option", "one_day"),
]:
    if _key not in st.session_state:
        st.session_state[_key] = _default

# ---------------------------------------------------------------------------
# 侧边栏筛选组件
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("筛选条件")
    if st.button("一键体验：成都一日游", key="demo_chengdu_day", use_container_width=True):
        st.session_state["filter_cities"] = ["成都市"]
        st.session_state["filter_season"] = ALL_VALUE
        st.session_state["filter_partner_type"] = ALL_VALUE
        st.session_state["active_tab_index"] = ITINERARY_TAB_INDEX
        st.session_state[TABS_WIDGET_KEY] = TAB_LABELS[ITINERARY_TAB_INDEX]
        st.session_state["itinerary_day_option"] = "one_day"
        st.rerun()
    st.caption("示例数据为 2011—2021 年历史偏好，仅用于快速了解功能。")

    selected_cities = st.multiselect(
        "城市（可多选）",
        options=city_options,
        key="filter_cities",
        help="不选择表示全部城市；支持输入关键词搜索。",
    )
    st.caption("说明：城市筛选决定分析范围；行程生成功能建议选择 1 个城市。")
    st.caption(f"共 {len(city_options)} 个城市可选，不选表示全部城市。")

    season = st.selectbox(
        "季节",
        options=SEASON_OPTIONS,
        key="filter_season",
        format_func=lambda value: f"{value}（{SEASON_LABELS.get(value, value)}）",
        help="按出发季节筛选游客流动数据；all 表示使用完整网络数据。",
    )
    st.caption("说明：季节反映出行时间维度，不同季节热门景点和流动路径可能不同。")

    partner_type = st.selectbox(
        "同行类型",
        options=PARTNER_OPTIONS,
        key="filter_partner_type",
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
st.markdown(
    f"**当前筛选：** 城市：{city_text} ｜ 季节：{SEASON_LABELS.get(season, season)} ｜ "
    f"同行类型：{PARTNER_LABELS.get(partner_type, partner_type)}"
)

# 预先计算分析结果（各 Tab 共用，避免重复计算）
heat_df = compute_spot_heat(df)
centrality_df = compute_degree_centrality(df)

# ---------------------------------------------------------------------------
# Tab 布局
# ---------------------------------------------------------------------------
_tab_idx = int(st.session_state.get("active_tab_index", 0))
_tab_idx = max(0, min(_tab_idx, len(TAB_LABELS) - 1))
tab_overview, tab_network, tab_heat, tab_centrality, tab_itinerary = st.tabs(
    TAB_LABELS,
    default=TAB_LABELS[_tab_idx],
    key=TABS_WIDGET_KEY,
)
# 用户手动切换页签后同步索引
_active_label = st.session_state.get(TABS_WIDGET_KEY)
if _active_label in TAB_LABELS:
    st.session_state["active_tab_index"] = TAB_LABELS.index(_active_label)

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
        c1, c2, c3 = st.columns(3)
        min_weight = int(df["weight"].min()) if not df.empty else 1
        max_weight = int(df["weight"].max()) if not df.empty else 1
        # Streamlit 滑块要求 max_value > min_value；当筛选后所有边权重相同时需留出区间
        max_weight = max(min_weight + 1, max_weight)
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
            st.caption("节点大小表示景点热度，深青色为普通节点、金色为高热度节点；悬浮连线中点可查看方向与权重。")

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
    st.subheader("节点中心性分析（枢纽程度 / 中转作用）")
    st.caption(
        "基于 networkx 构建有向图：枢纽程度反映连接广度，中转作用反映“桥梁/中转”作用。"
        "行程推荐会同时参考热度与中转作用。"
    )

    metric_type = st.radio("选择中心性指标", options=["degree", "betweenness"], horizontal=True,
                           format_func=lambda x: "枢纽程度（连接广度）" if x == "degree" else "中转作用（桥梁枢纽）",
                           help="枢纽程度看连接数量；中转作用看是否处于游客流动路径的关键中转位置。")
    st.caption("说明：枢纽程度高=连接景点多；中转作用高=更像“必经枢纽”。")

    if metric_type == "degree":
        if centrality_df.empty:
            st.warning("当前筛选条件下没有可计算中心性的节点，请调整筛选条件。")
        else:
            st.markdown("#### 枢纽程度排名表")
            st.caption("枢纽程度：和这个景点直接相连的其他景点有多少个。")
            st.caption(f"共 {len(centrality_df):,} 个节点，最多展示前 200 条。")
            st.dataframe(
                centrality_table(centrality_df),
                width="stretch",
                hide_index=True,
                height=420,
                column_config={
                    "排名": st.column_config.NumberColumn(width="small"),
                    "度数（入度+出度）": st.column_config.NumberColumn(format="%d"),
                    "枢纽程度": st.column_config.NumberColumn(format="%.4f"),
                },
            )
            centrality_fig = build_centrality_bar_figure(centrality_df, top_n=DEFAULT_TOP_N)
            if centrality_fig is not None:
                st.plotly_chart(centrality_fig, width="stretch")
    else:
        bet_df = compute_betweenness_centrality(df)
        if bet_df.empty:
            st.warning("当前筛选条件下没有可计算中转作用的节点，请调整筛选条件。")
        else:
            st.markdown("#### 中转作用排名表")
            st.caption("中转作用：很多游客的行程要经过这个景点去别的地方，相当于中转站。")
            st.caption(f"共 {len(bet_df):,} 个节点，最多展示前 200 条。")
            bet_show = bet_df.head(200).rename(columns={"rank": "排名", "spot": "景点", "city": "城市", "betweenness": "中转作用"})
            st.dataframe(
                bet_show,
                width="stretch",
                hide_index=True,
                height=420,
                column_config={
                    "排名": st.column_config.NumberColumn(width="small"),
                    "中转作用": st.column_config.NumberColumn(format="%.4f"),
                },
            )
            bet_fig = build_betweenness_bar_figure(bet_df, top_n=DEFAULT_TOP_N)
            if bet_fig is not None:
                st.plotly_chart(bet_fig, width="stretch")


# ======================== Tab5：自动出行计划 =========================
with tab_itinerary:
    st.subheader("自动出行计划")
    st.caption(
        "基于当前筛选后的游客流动子网络，综合景点热度与中转作用挑选高价值节点，"
        "并沿历史流动边（优先高流量路径）拼接游览顺序。"
    )
    st.info(
        "说明：本行程基于历史游客流动网络生成，仅反映游客偏好路径，"
        "不包含地理位置、开放时间、门票信息。"
    )

    st.caption("🧳 行程设置")
    day_option = st.radio(
        "选择行程天数",
        options=["one_day", "two_day"],
        key="itinerary_day_option",
        format_func=lambda x: "一日游（最多 4 个景点）" if x == "one_day" else "两日游（最多 6 个景点）",
        horizontal=True,
        help="一日游适合快速打卡核心景点；两日游会在更大范围内串联高价值景点。",
    )
    st.caption("说明：系统会综合景点热度与中转作用选点，并沿历史高流量路径安排顺序。")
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
            coords = cached_spot_coords()
            st.caption("距离为直线距离，时间为按均速估算，未接入实时路况与开放时间。")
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

                # 相邻景点间的直线距离与通行时间（展示层估算）
                spot_names = day_df["spot"].astype(str).tolist()
                spot_city = str(day_df["city"].iloc[0]) if not day_df.empty else str(itinerary_city or "")
                for i in range(len(spot_names) - 1):
                    leg = estimate_leg(spot_city, spot_names[i], spot_names[i + 1], coords)
                    st.caption(f"↳ {leg['text']}")

                show_df = day_df[["order", "spot", "city", "reason", "heat", "betweenness"]].rename(columns={
                    "order": "游览顺序",
                    "spot": "景点",
                    "city": "城市",
                    "reason": "推荐理由",
                    "heat": "景点热度",
                    "betweenness": "中转作用",
                })
                st.dataframe(
                    show_df,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "游览顺序": st.column_config.NumberColumn(width="small"),
                        "景点热度": st.column_config.NumberColumn(format="%d"),
                        "中转作用": st.column_config.NumberColumn(format="%.4f"),
                    },
                )

            st.caption(
                "推荐理由说明：“高热度”表示该景点在当前筛选网络中的流入/流出总量位居前列；"
                "“网络枢纽”表示该景点中转作用较高，在游客流动路径中承担连接作用。"
            )

            # 路线可视化
            st.markdown("#### 路线网络可视化")
            route_spots = spots_plan["spot"].astype(str).tolist()
            route_fig = build_route_network_figure(itinerary_df, route_spots, title=f"{itinerary_city} 行程路线网络图")
            if route_fig is None:
                st.info("当前数据不足，无法绘制路线网络图。")
            else:
                st.plotly_chart(route_fig, width="stretch")
                st.caption("金色高亮为推荐路线及顺序，深青色为同城背景网络节点。")

            # 导出行程 CSV（含相邻景点直线距离与估算通行时间）
            coords_export = cached_spot_coords()
            export_rows = []
            for day_no in sorted(spots_plan["day"].unique()):
                day_df = spots_plan[spots_plan["day"] == day_no].copy().reset_index(drop=True)
                for idx, row in day_df.iterrows():
                    rec = row.to_dict()
                    if idx == 0:
                        rec["distance_km"] = ""
                        rec["travel_minutes"] = ""
                        rec["travel_note"] = "起点"
                    else:
                        prev = day_df.iloc[idx - 1]
                        leg = estimate_leg(str(row.get("city", "")), str(prev["spot"]), str(row["spot"]), coords_export)
                        rec["distance_km"] = "" if leg["distance_km"] is None else leg["distance_km"]
                        rec["travel_minutes"] = "" if leg["minutes"] is None else leg["minutes"]
                        rec["travel_note"] = leg["text"]
                    export_rows.append(rec)
            export_source = pd.DataFrame(export_rows)
            export_df = export_source.rename(columns={
                "day": "天数",
                "order": "游览顺序",
                "spot": "景点",
                "city": "城市",
                "reason": "推荐理由",
                "heat": "景点热度",
                "betweenness": "中介中心性",
                "from_prev_weight": "与上一站流动权重",
                "distance_km": "直线距离 km",
                "travel_minutes": "估算分钟",
                "travel_note": "距离/时间说明",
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
st.divider()
st.caption(
    "数据来源：Zheng, Y., Wang, J., Zhang, Y. et al. "
    "A dataset of tourist mobility networks across China derived from online travel blogs. "
    "Sci Data 13, 443 (2026). 数据托管于 Figshare，CC BY 4.0 协议。"
)
