"""
项目统一配置模块。

说明：
- 所有路径均基于项目根目录动态计算，不写死绝对路径，方便整体迁移。
- 所有可选值（城市除外，城市从数据中动态读取）集中在此处维护。
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# 路径配置（全部使用相对项目根目录的相对路径）
# ---------------------------------------------------------------------------
# 项目根目录：src 目录的上一级
BASE_DIR = Path(__file__).resolve().parents[1]
# 数据目录
DATA_DIR = BASE_DIR / "data"
# 原始数据目录（解压后的数据集放在这里）
RAW_DATA_DIR = DATA_DIR / "raw_data"
# 预处理后生成的分析表
FLOW_DATA_PATH = DATA_DIR / "tourism_flow.csv"

# ---------------------------------------------------------------------------
# 数据字段常量（预处理后统一字段）
# ---------------------------------------------------------------------------
COL_START_SPOT = "start_spot"      # 起点景点名称
COL_END_SPOT = "end_spot"          # 终点景点名称
COL_WEIGHT = "weight"              # 流动权重（人次）
COL_CITY = "city"                  # 所属城市（同城流动，起点终点城市一致）
COL_SEASON = "season"              # 季节：all / spring / summer / autumn / winter
COL_PARTNER = "partner_type"       # 同行类型：all / alone / family / friend

# 最终分析表的标准列顺序
FLOW_COLUMNS = [
    COL_START_SPOT,
    COL_END_SPOT,
    COL_WEIGHT,
    COL_CITY,
    COL_SEASON,
    COL_PARTNER,
]

# ---------------------------------------------------------------------------
# 可选值列表
# ---------------------------------------------------------------------------
ALL_VALUE = "all"  # “全部”统一用 all 表示，与预处理数据中的填充值保持一致

# 季节可选值（all 表示完整网络 / 不区分季节）
SEASON_OPTIONS = [ALL_VALUE, "spring", "summer", "autumn", "winter"]

# 季节中文名称映射，用于图表展示
SEASON_LABELS = {
    ALL_VALUE: "全部季节",
    "spring": "春季",
    "summer": "夏季",
    "autumn": "秋季",
    "winter": "冬季",
}

# 同行类型可选值（all 表示完整网络 / 不区分同行类型）
PARTNER_OPTIONS = [ALL_VALUE, "alone", "family", "friend"]

# 同行类型中文名称映射，用于图表展示
PARTNER_LABELS = {
    ALL_VALUE: "全部同行类型",
    "alone": "独自出行",
    "family": "家庭出游",
    "friend": "朋友出游",
}

# ---------------------------------------------------------------------------
# 可视化与计算参数
# ---------------------------------------------------------------------------
# 网络图默认展示的节点数量（按景点热度取前 N 个）
DEFAULT_NETWORK_NODES = 40
# 热度榜 / 中心性榜默认展示条数
DEFAULT_TOP_N = 20
# 网络图布局随机种子，保证每次布局稳定可复现
NETWORK_LAYOUT_SEED = 42
# 图表统一字体（英文/数字优先 Inter，中文优先思源黑体 / Microsoft YaHei）
CHINESE_FONT_FAMILY = (
    "Inter, Source Han Sans SC, Noto Sans CJK SC, 思源黑体, "
    "Microsoft YaHei, PingFang SC, sans-serif"
)

# ---------------------------------------------------------------------------
# 页面与图表统一配色（低饱和深青 + 暖灰 + 少量金色，学术风格）
# ---------------------------------------------------------------------------
TITLE_COLOR = "#1F3A3D"       # 标题与深色强调
PRIMARY_COLOR = "#2F5D62"     # 主色：低饱和深青
ACCENT_COLOR = "#C9A86A"      # 强调色：暖金
NODE_COLOR = "#2F5D62"        # 网络图普通节点
HIGH_HEAT_NODE_COLOR = "#C9A86A"  # 网络图高热度节点
EDGE_COLOR = "#8A9A9B"        # 网络图连线颜色
TEXT_COLOR = "#666666"        # 坐标轴及次要文字
GRID_COLOR = "#E5E1D8"        # 网格线与边框
BACKGROUND_COLOR = "#FFFFFF"  # 图表背景

# 热度图配色（低饱和连续色：深青 → 暖金）
HEAT_COLORSCALE = [
    [0.0, "#2F5D62"],
    [0.45, "#6E8E8C"],
    [0.75, "#A6B7A8"],
    [1.0, "#C9A86A"],
]
# 度中心性配色（低饱和青灰系）
DEGREE_COLORSCALE = [[0.0, "#E2EAE9"], [0.55, "#8FAAA8"], [1.0, "#2F5D62"]]
# 中介中心性配色（低饱和暖金系）
BETWEENNESS_COLORSCALE = [[0.0, "#F1EDE2"], [0.55, "#DAC8A0"], [1.0, "#C9A86A"]]
