"""
ARCHI.LOG 시각화  [12강 데이터시각화 — Matplotlib, WordCloud]
모든 함수는 matplotlib Figure 를 돌려준다 → Streamlit(st.pyplot)과 터미널(plt.show) 양쪽에서 사용.
"""

import os

import matplotlib
matplotlib.use("Agg")                      # 화면 없이도 그림을 만들 수 있게
import matplotlib.pyplot as plt
from matplotlib import font_manager

from archilog_core import VIEW_NAMES, to_percent

# 디자인 색 (app.py 에서 카드 색에 맞춰 바꿔 씀)
IVORY = "#FFFDF8"   # 카드 바탕색과 같게
INK = "#2B2D28"
SUB = "#585B52"
LINE = "#D5D1C8"

# 관점별 색 — 색약 시뮬레이션 검증을 통과한 6색. 관점과 색은 항상 고정(순위에 따라 바뀌지 않음)
VIEW_COLORS = {
    "형태": "#2F6CA8",
    "빛": "#DBA21C",
    "재료": "#C0532F",
    "동선": "#1F8460",
    "맥락": "#7559C2",
    "감정": "#DB6E98",
}


# ------------------------------------------------------------------
# 한글 글꼴 설정 (Windows: 맑은 고딕 / Mac: AppleGothic / 기타: 나눔고딕 등)
# ------------------------------------------------------------------
KOREAN_FONTS = ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR",
                "WenQuanYi Zen Hei"]


def setup_korean_font():
    installed = {f.name: f.fname for f in font_manager.fontManager.ttflist}
    for name in KOREAN_FONTS:
        if name in installed:
            plt.rcParams["font.family"] = name
            plt.rcParams["axes.unicode_minus"] = False
            return installed[name]          # WordCloud 에 넘길 글꼴 파일 경로
    return None


FONT_PATH = setup_korean_font()


def _style(ax):
    ax.set_facecolor(IVORY)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(LINE)
    ax.tick_params(colors=SUB, length=0)


# ------------------------------------------------------------------
# 1) 한 건물의 시선 분포 — 100% 가로 막대 한 줄
# ------------------------------------------------------------------
def view_strip(counts, title="", size=(9, 1.2)):
    percents = to_percent(counts)
    fig, ax = plt.subplots(figsize=size, facecolor=IVORY)
    _style(ax)
    left = 0
    for name in VIEW_NAMES:
        p = percents[name]
        if p == 0:
            continue
        ax.barh(0, p, left=left, color=VIEW_COLORS[name], height=0.55,
                edgecolor=IVORY, linewidth=2)
        if p >= 10:   # 공간이 있을 때만 직접 라벨
            ax.text(left + p / 2, 0, f"{name} {p:.0f}%", ha="center", va="center",
                    color=INK if name in ("빛", "감정") else "white", fontsize=11)
        left += p
    ax.set_xlim(0, 100)
    ax.set_yticks([])
    ax.set_xticks([0, 50, 100])
    ax.set_xticklabels(["0", "50%", "100%"])
    if title:
        ax.set_title(title, loc="left", color=INK, fontsize=11, pad=8)
    fig.tight_layout(pad=0.3)   # 그래프가 카드 폭을 꽉 채우도록 바깥 여백을 줄임
    return fig


# ------------------------------------------------------------------
# 2) 관점별 개수 막대그래프 (전체 / 개인)
# ------------------------------------------------------------------
def view_bars(counts, title="", highlight=None, size=(7, 3.4)):
    fig, ax = plt.subplots(figsize=size, facecolor=IVORY)
    _style(ax)
    values = [counts[n] for n in VIEW_NAMES]
    colors = []
    for n in VIEW_NAMES:
        if highlight is None or n == highlight:
            colors.append(VIEW_COLORS[n])
        else:
            colors.append(LINE)          # 강조 관점 외에는 흐리게
    bars = ax.bar(VIEW_NAMES, values, color=colors, width=0.55)
    top = max(values) if max(values) > 0 else 1
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + top * 0.03, str(v),
                ha="center", va="bottom", color=INK, fontsize=12)
    ax.set_ylim(0, top * 1.2)
    ax.set_yticks([])
    ax.tick_params(axis="x", labelsize=13, labelcolor=INK)
    if title:
        ax.set_title(title, loc="left", color=INK, fontsize=12, pad=10)
    fig.tight_layout(pad=0.3)   # 그래프가 카드 폭을 꽉 채우도록 바깥 여백을 줄임
    return fig


# ------------------------------------------------------------------
# 3) 단어 구름 — WordCloud 가 없거나 한글 글꼴이 없으면 상위 단어 막대로 대체
# ------------------------------------------------------------------
def word_cloud(freq, title=""):
    if not freq:
        return None
    try:
        from wordcloud import WordCloud
        if FONT_PATH is None:
            raise ImportError("한글 글꼴 없음")
        wc = WordCloud(font_path=FONT_PATH, width=900, height=420,
                       background_color=IVORY, prefer_horizontal=1.0,
                       color_func=lambda *a, **k: INK, margin=8)
        wc.generate_from_frequencies(freq)
        fig, ax = plt.subplots(figsize=(9, 4.2), facecolor=IVORY)
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
    except ImportError:
        items = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]
        words = [w for w, _ in items][::-1]
        counts = [c for _, c in items][::-1]
        fig, ax = plt.subplots(figsize=(7, 4), facecolor=IVORY)
        _style(ax)
        ax.barh(words, counts, color=INK, height=0.5)
        ax.set_xticks([])
    if title:
        ax.set_title(title, loc="left", color=INK, fontsize=12)
    fig.tight_layout(pad=0.3)   # 그래프가 카드 폭을 꽉 채우도록 바깥 여백을 줄임
    return fig


def save_figure(fig, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fig.savefig(path, dpi=150, facecolor=IVORY, bbox_inches="tight")
    plt.close(fig)
