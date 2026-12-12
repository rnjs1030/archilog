"""
ARCHI.LOG — 같은 건물, 다른 시선
실행:  py -m streamlit run app.py

이 파일은 '화면'만 담당한다 (Streamlit).
저장·검색·분석 같은 핵심 로직은 모두 archilog_core.py 의 함수를 불러서 사용한다.

디자인 콘셉트: 모던 모노크롬 건축 매거진
- 흰 바탕, 검정 글자, 흑백 건축 사진, 크게 둥근 모서리
- 첫 화면: 큰 사진 위 흰 제목(히어로) → 소개와 숫자 → 6가지 관점 띠 → 아카이브 카드 → 이용 방법
- 왼쪽: 번호가 붙은 휴대폰형 메뉴
- 사진은 평소 흑백, 마우스를 올리면 원래 색으로
"""

import base64
import html
import io

import matplotlib.pyplot as plt
import streamlit as st
from PIL import Image, ImageOps

import archilog_core as core
import archilog_charts as charts

st.set_page_config(page_title="ARCHI.LOG", page_icon="▦", layout="wide",
                   initial_sidebar_state="auto")   # 컴퓨터: 메뉴 펼침 / 휴대폰: 접힘

# ------------------------------------------------------------------
# ★ 메뉴 맨 아래에 표시할 내 정보 — 이 한 줄만 바꾸면 됩니다
# ------------------------------------------------------------------
STUDENT_LABEL = "20221733  김대권"

# ------------------------------------------------------------------
# 디자인 토큰
# ------------------------------------------------------------------
BG = "#F4F4F2"      # 바깥 바탕
WHITE = "#FFFFFF"   # 카드
INK = "#111111"     # 본문 (흰 바탕 대비 18:1)
SUB = "#5F5F5F"     # 보조 글자 (흰 바탕 대비 6.4:1)
LINE = "#E4E4E1"    # 구분선
SOFT = "#EDEDEA"    # 옅은 회색 면

charts.IVORY = WHITE   # 그래프 바탕을 카드와 같게
charts.INK = INK
charts.SUB = SUB
charts.LINE = LINE

# 사진이 없을 때 쓰는 흑백 건축 패턴 (입면 격자 · 수직 루버 · 수평 슬래브 · 사선 · 콘크리트)
PATTERNS = [
    "repeating-linear-gradient(90deg, rgba(255,255,255,.16) 0 2px, transparent 2px 30px),"
    "repeating-linear-gradient(0deg, rgba(255,255,255,.16) 0 2px, transparent 2px 36px),"
    "linear-gradient(160deg, #2E2E2E, #9C9C9C)",
    "repeating-linear-gradient(90deg, rgba(0,0,0,.28) 0 7px, transparent 7px 24px),"
    "linear-gradient(180deg, #C9C9C9, #575757)",
    "repeating-linear-gradient(0deg, rgba(255,255,255,.22) 0 4px, transparent 4px 30px),"
    "linear-gradient(120deg, #262626, #7E7E7E)",
    "repeating-linear-gradient(62deg, rgba(255,255,255,.14) 0 2px, transparent 2px 34px),"
    "linear-gradient(200deg, #D2D2D2, #474747)",
    "radial-gradient(circle at 28% 22%, rgba(255,255,255,.35), transparent 55%),"
    "linear-gradient(180deg, #8C8C88, #3A3A38)",
]

ICONS = {"형태": "◆", "빛": "☀", "재료": "▦", "동선": "➜", "맥락": "⌖", "감정": "♡"}


def build_css():
    pill_rules = []
    for i, view in enumerate(core.VIEW_NAMES, start=1):
        color = charts.VIEW_COLORS[view]
        sel = f'[class*="st-key-viewpick"] [role="radiogroup"] > button:nth-of-type({i})'
        pill_rules.append(
            f'{sel}::before{{content:"";display:inline-block;width:9px;height:9px;'
            f'border-radius:50%;background:{color};margin-right:7px;}}'
            f'{sel}[aria-checked="true"]{{background:{INK};color:#fff;border-color:{INK};}}'
            f'{sel}[aria-checked="true"] p{{color:#fff;}}')

    css = """
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Cormorant+Garamond:ital,wght@1,500&display=swap');
:root { --sans:'Pretendard', 'Noto Sans KR', 'Malgun Gothic', sans-serif; --mono:'IBM Plex Mono', Consolas, monospace; }

.stApp { background:@BG@; color:@INK@; }
html, body, .stMarkdown, p, label, input, textarea, button, h1, h2, h3, h4 { font-family:var(--sans) !important; }
header[data-testid="stHeader"] { background:transparent; }
[data-testid="InputInstructions"] { display:none; }
[data-testid="stMainBlockContainer"] { max-width:1200px; padding:84px 40px 80px 40px; }
p, li { font-size:16px; }

/* ===== 글자 ===== */
h1, h2, h3, h4 { color:@INK@ !important; font-weight:700 !important; letter-spacing:-0.02em; }
.h-xl { font-size:clamp(40px, 5vw, 64px); font-weight:800; line-height:1.06; letter-spacing:-0.035em; color:#fff; margin:0; }
.h-l { font-size:40px; font-weight:800; line-height:1.12; letter-spacing:-0.03em; color:@INK@; margin:0; }
.h-m { font-size:22px; font-weight:700; letter-spacing:-0.02em; color:@INK@; margin:0; }
.lead { font-size:16px; line-height:1.75; color:@SUB@; }
.lead-w { font-size:17px; line-height:1.7; color:rgba(255,255,255,.86); max-width:560px; margin-top:14px; }
.meta { font-size:14px; color:@SUB@; }
.mono { font-family:var(--mono); font-size:12.5px; color:@SUB@; letter-spacing:.03em; }
.body { font-size:17px; line-height:1.95; white-space:pre-wrap; color:@INK@; max-width:72ch; }
.stat { font-size:44px; font-weight:800; letter-spacing:-0.03em; line-height:1; color:@INK@; }
.stat small { font-size:26px; }
.gap-s { height:20px; } .gap-m { height:44px; } .gap-l { height:80px; }
.rule { border-top:1px solid @LINE@; margin:28px 0; }

/* ===== 사진 / 패턴 ===== */
.ph { width:100%; border-radius:18px; display:flex; align-items:flex-end; padding:18px;
      color:#fff; font-size:18px; font-weight:700; letter-spacing:-0.01em; }
.stImage img { border-radius:18px; }


/* ===== 히어로: 컨테이너 배경에 사진을 깔고 그 위에 글자·버튼 ===== */
.st-key-hero { border-radius:24px; min-height:460px; padding:56px 56px 48px 56px !important;
  justify-content:flex-end; background-size:cover !important; background-position:center !important; }
.st-key-hero .stButton>button { background:#fff; color:@INK@; border:none; border-radius:999px; padding:0 22px; }
.st-key-hero .stButton>button:hover { background:#E9E9E6; color:@INK@; }

/* ===== 6가지 관점 띠 (로고 줄처럼) ===== */
.views-strip { display:flex; justify-content:space-between; flex-wrap:wrap; gap:14px;
  padding:26px 6px; border-top:1px solid @LINE@; border-bottom:1px solid @LINE@; }
.views-strip div { display:flex; align-items:center; gap:10px; font-weight:700; font-size:16px; color:@INK@; }
.views-strip i { font-style:normal; width:30px; height:30px; border-radius:50%; display:inline-flex;
  align-items:center; justify-content:center; color:#fff; font-size:14px; }
.views-strip span { font-weight:400; font-size:13px; color:@SUB@; }

/* ===== 카드 ===== */
div[class*="st-key-card"], div[class*="st-key-panel"], div[class*="st-key-tile"] {
  background:@WHITE@; border:1px solid @LINE@ !important; border-radius:22px !important; padding:22px !important; }
div[class*="st-key-card"] { transition:transform .2s ease, box-shadow .2s ease; }
div[class*="st-key-card"]:hover { transform:translateY(-4px); box-shadow:0 16px 36px rgba(0,0,0,.09); }
div[class*="st-key-card"] .stButton>button { border:none; background:@SOFT@; }
div[class*="st-key-card"] .stButton>button:hover { background:@INK@; color:#fff; }
@media (prefers-reduced-motion: reduce) { div[class*="st-key-card"] { transition:none; } div[class*="st-key-card"]:hover { transform:none; } }

/* ===== 단계 (How it works) ===== */
.step { display:flex; gap:16px; padding:18px 0; border-bottom:1px solid @LINE@; }
.step > i { font-style:normal; flex:0 0 40px; height:40px; border-radius:50%; background:@INK@; color:#fff;
  display:flex; align-items:center; justify-content:center; font-size:15px; }
.step b { font-size:17px; } .step p { margin:4px 0 0 0; font-size:14.5px; color:@SUB@; line-height:1.65; }
.badge-round { position:absolute; top:22px; right:22px; width:104px; height:104px; border-radius:50%;
  background:rgba(255,255,255,.82); backdrop-filter:blur(6px); display:flex; align-items:center;
  justify-content:center; text-align:center; font-size:13px; font-weight:700; line-height:1.4; color:@INK@; }

/* ===== 관점 배지 · 태그 · 정보 줄 ===== */
.view { display:inline-flex; align-items:center; gap:6px; padding:3px 11px; border-radius:999px;
        font-size:13px; font-weight:500; color:@INK@; background:@SOFT@; vertical-align:middle; }
.view i { width:8px; height:8px; border-radius:50%; display:inline-block; }
.tag { display:inline-block; padding:4px 12px; margin:0 6px 6px 0; border-radius:999px;
       border:1px solid @LINE@; font-size:13px; color:@SUB@; background:#fff; }
.info-row { display:flex; justify-content:space-between; gap:16px; padding:12px 0; border-bottom:1px solid @LINE@; font-size:15px; }
.info-row span:first-child { color:@SUB@; }
.hbar { display:flex; height:14px; border-radius:999px; overflow:hidden; gap:2px; margin:10px 0 8px 0; }
.hbar div { height:100%; }
.notice { background:@SOFT@; border-radius:14px; padding:14px 18px; font-size:14px; line-height:1.75; color:@SUB@; }
.notice b { color:@INK@; }

/* ===== 사진 올리기: 점선 드래그 & 드롭 칸 ===== */
[data-testid="stFileUploaderDropzone"] { display:flex; flex-direction:column; align-items:center; justify-content:center;
  gap:12px; min-height:210px; padding:28px 20px !important; border:2px dashed #A8A8A4 !important; border-radius:16px !important;
  background:#FAFAF8 !important; text-align:center; cursor:pointer; transition:border-color .2s, background .2s; }
[data-testid="stFileUploaderDropzone"]:hover { border-color:@INK@ !important; background:#F2F2EF !important; }
[data-testid="stFileUploaderDropzone"]::before { content:"📷"; font-size:34px; line-height:1; }
[data-testid="stFileUploaderDropzone"] button { order:2; border-radius:10px !important; border:1px solid #BDBDB8 !important;
  background:#FFFFFF !important; min-height:42px; padding:0 18px !important; }
[data-testid="stFileUploaderDropzone"] button p { font-size:0 !important; }
[data-testid="stFileUploaderDropzone"] button p::after { content:"내 컴퓨터에서 찾기"; font-size:15px; font-weight:600; color:@INK@; }
[data-testid="stFileUploaderDropzone"] button [data-testid="stIconMaterial"] { color:@INK@ !important; }
[data-testid="stFileUploaderDropzoneInstructions"] { order:3; }
[data-testid="stFileUploaderDropzoneInstructions"], [data-testid="stFileUploaderDropzoneInstructions"] div { width:100%; }
[data-testid="stFileUploaderDropzoneInstructions"] span { font-size:0 !important; white-space:normal !important; display:block; }
[data-testid="stFileUploaderDropzoneInstructions"] span::before { content:"버튼을 누르거나, 사진을 이곳에 끌어다 놓으세요 (드래그 & 드롭)";
  display:block; font-size:14.5px; color:#2F5FA8; font-weight:500; margin-bottom:6px; white-space:normal; line-height:1.5; }
[data-testid="stFileUploaderDropzoneInstructions"] span::after { content:"JPG · PNG · WEBP  |  여러 장 가능  |  파일 1개당 최대 200MB";
  display:block; font-size:13px; color:@SUB@; white-space:normal; line-height:1.5; }
.upload-note { font-size:13px; color:#C0392B; line-height:1.6; margin-top:8px; }

/* ===== 버튼 · 입력 ===== */
.stButton>button, .stFormSubmitButton>button { border-radius:999px; min-height:44px; padding:0 20px;
  font-weight:600; border:1px solid @INK@; background:transparent; color:@INK@; }
.stButton>button:hover, .stFormSubmitButton>button:hover { background:@INK@; color:#fff; border-color:@INK@; }
.stButton>button[kind^="primary"], .stFormSubmitButton>button[kind^="primary"] { background:@INK@; color:#fff; }
.stButton>button[kind^="primary"]:hover, .stFormSubmitButton>button[kind^="primary"]:hover { background:#333; }
.stButton>button[kind="tertiary"] { border:none; background:transparent; min-height:30px; padding:0; color:@SUB@; }
.stButton>button[kind="tertiary"]:hover { color:@INK@; background:transparent; text-decoration:underline; }
button:focus-visible { outline:3px solid #2f72b8 !important; outline-offset:2px; }
.stTextInput input, .stTextArea textarea { background:#fff; border-radius:12px; font-size:16px; }
div[data-testid="stForm"] { border:none; padding:0; }
[role="radiogroup"] > button[data-variant="pills"] { border-radius:999px; min-height:38px; background:#fff; border-color:@LINE@; }
[role="radiogroup"] > button[data-variant="pills"][aria-checked="true"] { background:@INK@; border-color:@INK@; }
[role="radiogroup"] > button[data-variant="pills"][aria-checked="true"] p { color:#fff; font-weight:600; }

/* ===== 왼쪽 휴대폰형 메뉴 ===== */
section[data-testid="stSidebar"] { background:transparent; border:none; }
section[data-testid="stSidebar"] > div { background:transparent; }
section[data-testid="stSidebar"] > [data-testid="stSidebarContent"] { background:#FFFFFF !important; }
[data-testid="stSidebarResizeHandle"] { display:none; }
[data-testid="stSidebarContent"] { margin:14px; width:calc(100% - 28px) !important; padding:0 !important; height:calc(100vh - 28px); background:#fff;
  border-radius:22px; overflow:hidden auto; box-shadow:0 18px 50px rgba(0,0,0,.12); border:1px solid @LINE@;
  display:flex; flex-direction:column; }
[data-testid="stSidebarHeader"] { background:@INK@; padding:9px 14px 9px 20px !important; margin:0 !important;
  min-height:36px; height:36px; align-items:center; justify-content:space-between; }
[data-testid="stSidebarHeader"]::before { content:"▂▄▆█    ARCHI·LOG    ▮▮▮▯"; white-space:pre;
  font-family:var(--mono); font-size:12px; font-weight:500; color:#FFFFFF; letter-spacing:.04em; }
[data-testid="stSidebarHeader"] [data-testid="stLogoSpacer"] { display:none; }
/* ===== ☰ MENU 버튼: 누를 때마다 왼쪽 메뉴가 열리고 닫힘 =====
   메뉴가 열려 있을 때는 '접기' 버튼, 닫혀 있을 때는 '펼치기' 버튼을 같은 자리·같은 모양으로 꾸민다 */
[data-testid="stSidebarCollapseButton"] { display:flex !important; visibility:visible !important; opacity:1 !important;
  position:fixed !important; top:16px; left:316px; z-index:1001; }
[data-testid="stExpandSidebarButton"] { position:fixed !important; top:16px !important; left:18px !important; z-index:1001; }
[data-testid="stSidebarCollapseButton"] button, button[data-testid="stExpandSidebarButton"] {
  display:inline-flex !important; align-items:center; justify-content:center; width:auto !important; height:44px !important;
  min-width:124px; padding:0 22px !important; border-radius:999px !important; background:#E9E8E3 !important;
  border:none !important; box-shadow:0 4px 14px rgba(0,0,0,.10); transition:background .15s ease; }
[data-testid="stSidebarCollapseButton"] button:hover, button[data-testid="stExpandSidebarButton"]:hover { background:#DCDBD5 !important; }
[data-testid="stSidebarCollapseButton"] button > span, button[data-testid="stExpandSidebarButton"] > span { display:none !important; }
[data-testid="stSidebarCollapseButton"] button::after, button[data-testid="stExpandSidebarButton"]::after {
  content:"☰  MENU"; white-space:pre; font-family:var(--mono); font-size:14px; font-weight:500; letter-spacing:.14em; color:@INK@; }
@media (max-width: 640px) { [data-testid="stSidebarCollapseButton"] { left:auto; right:16px; } }
[data-testid="stSidebarUserContent"] { padding:0 !important; counter-reset:menu; flex:1; display:flex; flex-direction:column; min-height:0; }
[data-testid="stSidebarUserContent"] [data-testid="stMarkdownContainer"] { margin-bottom:0 !important; }
[data-testid="stSidebarUserContent"] > div { flex:1; display:flex; flex-direction:column; }
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { flex:1; gap:0; }
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] > div:last-child { margin-top:auto; }
[data-testid="stSidebarUserContent"] .stButton>button > div { width:100%; justify-content:flex-start; }
.phone-title { display:flex; justify-content:space-between; align-items:center; padding:22px 24px 18px 24px;
  border-bottom:1px solid @LINE@; font-family:'Cormorant Garamond', serif; font-style:italic; font-size:27px;
  letter-spacing:.16em; color:@INK@; }
.phone-title span { font-family:var(--mono); font-style:normal; font-size:11px; color:#8A8A8A; letter-spacing:0; }
[data-testid="stSidebarUserContent"] .stButton { counter-increment:menu; }
[data-testid="stSidebarUserContent"] .stButton>button { justify-content:flex-start; border:none;
  border-bottom:1px solid @LINE@; border-radius:0; background:transparent; min-height:54px; padding:0 24px;
  color:@INK@; font-weight:500; font-size:15px; }
[data-testid="stSidebarUserContent"] .stButton>button::before { content:counter(menu); display:inline-flex;
  align-items:center; justify-content:center; width:22px; height:22px; margin-right:14px; border:1px solid #9A9A9A;
  border-radius:6px; font-family:var(--mono); font-size:11px; color:#555; }
[data-testid="stSidebarUserContent"] .stButton>button:hover { background:@SOFT@; color:@INK@; }
[data-testid="stSidebarUserContent"] .stButton>button[kind^="primary"] { background:@SOFT@; font-weight:700; color:@INK@; }
[data-testid="stSidebarUserContent"] .stButton>button[kind^="primary"]::before { background:@INK@; color:#fff; border-color:@INK@; }
.phone-cta { margin:22px 24px 0 24px; }
.phone-sign { text-align:center; font-family:'Cormorant Garamond', serif; font-style:italic; font-size:16px;
  letter-spacing:.16em; color:#7A7A7A; margin:34px 0 8px 0; }
.phone-foot { display:flex; justify-content:space-between;
  padding:15px 24px; border-top:1px solid @LINE@; background:#fff; font-family:var(--mono); font-size:12px; color:#555; }
.phone-foot { justify-content:center; font-size:12.5px; color:@INK@; letter-spacing:.02em; }

@PILLS@
</style>
"""
    tokens = {"BG": BG, "WHITE": WHITE, "INK": INK, "SUB": SUB, "LINE": LINE, "SOFT": SOFT,
              "PILLS": "\n".join(pill_rules)}
    for key, value in tokens.items():
        css = css.replace(f"@{key}@", value)
    return css


st.markdown(build_css(), unsafe_allow_html=True)

# ------------------------------------------------------------------
# 상태 관리
# ------------------------------------------------------------------
st.session_state.setdefault("page", "FEED")
st.session_state.setdefault("post_id", None)
st.session_state.setdefault("form_round", 0)

# 화면이 바뀔 때마다 파일에서 새로 읽는다.
# → 링크로 여러 사람이 동시에 접속해도 다른 사람이 방금 남긴 글·시선이 보이고,
#   내가 저장할 때 다른 사람의 시선을 덮어쓰지 않는다.
posts = core.load_posts()


def commit(message=None):
    core.save_posts(posts)
    if message:
        st.session_state.flash = message


def go(page, post_id=None):
    st.session_state.page = page
    st.session_state.post_id = post_id


def esc(text):
    return html.escape(str(text))


def show_fig(fig):
    st.pyplot(fig, width="stretch")
    plt.close(fig)


def view_badge(view):
    return (f'<span class="view"><i style="background:{charts.VIEW_COLORS[view]}"></i>'
            f'{esc(view)}</span>')


def tags_html(tags):
    return "".join(f'<span class="tag">#{esc(t)}</span>' for t in tags)


def strip_html(counts):
    percents = core.to_percent(counts)
    bar, legend = "", []
    for v in core.VIEW_NAMES:
        if percents[v] > 0:
            bar += f'<div title="{v} {percents[v]:.0f}%" style="width:{percents[v]}%;background:{charts.VIEW_COLORS[v]}"></div>'
            legend.append(f'<span style="display:inline-flex;align-items:center;gap:6px">{view_badge(v)}'
                          f'<span class="mono">{percents[v]:.0f}%</span></span>')
    return f'<div class="hbar">{bar}</div><div style="display:flex;flex-wrap:wrap;gap:6px 12px">{"".join(legend)}</div>'


@st.cache_data(show_spinner=False)
def thumbnail(path, ratio=4 / 3, width=900):
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    return ImageOps.fit(img, (width, int(width / ratio)))


@st.cache_data(show_spinner=False)
def photo_data_uri(path, ratio=16 / 9):
    """사진을 CSS 배경에 넣을 수 있는 문자열로 만든다 (원래 색 그대로)."""
    img = thumbnail(path, ratio, 1600)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def first_photo(post):
    for name in post["images"]:
        path = core.image_path(name)
        if path:
            return path
    return None


def background_of(post, ratio=16 / 9):
    path = first_photo(post)
    if path:
        return f"url('{photo_data_uri(path, ratio)}')"
    return PATTERNS[post["id"] % len(PATTERNS)]


def show_cover(post, ratio=4 / 5, label=True):
    path = first_photo(post)
    if path:
        st.image(thumbnail(path, ratio), width="stretch")
        return
    text = esc(post["building"] or post["title"]) if label else ""
    st.markdown(f'<div class="ph" style="background:{PATTERNS[post["id"] % len(PATTERNS)]};'
                f'aspect-ratio:{ratio}">{text}</div>', unsafe_allow_html=True)


def view_picker(label, key):
    with st.container(key=f"viewpick_{key}"):
        return st.pills(label, core.VIEW_NAMES, key=key,
                        help=" / ".join(f"{v}: {d}" for v, d in core.VIEWS.items()))


def page_head(eyebrow, title, lead=""):
    st.markdown(f'<div class="mono">{esc(eyebrow)}</div><div class="h-l" style="margin-top:6px">{esc(title)}</div>'
                + (f'<p class="lead" style="margin-top:10px">{esc(lead)}</p>' if lead else ""),
                unsafe_allow_html=True)
    st.markdown('<div class="gap-s"></div>', unsafe_allow_html=True)


# ------------------------------------------------------------------
# 왼쪽 휴대폰형 메뉴
# ------------------------------------------------------------------
MENU = [("FEED", "처음 화면"), ("WRITE", "건축 기록하기"), ("SEARCH", "기록 찾아보기"),
        ("INSIGHT", "시선 분석"), ("GUIDE", "이용 가이드")]

with st.sidebar:
    st.markdown('<div class="phone-title"><span>◀</span>MENU<span>▶</span></div>', unsafe_allow_html=True)
    current = "FEED" if st.session_state.page == "DETAIL" else st.session_state.page
    for page, label in MENU:
        if st.button(label, key=f"menu_{page}", width="stretch",
                     type="primary" if page == current else "secondary"):
            go(page)
            st.rerun()
    st.markdown('<div class="phone-sign">Archi · Log</div>'
                f'<div class="phone-foot">{esc(STUDENT_LABEL)}</div>',
                unsafe_allow_html=True)

if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"))


# ------------------------------------------------------------------
# 아카이브 카드 (세로 사진 + 제목 + 시선 수)
# ------------------------------------------------------------------
def post_card(post, key):
    with st.container(border=True, key=f"card_{key}_{post['id']}"):
        show_cover(post, ratio=4 / 5)
        st.markdown(f'<div class="h-m" style="font-size:18px;margin-top:12px">{esc(post["title"])}</div>'
                    f'<div class="meta">{esc(post["building"] or post["location"])}'
                    f'{" · " + esc(post["architect"]) if post["architect"] else ""}</div>'
                    f'<div style="margin:10px 0 2px 0">{view_badge(post["my_view"])} '
                    f'<span class="mono">&nbsp;시선 {len(post["comments"])}</span></div>',
                    unsafe_allow_html=True)
        if st.button("열어보기 →", key=f"open_{key}_{post['id']}", width="stretch"):
            go("DETAIL", post["id"])
            st.rerun()


def card_grid(items, key, columns=3):
    if not items:
        st.markdown('<div class="notice">조건에 맞는 기록이 없습니다. 필터를 바꾸거나 새 기록을 남겨 보세요.</div>',
                    unsafe_allow_html=True)
        return
    for start in range(0, len(items), columns):
        cols = st.columns(columns, gap="medium")
        for col, post in zip(cols, items[start:start + columns]):
            with col:
                post_card(post, key)


# ------------------------------------------------------------------
# 1. 처음 화면 (랜딩)
# ------------------------------------------------------------------
def page_feed():
    stats = core.overall_stats(posts)
    hero = posts[0] if posts else None

    # --- 히어로 ---
    bg = background_of(hero) if hero else PATTERNS[0]
    st.markdown(f'<style>.st-key-hero{{background:linear-gradient(180deg, rgba(0,0,0,0) 35%, rgba(0,0,0,.5)),'
                f'{bg};}}</style>', unsafe_allow_html=True)
    with st.container(key="hero"):
        st.markdown('<div class="h-xl">같은 건물,<br>다른 시선.</div>'
                    '<div class="lead-w">내가 찍은 건축물을 기록하고, 다른 사람은 무엇으로 봤는지 '
                    '형태·빛·재료·동선·맥락·감정 중 하나를 골라 시선을 남기는 건축 아카이브.</div>',
                    unsafe_allow_html=True)
        st.write("")
        c1, c2, _ = st.columns([1.3, 1.6, 4])
        if c1.button("기록 시작하기", key="hero_write"):
            go("WRITE")
            st.rerun()
        if hero and c2.button(f"최신 기록 보기 →", key="hero_open"):
            go("DETAIL", hero["id"])
            st.rerun()

    # --- 소개 + 숫자 ---
    st.markdown('<div class="gap-m"></div>', unsafe_allow_html=True)
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.markdown('<div class="h-l">About ARCHI.LOG</div>'
                    '<p class="lead" style="margin-top:16px">건축 레퍼런스는 SNS 저장함, 사진 폴더, 메모장에 흩어지기 쉽습니다. '
                    'ARCHI.LOG는 내가 직접 보고 찍은 건축을 한곳에 기록하고, 같은 건물을 다른 사람은 어떻게 '
                    '봤는지 나란히 비교할 수 있게 해 줍니다. 기록이 쌓일수록 나의 건축적 시선이 선명해집니다.</p>',
                    unsafe_allow_html=True)
    with right:
        a, b = st.columns(2)
        for col, value, label in [(a, stats["posts"], "기록한 건물"), (b, stats["comments"], "남겨진 시선"),
                                  (a, stats["people"], "참여한 사람"), (b, stats["architects"], "기록된 건축가")]:
            col.markdown(f'<div class="stat">{value}</div><div class="meta" style="margin:6px 0 26px 0">{label}</div>',
                         unsafe_allow_html=True)

    # --- 6가지 관점 띠 ---
    items = "".join(f'<div><i style="background:{charts.VIEW_COLORS[v]}">{ICONS[v]}</i>{v}'
                    f'<span>{esc(core.VIEWS[v].split(",")[0])}</span></div>' for v in core.VIEW_NAMES)
    st.markdown(f'<div class="gap-s"></div><div class="views-strip">{items}</div>', unsafe_allow_html=True)

    # --- 아카이브 ---
    st.markdown('<div class="gap-m"></div>', unsafe_allow_html=True)
    left, right = st.columns([1, 3], gap="large")
    with left:
        st.markdown('<div class="h-l">Archive</div><p class="lead" style="margin-top:12px">'
                    '직접 보고 기록한 건축들. 관점과 유형으로 골라 볼 수 있어요.</p>', unsafe_allow_html=True)
        view = view_picker("작성자의 관점", key="feed_view")
        used = [c for c in core.CATEGORIES if any(p["category"] == c for p in posts)]
        category = st.pills("건물 유형", used, key="feed_cat")
    with right:
        if not posts:
            st.markdown('<div class="notice">아직 기록이 없습니다. <b>기록 시작하기</b>로 첫 건축을 올려 보세요.</div>',
                        unsafe_allow_html=True)
        else:
            card_grid(core.filter_posts(posts, category or "전체", view or "전체"), key="feed")

    # --- 이용 방법 ---
    st.markdown('<div class="gap-l"></div><div class="h-l">How it works</div>'
                '<p class="lead" style="margin-top:12px">기록부터 비교까지, 다섯 단계면 충분합니다.</p>',
                unsafe_allow_html=True)
    left, right = st.columns([1, 1.15], gap="large")
    with left:
        side = posts[1] if len(posts) > 1 else hero
        bg = background_of(side, 1) if side else PATTERNS[1]
        st.markdown(f'<div style="position:relative"><div class="ph" style="background:{bg};background-size:cover;'
                    f'background-position:center;aspect-ratio:1/1"></div>'
                    f'<div class="badge-round">6가지<br>관점</div></div>', unsafe_allow_html=True)
    with right:
        steps = [("📷", "사진 올리기", "답사나 여행에서 직접 찍은 건축 사진을 올립니다. 여러 장도 괜찮아요."),
                 ("◎", "관점 고르기", "형태·빛·재료·동선·맥락·감정 중 가장 먼저 보인 것 하나를 고릅니다."),
                 ("✎", "자유롭게 쓰기", "정해진 양식 없이 보고 느낀 것, 설계에 가져가고 싶은 것을 씁니다."),
                 ("💬", "시선 받기", "다른 사람이 같은 건물을 어떤 관점으로 봤는지 시선을 남깁니다."),
                 ("▤", "비교하고 분석하기", "건물마다 시선 분포가 그려지고, 시선 분석에서 전체 경향을 봅니다.")]
        st.markdown("".join(f'<div class="step"><i>{icon}</i><div><b>{title}</b><p>{text}</p></div></div>'
                            for icon, title, text in steps), unsafe_allow_html=True)
        st.write("")
        if st.button("＋ 지금 기록하기", type="primary", key="how_write"):
            go("WRITE")
            st.rerun()


# ------------------------------------------------------------------
# 상세
# ------------------------------------------------------------------
def page_detail():
    post = core.find_post(posts, st.session_state.post_id)
    if post is None:
        go("FEED")
        st.rerun()

    if st.button("← 처음 화면으로", type="tertiary"):
        go("FEED")
        st.rerun()

    st.markdown(f'<style>.st-key-hero{{min-height:420px;background:linear-gradient(180deg, rgba(0,0,0,0) 35%, rgba(0,0,0,.6)),'
                f'{background_of(post)};}}</style>', unsafe_allow_html=True)
    with st.container(key="hero"):
        st.markdown(f'<div class="mono" style="color:rgba(255,255,255,.8)">{esc(post["category"])} · NO.{post["id"]:03d}</div>'
                    f'<div class="h-xl" style="font-size:clamp(34px,4vw,52px);margin-top:8px">{esc(post["title"])}</div>',
                    unsafe_allow_html=True)

    found = [core.image_path(n) for n in post["images"] if core.image_path(n)]
    if len(found) > 1:
        st.write("")
        thumbs = st.columns(min(len(found), 5))
        for col, path in zip(thumbs, found[:5]):
            col.image(thumbnail(path, 1), width="stretch")

    st.markdown('<div class="gap-m"></div>', unsafe_allow_html=True)
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        st.markdown(f'<div class="body">{esc(post["content"])}</div>'
                    f'<div style="margin-top:18px">{tags_html(post["tags"])}</div>', unsafe_allow_html=True)
    with right:
        rows = [("건물", post["building"]), ("건축가", post["architect"]), ("위치", post["location"]),
                ("작성자", post["author"]), ("작성일", post["created_at"])]
        info = "".join(f'<div class="info-row"><span>{k}</span><span>{esc(v)}</span></div>' for k, v in rows if v)
        st.markdown(info + f'<div class="info-row"><span>작성자의 시선</span><span>{view_badge(post["my_view"])}</span></div>',
                    unsafe_allow_html=True)

    # 시선 분포
    st.markdown('<div class="gap-m"></div>', unsafe_allow_html=True)
    counts = core.post_view_distribution(post)
    with st.container(border=True, key="panel_views"):
        st.markdown(f'<div class="mono">SAME BUILDING, DIFFERENT EYES</div>'
                    f'<div class="h-m" style="margin:8px 0 6px 0">{esc(core.compare_with_author(post))}</div>',
                    unsafe_allow_html=True)
        if sum(counts.values()) > 0:
            a, b = st.columns([5, 1], vertical_alignment="center")
            with a:
                show_fig(charts.view_strip(counts))
            with b:
                st.markdown(f'<div class="stat">{core.diversity_score(counts)}</div>'
                            '<div class="meta">시선 다양성<br>0 같음 · 100 고르게</div>', unsafe_allow_html=True)

    # 시선 남기기 + 남겨진 시선
    st.markdown('<div class="gap-s"></div>', unsafe_allow_html=True)
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        with st.container(border=True, key="panel_comment"):
            st.markdown('<div class="h-m">나는 이렇게 봤다</div>', unsafe_allow_html=True)
            with st.form(f"comment_{post['id']}", clear_on_submit=True):
                view = view_picker("무엇이 가장 먼저 보였나요? *", key=f"cview_{post['id']}")
                text = st.text_area("생각 *", height=120, max_chars=500, placeholder="이 건물에 대한 생각을 남겨 보세요")
                c1, c2 = st.columns(2)
                nickname = c1.text_input("닉네임 *")
                word = c2.text_input("한 단어로 (선택)", placeholder="예) 고요")
                if st.form_submit_button("시선 보내기", type="primary", width="stretch"):
                    try:
                        core.add_comment(posts, post["id"], nickname, view or "", text, word)
                        commit("시선을 남겼습니다.")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
    with right:
        st.markdown(f'<div class="h-m">남겨진 시선 {len(post["comments"])}</div>', unsafe_allow_html=True)
        if not post["comments"]:
            st.markdown('<div class="notice" style="margin-top:12px">아직 시선이 없습니다. 왼쪽에서 첫 시선을 남겨 보세요.</div>',
                        unsafe_allow_html=True)
        for c in reversed(post["comments"]):
            word = f' &nbsp;<b>“{esc(c["word"])}”</b>' if c["word"] else ""
            a, b = st.columns([7, 1], vertical_alignment="top")
            a.markdown(f'<div class="step" style="padding:16px 0"><i>{esc(c["nickname"][:1])}</i><div>'
                       f'<b>{esc(c["nickname"])}</b> &nbsp;{view_badge(c["view"])}{word}'
                       f'<p style="color:{INK};font-size:15.5px">{esc(c["text"])}</p>'
                       f'<p class="mono" style="margin-top:6px">{c["created_at"]}</p></div></div>',
                       unsafe_allow_html=True)
            if b.button("삭제", key=f"delc_{post['id']}_{c['id']}", type="tertiary"):
                core.delete_comment(posts, post["id"], c["id"])
                commit("시선을 삭제했습니다.")
                st.rerun()

    st.markdown('<div class="gap-m"></div>', unsafe_allow_html=True)
    with st.expander("이 기록 수정 · 삭제"):
        with st.form(f"edit_{post['id']}"):
            title = st.text_input("제목", post["title"])
            content = st.text_area("본문", post["content"], height=200)
            tags = st.text_input("태그 (쉼표로 구분)", ", ".join(post["tags"]))
            my_view = st.selectbox("작성자의 시선", core.VIEW_NAMES, index=core.VIEW_NAMES.index(post["my_view"]))
            if st.form_submit_button("수정 저장", type="primary"):
                try:
                    core.edit_post(posts, post["id"], title=title, content=content, tags_text=tags, my_view=my_view)
                    commit("수정했습니다.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        sure = st.checkbox("삭제하면 사진과 시선도 함께 지워집니다. 확인했습니다.")
        if st.button("이 기록 삭제", disabled=not sure):
            core.delete_post(posts, post["id"])
            commit("삭제했습니다.")
            go("FEED")
            st.rerun()


# ------------------------------------------------------------------
# 2. 건축 기록하기
# ------------------------------------------------------------------
def page_write():
    r = st.session_state.form_round
    page_head("NEW RECORD", "내가 본 건축", "* 표시만 필수예요. 나머지는 쓰고 싶은 만큼만 채우세요.")
    left, right = st.columns([1, 1.4], gap="large")
    with left:
        with st.container(border=True, key="panel_w1"):
            st.markdown('<div class="h-m">01 · 사진</div>', unsafe_allow_html=True)
            files = st.file_uploader("내가 찍은 사진 (여러 장 가능)", key=f"files_{r}",
                                     type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
            st.markdown('<div class="upload-note">※ 사진이 올라가지 않으면 파일 형식(JPG·PNG·WEBP)과 크기(200MB 이하)를 '
                        '확인해 주세요. 휴대폰 사진(HEIC)은 JPG로 바꿔서 올려 주세요.</div>', unsafe_allow_html=True)
            if files:
                cols = st.columns(2)
                for i, f in enumerate(files[:4]):
                    cols[i % 2].image(ImageOps.fit(ImageOps.exif_transpose(Image.open(f)).convert("RGB"),
                                                   (400, 400)), width="stretch")
    with right:
        with st.container(border=True, key="panel_w2"):
            st.markdown('<div class="h-m">02 · 어떤 건물인가요</div>', unsafe_allow_html=True)
            title = st.text_input("제목 *", key=f"title_{r}", placeholder="예) 빛으로 짓는 교회")
            c1, c2, c3 = st.columns(3)
            building = c1.text_input("건물 이름", key=f"bld_{r}", placeholder="빛의 교회")
            architect = c2.text_input("건축가", key=f"arc_{r}", placeholder="안도 다다오")
            location = c3.text_input("위치", key=f"loc_{r}", placeholder="오사카")
            category = st.pills("건물 유형", core.CATEGORIES, default="기타", key=f"cat_{r}")
        with st.container(border=True, key="panel_w3"):
            st.markdown('<div class="h-m">03 · 나의 시선</div>', unsafe_allow_html=True)
            my_view = view_picker("무엇이 가장 먼저 보였나요? *", key=f"wview_{r}")
            content = st.text_area("자유롭게 쓰기 *", key=f"content_{r}", height=240,
                                   placeholder="무엇을 보았고, 어떻게 느꼈고, 내 설계에 무엇을 가져가고 싶은지…")
            c1, c2 = st.columns(2)
            tags = c1.text_input("태그", key=f"tags_{r}", placeholder="빛, 노출콘크리트, 여백")
            author = c2.text_input("작성자 (닉네임) *", key=f"author_{r}")
        if st.button("기록하기", type="primary", width="stretch"):
            try:
                post = core.add_post(posts, title, content, author, my_view or "", building,
                                     architect, location, category or "기타", tags)
                for f in files or []:
                    post["images"].append(core.save_image(f.name, f.getvalue(), post["id"]))
                commit("기록했습니다.")
                st.session_state.form_round += 1
                go("DETAIL", post["id"])
                st.rerun()
            except ValueError as e:
                st.error(str(e))


# ------------------------------------------------------------------
# 3. 기록 찾아보기
# ------------------------------------------------------------------
def page_search():
    page_head("SEARCH", "기록 찾아보기", "건물 · 건축가 · 본문 · 태그 · 시선에서 찾아요.")
    keyword = st.text_input("검색어", key="q", label_visibility="collapsed",
                            placeholder="예) 콘크리트, 안도, 고요")
    freq = core.word_frequency(posts)
    popular = [w for w, _ in sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]]
    if popular:
        pick = st.pills("자주 나온 단어", popular, key="q_pick")
        if pick:
            keyword = pick
    if keyword:
        results = core.search_posts(posts, keyword)
        st.markdown(f'<p class="meta" style="margin:16px 0">“{esc(keyword)}” 결과 <b>{len(results)}</b>개</p>',
                    unsafe_allow_html=True)
        card_grid(results, key="search", columns=4)


# ------------------------------------------------------------------
# 4. 시선 분석
# ------------------------------------------------------------------
def page_insight():
    page_head("INSIGHT", "우리는 건축을 어떻게 보는가", "기록과 시선이 쌓일수록 선명해집니다.")
    if not posts:
        st.markdown('<div class="notice">아직 분석할 기록이 없습니다.</div>', unsafe_allow_html=True)
        return
    stats = core.overall_stats(posts)
    cols = st.columns(4)
    for i, (col, (label, key)) in enumerate(zip(cols, [("기록한 건물", "posts"), ("남겨진 시선", "comments"),
                                                       ("참여한 사람", "people"), ("건축가", "architects")])):
        with col:
            with st.container(border=True, key=f"tile_stat{i}"):
                st.markdown(f'<div class="stat">{stats[key]}</div><div class="meta">{label}</div>',
                            unsafe_allow_html=True)
    left, right = st.columns([3, 2], gap="medium")
    with left:
        with st.container(border=True, key="tile_all"):
            st.markdown('<div class="h-m">모두의 시선</div><p class="meta">작성자 관점 + 모든 시선</p>',
                        unsafe_allow_html=True)
            show_fig(charts.view_bars(core.overall_view_distribution(posts)))
    with right:
        with st.container(border=True, key="tile_debate"):
            st.markdown('<div class="h-m">시선이 가장 갈린 건물</div>', unsafe_allow_html=True)
            debated = core.most_debated(posts)
            if not debated:
                st.write("시선이 2개 이상인 기록이 생기면 보여 줍니다.")
            for rank, (score, post) in enumerate(debated, start=1):
                a, b = st.columns([4, 1], vertical_alignment="center")
                a.markdown(f'<b>{rank}. {esc(post["title"])}</b><br><span class="mono">다양성 {score} · 시선 {len(post["comments"])}</span>',
                           unsafe_allow_html=True)
                if b.button("보기", key=f"deb_{post['id']}", type="tertiary"):
                    go("DETAIL", post["id"])
                    st.rerun()
                st.markdown(strip_html(core.post_view_distribution(post)) + '<div class="gap-s"></div>',
                            unsafe_allow_html=True)
    left, right = st.columns([2, 3], gap="medium")
    with left:
        with st.container(border=True, key="tile_me"):
            st.markdown('<div class="h-m">나의 시선</div>', unsafe_allow_html=True)
            name = st.selectbox("사람 선택", core.all_people(posts))
            profile = core.person_profile(posts, name)
            if profile["top"]:
                st.markdown(f'<p style="font-size:17px"><b>{esc(name)}</b> 님은 건축을 주로 {view_badge(profile["top"])} '
                            f'(으)로 봅니다.</p><p class="meta">기록·시선 {profile["total"]}개 기준</p>',
                            unsafe_allow_html=True)
                show_fig(charts.view_bars(profile["counts"], highlight=profile["top"]))
    with right:
        with st.container(border=True, key="tile_words"):
            st.markdown('<div class="h-m">한 단어로 본 건축</div><p class="meta">태그와 시선의 ‘한 단어’ · 클수록 자주 등장</p>',
                        unsafe_allow_html=True)
            fig = charts.word_cloud(core.word_frequency(posts))
            if fig:
                show_fig(fig)


# ------------------------------------------------------------------
# 5. 이용 가이드
# ------------------------------------------------------------------
def page_guide():
    page_head("GUIDE", "이용 가이드", "처음 왔다면 이것만 읽어 주세요.")
    left, right = st.columns([1, 1], gap="large")
    with left:
        steps = [("1", "기록하기", "왼쪽 메뉴 ‘건축 기록하기’에서 사진과 생각을 올리고, 가장 먼저 보인 관점 하나를 고릅니다."),
                 ("2", "시선 남기기", "다른 사람의 기록을 열고, 같은 건물이 나에게는 어떻게 보였는지 관점을 골라 남깁니다."),
                 ("3", "비교하기", "기록마다 시선 분포가 그려지고, ‘시선 분석’에서 전체 경향과 나의 시선을 볼 수 있어요.")]
        st.markdown("".join(f'<div class="step"><i>{n}</i><div><b>{t}</b><p>{d}</p></div></div>'
                            for n, t, d in steps), unsafe_allow_html=True)
    with right:
        with st.container(border=True, key="tile_views"):
            st.markdown('<div class="h-m">6가지 관점</div>', unsafe_allow_html=True)
            st.markdown("".join(f'<div class="info-row"><span>{view_badge(v)}</span><span>{esc(d)}</span></div>'
                                for v, d in core.VIEWS.items()), unsafe_allow_html=True)
    st.markdown('<div class="gap-s"></div><div class="notice">모든 기록과 사진은 이 컴퓨터의 <b>data</b>, <b>images</b> 폴더에 '
                '저장됩니다. 프로그램을 껐다 켜도 그대로 남아 있어요.</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------
pages = {"FEED": page_feed, "DETAIL": page_detail, "WRITE": page_write,
         "SEARCH": page_search, "INSIGHT": page_insight, "GUIDE": page_guide}
pages[st.session_state.page]()
