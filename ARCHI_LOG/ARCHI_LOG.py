"""
================================================================
 LAYER. — 같은 건물, 다른 시선
 AI기반프로그래밍입문 기말 프로젝트 · 20221733 김대권
================================================================
 ▶ 실행 방법
   VS Code 에서 이 파일을 열고 오른쪽 위 ▶ (Run Python File) 을 누르면 끝.
   - 필요한 라이브러리가 없으면 자동으로 설치하고
   - 브라우저에서 LAYER. 화면이 자동으로 열립니다.
   - 끄려면 VS Code 아래 터미널을 클릭하고 Ctrl + C
   (터미널에서 직접:  py -m streamlit run ARCHI_LOG.py  도 됩니다)

 ▶ 파일 구성 (이 파일 하나에 모두 들어 있음)
   0. 자동 실행 장치      : ▶ 버튼으로 실행해도 웹 화면이 뜨도록
   1. 핵심 로직          : 저장·불러오기, 글쓰기, 댓글, 검색, 시선 분석   ← 수업 개념 중심
   2. 그래프             : Matplotlib 막대그래프, WordCloud
   3. 샘플 데이터         : 처음 실행할 때 보여 줄 기록 5개
   4. 화면 (Streamlit)   : 홈 · 기록하기 · 찾아보기 · 시선 분석 · 이용 가이드

 ▶ 저장 위치: 이 파일과 같은 폴더의 data/posts.json, images/
 [n강] 주석 = 그 코드에 쓰인 수업 개념
================================================================
"""

# ================================================================
# 0. 자동 실행 장치 — ▶ 버튼(일반 파이썬 실행)으로 켜도 Streamlit 웹 화면이 뜨게 한다
# ================================================================
import importlib.util
import os
import subprocess
import sys

NEEDED = {"streamlit": "streamlit", "matplotlib": "matplotlib", "numpy": "numpy",
          "wordcloud": "wordcloud", "PIL": "pillow"}          # {불러올 이름: 설치 이름}


def running_inside_streamlit():
    """지금 Streamlit 안에서 실행 중인지 확인 (아니면 일반 파이썬 ▶ 실행)"""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx(suppress_warning=True) is not None
    except Exception:
        return False


if __name__ == "__main__" and not running_inside_streamlit():
    missing = [pip for mod, pip in NEEDED.items() if importlib.util.find_spec(mod) is None]
    if missing:                                              # 처음 한 번만: 없는 라이브러리 설치
        print("필요한 라이브러리를 설치합니다:", ", ".join(missing))
        subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
    print("LAYER. 를 실행합니다. 잠시 후 브라우저가 열립니다.  (끄기: Ctrl + C)")
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", os.path.abspath(__file__),
                        "--browser.gatherUsageStats", "false"])
    except KeyboardInterrupt:
        pass
    sys.exit()

# ---- 여기부터는 Streamlit 안에서 실행된다 ----
import base64
import html
import io
import json      # [9강 파일] 여러 줄 본문, 리스트(태그·댓글)를 그대로 저장하기 위해 JSON 사용
from datetime import datetime

import numpy as np  # [11강 수치 데이터] 비율 계산
import matplotlib
matplotlib.use("Agg")                      # 화면 없이도 그림을 만들 수 있게
import matplotlib.pyplot as plt
from matplotlib import font_manager
import streamlit as st
from PIL import Image, ImageOps


# ================================================================
# 1. 핵심 로직 — 화면과 분리된 순수 파이썬 (저장 · 글쓰기 · 댓글 · 검색 · 시선 분석)
# ================================================================
# ------------------------------------------------------------------
# 기본 설정 값  [2강 변수와 데이터형]
# ------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "posts.json")
IMAGE_DIR = os.path.join(BASE_DIR, "images")

# 건축을 보는 6가지 관점  [7강 딕셔너리] 관점 이름 → 설명
VIEWS = {
    "형태": "매스, 비례, 볼륨, 실루엣",
    "빛": "채광, 그림자, 시간에 따른 변화",
    "재료": "물성, 질감, 디테일, 마감",
    "동선": "움직임, 진입, 시퀀스, 흐름",
    "맥락": "대지, 주변 환경, 도시와의 관계",
    "감정": "분위기, 느낌, 기억, 경험",
}
VIEW_NAMES = list(VIEWS.keys())  # [6강 리스트] 순서가 항상 같도록 리스트로 고정

CATEGORIES = ["주거", "종교", "문화", "교육", "업무", "상업", "공공", "조경", "기타"]


# ------------------------------------------------------------------
# 1. 파일 저장 / 불러오기  [8강 함수] [9강 파일과 예외처리]
# ------------------------------------------------------------------
def load_posts(path=DATA_FILE):
    """저장 파일에서 게시물 리스트를 불러온다. 파일이 없거나 깨져도 빈 리스트로 시작한다."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            posts = json.load(f)
        return posts
    except FileNotFoundError:          # 첫 실행: 아직 파일이 없음
        return []
    except json.JSONDecodeError:       # 파일 내용이 손상됨 → 백업해 두고 빈 상태로 시작
        backup = path + ".broken"
        os.replace(path, backup)
        print(f"[경고] 저장 파일이 손상되어 {backup} 로 옮겼습니다.")
        return []


def save_posts(posts, path=DATA_FILE):
    """게시물 리스트 전체를 파일에 저장한다. 한글이 깨지지 않도록 ensure_ascii=False."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)


def save_image(file_name, data, post_id, image_dir=IMAGE_DIR):
    """업로드한 사진(bytes)을 images 폴더에 저장하고, 저장 경로(파일 이름)를 돌려준다."""
    os.makedirs(image_dir, exist_ok=True)
    ext = os.path.splitext(file_name)[1].lower() or ".jpg"   # [10강 텍스트] 확장자 분리
    stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    new_name = f"post{post_id}_{stamp}{ext}"
    with open(os.path.join(image_dir, new_name), "wb") as f:
        f.write(data)
    return new_name


def image_path(name, image_dir=IMAGE_DIR):
    """저장된 사진 이름 → 실제 경로. 파일이 없으면 None."""
    path = os.path.join(image_dir, name)
    if os.path.exists(path):
        return path
    return None


# ------------------------------------------------------------------
# 2. 입력 정리 도우미  [10강 텍스트]
# ------------------------------------------------------------------
def split_tags(text):
    """'빛, 여백 #미니멀리즘' 같은 입력을 ['빛', '여백', '미니멀리즘'] 으로 바꾼다."""
    text = text.replace("#", ",")
    tags = []
    for word in text.split(","):          # [5강 반복구조]
        word = word.strip()
        if word and word not in tags:     # [4강 선택구조] 빈 값·중복 제외
            tags.append(word)
    return tags


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def next_id(items):
    """리스트 안 딕셔너리들의 id 중 가장 큰 값 + 1"""
    if not items:
        return 1
    return max(item["id"] for item in items) + 1


# ------------------------------------------------------------------
# 3. 게시물 작성 / 조회 / 수정 / 삭제
# ------------------------------------------------------------------
def add_post(posts, title, content, author, my_view,
             building="", architect="", location="", category="기타",
             tags_text="", images=None):
    """새 게시물을 만들어 리스트 맨 앞에 추가한다. 제목·본문·작성자는 필수."""
    title, content, author = title.strip(), content.strip(), author.strip()
    if not title or not content or not author:            # [4강] 입력 검증
        raise ValueError("제목, 본문, 작성자는 꼭 입력해야 합니다.")
    if my_view not in VIEWS:
        raise ValueError(f"관점은 {', '.join(VIEW_NAMES)} 중 하나여야 합니다.")

    post = {                                               # [7강 딕셔너리] 게시물 1개
        "id": next_id(posts),
        "title": title,
        "author": author,
        "my_view": my_view,
        "building": building.strip(),
        "architect": architect.strip(),
        "location": location.strip(),
        "category": category,
        "tags": split_tags(tags_text),
        "content": content,
        "images": images or [],
        "created_at": now_text(),
        "comments": [],                                    # 댓글 리스트
    }
    posts.insert(0, post)                                  # 최신 글이 위로
    return post


def find_post(posts, post_id):
    for post in posts:
        if post["id"] == post_id:
            return post
    return None


def like_post(posts, post_id):
    """좋아요 수를 1 올린다. 예전에 만든 기록에는 likes 가 없으므로 get 으로 0부터 시작"""
    post = find_post(posts, post_id)
    if post is None:
        raise KeyError(f"{post_id}번 게시물이 없습니다.")
    post["likes"] = post.get("likes", 0) + 1
    return post["likes"]


SORT_OPTIONS = ["최신순", "시선 많은 순", "좋아요 순"]


def _by_id(post):
    return post["id"]


def _by_comments(post):
    return (len(post["comments"]), post["id"])


def _by_likes(post):
    return (post.get("likes", 0), post["id"])


def sort_posts(posts, order="최신순"):
    """정렬 기준에 맞춰 새 리스트를 돌려준다 (sorted + key + reverse)"""
    if order == "시선 많은 순":
        return sorted(posts, key=_by_comments, reverse=True)
    if order == "좋아요 순":
        return sorted(posts, key=_by_likes, reverse=True)
    return sorted(posts, key=_by_id, reverse=True)


def edit_post(posts, post_id, **changes):
    """바꾸고 싶은 항목만 골라서 수정한다.  예) edit_post(posts, 3, title='새 제목')"""
    post = find_post(posts, post_id)
    if post is None:
        raise KeyError(f"{post_id}번 게시물이 없습니다.")
    for key, value in changes.items():
        if key == "tags_text":
            post["tags"] = split_tags(value)
        elif key in post and key not in ("id", "comments", "created_at"):
            post[key] = value.strip() if isinstance(value, str) else value
    if not post["title"] or not post["content"]:
        raise ValueError("제목과 본문은 비워둘 수 없습니다.")
    post["edited_at"] = now_text()
    return post


def delete_post(posts, post_id, image_dir=IMAGE_DIR):
    """게시물과 그 게시물의 사진 파일을 함께 삭제한다."""
    post = find_post(posts, post_id)
    if post is None:
        return False
    for name in post["images"]:
        try:
            os.remove(os.path.join(image_dir, name))
        except FileNotFoundError:
            pass                                           # 이미 지워진 사진은 무시
    posts.remove(post)
    return True


# ------------------------------------------------------------------
# 4. 댓글 — "같은 건물, 다른 시선"
# ------------------------------------------------------------------
def add_comment(posts, post_id, nickname, view, text, word=""):
    """댓글에는 닉네임, 관점(필수), 한 단어(선택), 내용이 들어간다."""
    post = find_post(posts, post_id)
    if post is None:
        raise KeyError(f"{post_id}번 게시물이 없습니다.")
    nickname, text, word = nickname.strip(), text.strip(), word.strip()
    if not nickname or not text:
        raise ValueError("닉네임과 댓글 내용을 입력해 주세요.")
    if view not in VIEWS:
        raise ValueError("관점을 하나 골라 주세요.")
    if " " in word:
        word = word.split()[0]                             # '한 단어'만 남긴다

    comment = {
        "id": next_id(post["comments"]),
        "nickname": nickname,
        "view": view,
        "word": word,
        "text": text,
        "created_at": now_text(),
    }
    post["comments"].append(comment)
    return comment


def delete_comment(posts, post_id, comment_id):
    post = find_post(posts, post_id)
    if post is None:
        return False
    for comment in post["comments"]:
        if comment["id"] == comment_id:
            post["comments"].remove(comment)
            return True
    return False


# ------------------------------------------------------------------
# 5. 검색과 필터  [5강 반복] [10강 문자열]
# ------------------------------------------------------------------
def search_posts(posts, keyword):
    """제목·건물명·건축가·본문·태그·댓글에서 키워드를 찾는다 (대소문자 무시)."""
    keyword = keyword.strip().lower()
    if not keyword:
        return list(posts)
    results = []
    for post in posts:
        fields = [post["title"], post["building"], post["architect"],
                  post["location"], post["content"], " ".join(post["tags"])]
        for c in post["comments"]:
            fields.append(c["text"])
            fields.append(c["word"])
        joined = " ".join(fields).lower()
        if keyword in joined:
            results.append(post)
    return results


def filter_posts(posts, category="전체", view="전체"):
    """카테고리 / 작성자 관점으로 거르기. '전체'면 거르지 않는다."""
    results = []
    for post in posts:
        if category != "전체" and post["category"] != category:
            continue
        if view != "전체" and post["my_view"] != view:
            continue
        results.append(post)
    return results


# ------------------------------------------------------------------
# 6. 시선 분석  [7강 딕셔너리·집합] [11강 NumPy]
# ------------------------------------------------------------------
def count_views(view_list):
    """관점 리스트 → {관점: 개수} (6개 관점 모두 0부터 시작)"""
    counts = {name: 0 for name in VIEW_NAMES}
    for v in view_list:
        if v in counts:
            counts[v] += 1
    return counts


def to_percent(counts):
    """{관점: 개수} → {관점: 비율(%)}. 합이 0이면 모두 0."""
    values = np.array([counts[name] for name in VIEW_NAMES], dtype=float)
    total = values.sum()
    if total == 0:
        percents = np.zeros(len(VIEW_NAMES))
    else:
        percents = values / total * 100
    return {name: round(float(p), 1) for name, p in zip(VIEW_NAMES, percents)}


def post_view_distribution(post):
    """이 건물을 사람들이 어떤 관점으로 봤는가 (댓글 기준)"""
    return count_views([c["view"] for c in post["comments"]])


def compare_with_author(post):
    """작성자의 관점과 댓글 관점들을 비교한 한 줄 해석"""
    counts = post_view_distribution(post)
    total = sum(counts.values())
    if total == 0:
        return "아직 다른 시선이 없습니다. 첫 댓글을 남겨 보세요."
    best = max(counts.values())
    top_views = [v for v in VIEW_NAMES if counts[v] == best]   # 동률이면 여러 개
    same = counts[post["my_view"]]
    percent = same / total * 100
    if len(top_views) > 1:
        return (f"시선이 {', '.join(top_views)} 관점으로 똑같이 나뉘었습니다 "
                f"(각 {best}명). 같은 건물, 다른 시선!")
    top_view = top_views[0]
    if top_view == post["my_view"]:
        return (f"작성자처럼 '{post['my_view']}' 관점으로 본 사람이 가장 많습니다 "
                f"({same}/{total}명, {percent:.0f}%).")
    return (f"작성자는 '{post['my_view']}'에 주목했지만, 다른 사람들은 "
            f"'{top_view}' 관점으로 가장 많이 봤습니다 ({counts[top_view]}/{total}명). "
            f"같은 건물, 다른 시선!")


def diversity_score(counts):
    """시선이 얼마나 다양하게 갈렸는지 0~100 점.
    모두 같은 관점이면 0, 6개 관점에 고르게 퍼지면 100 (정규화한 엔트로피)."""
    values = np.array([counts[n] for n in VIEW_NAMES], dtype=float)
    total = values.sum()
    if total == 0:
        return 0
    p = values[values > 0] / total
    entropy = -(p * np.log(p)).sum()
    return int(round(entropy / np.log(len(VIEW_NAMES)) * 100))


def overall_stats(posts):
    """홈/인사이트 화면 숫자들"""
    people = set()                      # [7강 집합] 참여자 중복 제거
    architects = set()
    comment_count = 0
    for post in posts:
        people.add(post["author"])
        if post["architect"]:
            architects.add(post["architect"])
        for c in post["comments"]:
            people.add(c["nickname"])
            comment_count += 1
    return {
        "posts": len(posts),
        "comments": comment_count,
        "people": len(people),
        "architects": len(architects),
    }


def overall_view_distribution(posts):
    """앱 전체: 작성자 관점 + 모든 댓글 관점"""
    views = []
    for post in posts:
        views.append(post["my_view"])
        for c in post["comments"]:
            views.append(c["view"])
    return count_views(views)


def person_profile(posts, name):
    """한 사람이 주로 쓰는 관점 — '나의 시선'"""
    views = []
    for post in posts:
        if post["author"] == name:
            views.append(post["my_view"])
        for c in post["comments"]:
            if c["nickname"] == name:
                views.append(c["view"])
    counts = count_views(views)
    total = len(views)
    top = max(VIEW_NAMES, key=lambda v: counts[v]) if total else None
    return {"name": name, "total": total, "counts": counts, "top": top}


def all_people(posts):
    names = set()
    for post in posts:
        names.add(post["author"])
        for c in post["comments"]:
            names.add(c["nickname"])
    return sorted(names)


def word_frequency(posts, post_id=None):
    """'한 단어' + 태그 빈도  {단어: 횟수}. post_id를 주면 그 게시물만."""
    freq = {}
    targets = posts if post_id is None else [find_post(posts, post_id)]
    for post in targets:
        if post is None:
            continue
        words = list(post["tags"])
        for c in post["comments"]:
            if c["word"]:
                words.append(c["word"])
        for w in words:
            freq[w] = freq.get(w, 0) + 1
    return freq


def most_debated(posts, top_n=3):
    """시선이 가장 많이 갈린 건물 (댓글 2개 이상)"""
    scored = []
    for post in posts:
        if len(post["comments"]) >= 2:
            scored.append((diversity_score(post_view_distribution(post)), post))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_n]

# ================================================================
# 2. 그래프 — [12강 데이터시각화] Matplotlib, WordCloud
# ================================================================
# 디자인 색 (app.py 에서 카드 색에 맞춰 바꿔 씀)
IVORY = "#FFFDF8"   # 카드 바탕색과 같게
INK = "#2B2D28"
SUB = "#585B52"
CHART_LINE = "#D5D1C8"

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
    ax.spines["bottom"].set_color(CHART_LINE)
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
            colors.append(CHART_LINE)          # 강조 관점 외에는 흐리게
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

# ================================================================
# 3. 샘플 데이터 — 처음 실행할 때(저장 파일이 없을 때) 보여 줄 기록 5개
# ================================================================
SAMPLES = [
    {
        "post": dict(title="빛으로 짓는 교회", building="빛의 교회", architect="안도 다다오",
                     location="오사카", category="종교", author="나", my_view="빛",
                     tags_text="빛, 노출콘크리트, 십자가, 어둠",
                     content="벽에 뚫린 십자가 틈 하나로 공간 전체가 완성된다.\n"
                             "조명을 더한 것이 아니라 어둠을 먼저 만들고 빛을 남긴 느낌.\n"
                             "다음 스튜디오 과제에서 '빛을 빼는 설계'를 시도해 보고 싶다."),
        "comments": [
            ("민지", "빛", "고요", "오후에 십자가 빛이 바닥까지 내려오는 순간이 제일 좋았다."),
            ("준호", "재료", "매끈함", "콘크리트가 차갑지 않고 오히려 부드럽다. 거푸집 자국까지 계산된 듯."),
            ("서연", "감정", "숨", "들어가자마자 말소리가 줄어든다. 공간이 사람을 조용하게 만듦."),
            ("도윤", "동선", "꺾임", "입구에서 한 번 꺾어 들어가게 해서 빛을 늦게 만나게 한 게 핵심 같다."),
        ],
    },
    {
        "post": dict(title="걸어서 올라가는 아파트", building="8 하우스", architect="BIG",
                     location="코펜하겐", category="주거", author="나", my_view="동선",
                     tags_text="경사로, 중정, 공동주택",
                     content="자전거를 타고 10층까지 올라갈 수 있는 공동주택.\n"
                             "복도가 아니라 '골목'이 위로 이어진다는 게 신기했다."),
        "comments": [
            ("하은", "형태", "8", "위에서 보면 숫자 8. 두 중정이 생기는 매스 비틀기가 먼저 보였다."),
            ("준호", "형태", "경사", "지붕 녹지가 비스듬히 내려오는 실루엣이 인상적."),
            ("민지", "맥락", "들판", "주변이 넓은 평지라 경사 지붕이 언덕처럼 읽힌다."),
        ],
    },
    {
        "post": dict(title="태운 나무의 안쪽", building="브루더 클라우스 들판 예배당",
                     architect="페터 춤토르", location="메헤르니히", category="종교",
                     author="서연", my_view="재료", tags_text="물성, 목재, 콘크리트, 그을음",
                     content="통나무를 세워 거푸집을 만들고 콘크리트를 부은 뒤 나무를 태워 없앴다.\n"
                             "안쪽 벽에 남은 검은 나무결이 재료의 시간을 보여 준다."),
        "comments": [
            ("나", "재료", "그을음", "냄새까지 남아 있을 것 같은 벽. 재료가 곧 공간."),
            ("도윤", "빛", "구멍", "천장 구멍 하나와 벽의 작은 유리 구슬들로만 빛이 들어온다."),
            ("민지", "재료", "결", "사진으로 봐도 손으로 만지고 싶어지는 질감."),
        ],
    },
    {
        "post": dict(title="벽이 없는 학교", building="롤렉스 러닝 센터", architect="SANAA",
                     location="로잔", category="교육", author="도윤", my_view="형태",
                     tags_text="경계, 곡면, 유리, 열린공간",
                     content="바닥이 언덕처럼 오르내리면서 벽 없이 영역이 나뉜다.\n"
                             "'방'이 아니라 '지형'으로 공간을 나누는 방법."),
        "comments": [
            ("나", "동선", "산책", "어디서든 다른 곳이 보여서 길을 잃어도 괜찮은 느낌."),
            ("하은", "감정", "가벼움", "하얗고 얇아서 건물이 떠 있는 것 같았다."),
        ],
    },
    {
        "post": dict(title="골목을 닮은 집", building="", architect="",
                     location="서울 서촌", category="주거", author="나", my_view="맥락",
                     tags_text="답사, 한옥, 골목, 스케일",
                     content="서촌 답사 기록. 좁은 골목 폭과 낮은 처마가 몸에 딱 맞는 스케일.\n"
                             "새 건물들도 처마 높이를 맞추면 골목이 깨지지 않는다는 걸 봤다."),
        "comments": [
            ("준호", "맥락", "처마선", "처마 높이가 이어지는 게 골목의 리듬을 만드는 듯."),
        ],
    },
]

def ensure_sample_data():
    """저장 파일이 없으면 샘플 글을 만들어 저장한다 (이미 있으면 아무것도 안 함)"""
    if os.path.exists(DATA_FILE):
        return
    posts = []
    for sample in reversed(SAMPLES):            # 첫 번째 샘플이 맨 위에 오도록
        post = add_post(posts, **sample["post"])
        for nickname, view, word, text in sample["comments"]:
            add_comment(posts, post["id"], nickname, view, text, word)
    save_posts(posts)


# ================================================================
# 4. 화면 — Streamlit (홈 · 기록하기 · 찾아보기 · 시선 분석 · 이용 가이드)
# ================================================================
def make_favicon(size=128):
    """[PIL] 브라우저 탭 아이콘: 검은 둥근 사각형 안에 높이가 다른 흰 건물 두 동"""
    from PIL import ImageDraw
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=size * 0.24, fill="#111111")
    u = size / 32
    d.rectangle([8 * u, 8 * u, 15 * u, 24 * u], fill="#FFFFFF")      # 높은 건물
    d.rectangle([17 * u, 14 * u, 24 * u, 24 * u], fill="#FFFFFF")    # 낮은 건물
    for y in (11, 14, 17):                                             # 창문
        d.rectangle([10 * u, y * u, 13 * u, (y + 1) * u], fill="#111111")
    return img


st.set_page_config(page_title="LAYER.", page_icon=make_favicon(), layout="wide",
                   initial_sidebar_state="collapsed")

# ------------------------------------------------------------------
# ★ 메뉴 맨 아래에 표시할 내 정보 — 이 한 줄만 바꾸면 됩니다
# ------------------------------------------------------------------
STUDENT_LABEL = "20221733  김대권"

# ------------------------------------------------------------------
# 디자인 토큰
# ------------------------------------------------------------------
BG = "#FFFFFF"
SOFT = "#F5F5F4"      # 옅은 회색 카드
INK = "#111111"       # 본문 (흰 바탕 대비 18:1)
SUB = "#666666"       # 보조 글자 (흰 바탕 대비 5.7:1)
LINE = "#E8E8E6"
ACCENT = "#E5484D"    # 작은 빨간 점 (소제목 앞)

IVORY = "#FFFFFF"        # 그래프 바탕 = 카드 바탕 (INK, SUB 는 위의 화면 색을 그대로 씀)
CHART_LINE = "#DADADA"

# 사진이 없을 때 쓰는 건축 패턴 (입면 격자 · 수직 루버 · 수평 슬래브 · 사선 · 콘크리트)
PATTERNS = [
    "repeating-linear-gradient(90deg, rgba(255,255,255,.18) 0 2px, transparent 2px 30px),"
    "repeating-linear-gradient(0deg, rgba(255,255,255,.18) 0 2px, transparent 2px 36px),"
    "linear-gradient(160deg, #2E2E2E, #9C9C9C)",
    "repeating-linear-gradient(90deg, rgba(0,0,0,.25) 0 7px, transparent 7px 24px),"
    "linear-gradient(180deg, #C9C9C9, #575757)",
    "repeating-linear-gradient(0deg, rgba(255,255,255,.22) 0 4px, transparent 4px 30px),"
    "linear-gradient(120deg, #262626, #7E7E7E)",
    "repeating-linear-gradient(62deg, rgba(255,255,255,.14) 0 2px, transparent 2px 34px),"
    "linear-gradient(200deg, #D2D2D2, #474747)",
    "radial-gradient(circle at 28% 22%, rgba(255,255,255,.35), transparent 55%),"
    "linear-gradient(180deg, #8C8C88, #3A3A38)",
]

# 지도 위치 핀 (물방울 모양 + 흰 점)
PIN_SVG = ('<svg viewBox="0 0 22 30"><path d="M11 29s9-9.6 9-17A9 9 0 0 0 2 12c0 7.4 9 17 9 17z" fill="#111"/>'
           '<circle cx="11" cy="11.5" r="3.6" fill="#fff"/></svg>')


LIGHT_VIEWS = ("빛", "감정")


def build_css():
    pill_rules = []
    for i, view in enumerate(VIEW_NAMES, start=1):
        color = VIEW_COLORS[view]
        sel = f'[class*="st-key-viewpick"] [role="radiogroup"] > button:nth-of-type({i})'
        pill_rules.append(
            f'{sel}::before{{content:"";display:inline-block;flex:0 0 9px;width:9px;min-width:9px;height:9px;aspect-ratio:1;'
            f'border-radius:50%;background:{color};margin-right:7px;}}')

    css = """
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
:root { --sans:'Pretendard', 'Noto Sans KR', 'Malgun Gothic', sans-serif; }

.stApp { background:@BG@; color:@INK@; }
html, body, .stMarkdown, p, label, input, textarea, button, h1, h2, h3, h4 { font-family:var(--sans) !important; }
header[data-testid="stHeader"] { background:transparent; pointer-events:none; }   /* 투명 막대가 위쪽 메뉴 클릭을 막지 않게 */
header[data-testid="stHeader"] * { pointer-events:none !important; }
header[data-testid="stHeader"] button, header[data-testid="stHeader"] a,
header[data-testid="stHeader"] button * { pointer-events:auto !important; }
[data-testid="InputInstructions"] { display:none; }
[data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stToolbarActions"] { display:none !important; }  /* 오른쪽 위 ⋮ 숨김 */
.site-foot { margin-top:80px; padding:26px 0 0 0; border-top:1px solid @LINE@; display:flex; justify-content:space-between;
  flex-wrap:wrap; gap:10px; font-size:13px; color:@SUB@; }
.heart { display:inline-block; vertical-align:-1px; margin-right:4px; }
.one-line { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
@media (min-width: 641px) { [data-testid="stColumn"] { min-width:0; } }   /* 넓은 화면에서만: 긴 글자가 칸을 밀어내지 않게 (휴대폰은 한 줄씩 쌓임) */
section[data-testid="stSidebar"] button p { color:@INK@ !important; }   /* 메뉴 글씨는 항상 검은색 */
/* 상세: 큰 사진과 건물 정보 카드를 같은 높이로 */
.st-key-detail_cover img, .st-key-detail_cover .ph { height:440px !important; width:100% !important; object-fit:cover;
  aspect-ratio:auto !important; border-radius:16px; }
.st-key-card_info { min-height:440px; box-sizing:border-box; }
@media (max-width: 640px) { .st-key-detail_cover img, .st-key-detail_cover .ph { height:260px !important; } .st-key-card_info { min-height:0; } }
.st-key-like_on [data-testid="stIconMaterial"] { color:transparent !important; background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 28 22'%3E%3Cpath fill='%23E5484D' d='M14 22C10 18.6 0 12.6 0 6.4 0 2.8 2.9 0 6.6 0 9.8 0 12.4 1.9 14 4.4 15.6 1.9 18.2 0 21.4 0 25.1 0 28 2.8 28 6.4 28 12.6 18 18.6 14 22Z'/%3E%3C/svg%3E") center / 86% auto no-repeat; }   /* 좋아요 누른 뒤: 꽉 찬 빨간 하트 */
.st-key-like_on button, .st-key-like_off button { border-color:@LINE@ !important; }   /* 좋아요 누른 하트 */
.site-foot b { color:@INK@; font-weight:700; }
.st-key-feed_sort button { border-color:@LINE@ !important; background:#fff !important; }
.st-key-feed_sort button:is([aria-checked="true"],[data-selected="true"],[aria-pressed="true"]) { background:@INK@ !important; border-color:@INK@ !important; }
.st-key-feed_sort button:is([aria-checked="true"],[data-selected="true"],[aria-pressed="true"]), .st-key-feed_sort button:is([aria-checked="true"],[data-selected="true"],[aria-pressed="true"]) * { color:#fff !important; }
.stElementContainer:has(> iframe[height="0"]), iframe[height="0"] { display:none; }
[data-testid="stMainBlockContainer"] { max-width:1200px; padding:18px 40px 90px 40px; }

/* ===== 한국어 줄바꿈: 단어 중간에서 끊기지 않게 ===== */
html, body, p, span, div, label, li, a { word-break:keep-all !important; overflow-wrap:break-word !important; }
p, .lead, .desc { text-wrap:pretty; }
h1, h2, h3, .hero-title, .sec-title, .page-title { text-wrap:balance; }

/* ===== 글자 ===== */
h1, h2, h3, h4 { color:@INK@ !important; font-weight:700 !important; letter-spacing:-0.025em; }
.hero-title { font-size:clamp(36px, 5vw, 60px); font-weight:600; line-height:1.18; letter-spacing:-0.04em; text-align:center; margin:0; color:@INK@; }
.hpill { display:inline-block; width:1.7em; height:0.92em; border-radius:999px; vertical-align:-0.06em; margin:0 0.12em;
  background-size:cover !important; background-position:center !important; box-shadow:0 2px 8px rgba(0,0,0,.15); }
.lead { font-size:16.5px; line-height:1.7; color:@SUB@; text-align:center; max-width:560px; margin:18px auto 0 auto; }
.badge-top { display:flex; justify-content:center; }
.badge-top span { display:inline-flex; align-items:center; gap:8px; padding:6px 14px; border-radius:999px; background:@SOFT@;
  font-size:13px; font-weight:600; color:@INK@; }
.badge-top span i { width:8px; height:8px; border-radius:50%; background:@ACCENT@; }
.eyebrow { font-size:13px; font-weight:600; color:@ACCENT@; display:flex; align-items:center; gap:8px; }
.eyebrow::before { content:""; width:6px; height:6px; border-radius:50%; background:@ACCENT@; }
.sec-title { font-size:clamp(28px, 3.2vw, 40px); font-weight:600; line-height:1.25; letter-spacing:-0.035em; color:@INK@; margin:10px 0 0 0; }
.page-title { font-size:clamp(30px, 3.5vw, 44px); font-weight:600; line-height:1.2; letter-spacing:-0.035em; color:@INK@; margin:0; }
.page-sub { font-size:16px; color:@SUB@; margin-top:10px; line-height:1.65; }
.desc { font-size:15.5px; line-height:1.8; color:@SUB@; }
.num { font-size:1.16em; line-height:1; vertical-align:-0.04em; margin-right:1px; }
.card-title { font-size:17px; font-weight:600; color:@INK@; letter-spacing:-0.01em; line-height:1.4; }
.meta { font-size:14px; color:@SUB@; line-height:1.6; }
.body { font-size:17px; line-height:1.95; white-space:pre-wrap; color:@INK@; max-width:68ch; }
.gap { height:18px; } .gap-m { height:44px; } .gap-l { height:90px; }

/* ===== 위쪽 가로 메뉴 ===== */
.st-key-topnav { padding:6px 0 14px max(0px, calc(170px - (100vw - 1200px) / 2)); border-bottom:1px solid @LINE@; }
.st-key-topnav [data-testid="stMarkdownContainer"], .st-key-topnav [data-testid="stMarkdownContainer"] > div { margin:0 !important; }
.st-key-topnav .stButton { margin:0; }
.st-key-top_cta button { min-height:44px; padding:0 22px !important; }
.logo { display:flex; align-items:center; gap:10px; font-size:19px; font-weight:700; letter-spacing:-0.01em; color:@INK@; }
.logo svg { flex:0 0 30px; display:block; }
.logo i { font-style:normal; width:30px; height:30px; border-radius:9px; background:@INK@; color:#fff; display:flex;
  align-items:center; justify-content:center; font-size:13px; font-weight:800; }

/* ===== 검색 카드 ===== */
.st-key-searchbar { max-width:820px; margin:30px auto 0 auto; background:#fff; border:1px solid @LINE@; border-radius:22px;
  padding:14px 16px 14px 22px !important; box-shadow:0 14px 40px rgba(0,0,0,.08); }
.st-key-searchbar label p { font-size:12.5px !important; color:@SUB@ !important; }
.st-key-searchbar .stTextInput input, .st-key-searchbar [data-baseweb="select"] > div { background:@SOFT@ !important; border:none !important; }
.st-key-searchbar .stTextInput > div > div, .st-key-searchbar [data-baseweb="select"] > div {
  height:40px !important; min-height:40px !important; box-sizing:border-box; border-radius:12px !important; }
.st-key-searchbar .stTextInput input { height:38px !important; padding-top:0 !important; padding-bottom:0 !important; }
.st-key-searchgo { align-items:center; }
.st-key-searchgo .stButton button { width:40px !important; height:40px; min-height:40px; padding:0 !important; border-radius:50% !important;
  background:@INK@ !important; color:#fff !important; border:none !important; }
.st-key-searchgo .stButton button:hover { background:#333 !important; }
.st-key-searchgo .stButton button p, .st-key-searchgo .stButton button [data-testid="stMarkdownContainer"] { display:none !important; }
.st-key-searchgo .stButton button > div, .st-key-searchgo .stButton button span { display:flex !important; align-items:center;
  justify-content:center; gap:0 !important; margin:0 !important; padding:0 !important; width:100%; height:100%; line-height:1 !important; }
.st-key-searchgo .stButton button [data-testid="stIconMaterial"] { color:#fff !important; font-size:22px !important; margin:0 !important; }

/* ===== 지도 영역 ===== */
.mapzone { position:relative; width:100%; aspect-ratio:1800 / 840; margin-top:26px; }   /* 이미지와 같은 비율 → 핀이 옥상에 정확히 */
.mapzone::before { content:""; position:absolute; inset:0; background:var(--map) center / 100% 100% no-repeat;
  -webkit-mask-image:radial-gradient(ellipse 64% 62% at center, #000 42%, transparent 100%);
          mask-image:radial-gradient(ellipse 64% 62% at center, #000 42%, transparent 100%); }
/* 위치 핀 (누르면 그 기록으로) — 핀 끝이 좌표에 꽂히도록 */
.pin { position:absolute; width:18px; height:25px; margin:-25px 0 0 -9px; z-index:1; display:block;
  filter:drop-shadow(0 3px 4px rgba(0,0,0,.28)); transition:transform .15s ease; transform-origin:50% 100%; }
.pin svg { width:18px; height:25px; display:block; }
.pin::after { content:""; position:absolute; left:50%; bottom:-3px; width:12px; height:4px; margin-left:-6px; border-radius:50%;
  background:rgba(0,0,0,.18); filter:blur(1.2px); }
.pin:hover { transform:scale(1.18); }
/* 가운데 카드 (마커에서 튀어나온 말풍선처럼) */
.feature { position:absolute; left:50%; top:47%; transform:translate(-50%,-50%); width:270px; background:#fff; border-radius:16px;
  padding:10px 10px 12px 10px; box-shadow:0 18px 44px rgba(0,0,0,.16); text-decoration:none !important; color:@INK@ !important; z-index:3; }
.feature .img { height:150px; border-radius:11px; background-size:cover !important; background-position:center !important; position:relative; }
.feature .img em { position:absolute; top:8px; right:8px; font-style:normal; font-size:10.5px; font-weight:600; background:#fff;
  padding:2px 9px; border-radius:999px; color:@INK@; }
.feature b { display:block; font-size:15px; font-weight:700; margin:11px 2px 3px 2px; letter-spacing:-0.01em; }
.feature .loc, .feature .facts span { display:flex; align-items:center; gap:4px; font-size:12px; color:@SUB@; }
.feature .loc { margin:0 2px; }
.feature svg { width:13px; height:13px; flex:0 0 13px; stroke:@SUB@; fill:none; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
.feature .facts { display:flex; gap:12px; margin:9px 2px 0 2px; }
.feature .sep { height:1px; background:@LINE@; margin:11px 2px 10px 2px; }
.feature .row { display:flex; justify-content:space-between; align-items:center; margin:0 2px; }
.feature .price { font-size:15px; font-weight:700; color:@INK@; }
.feature .price em { font-style:normal; font-size:12px; font-weight:600; color:#1F8460; margin-left:2px; }
.feature .go { background:@INK@; color:#fff; padding:6px 14px; border-radius:999px; font-size:12px; font-weight:600; }
/* 카드 아래 위치 핀 (카드가 이 지점에서 튀어나온 말풍선처럼) */
.cluster { position:absolute; width:22px; height:30px; margin:-30px 0 0 -11px; z-index:2;
  filter:drop-shadow(0 4px 6px rgba(0,0,0,.25)); }
.cluster svg { width:22px; height:30px; display:block; }   /* 가운데 카드용 핀은 조금 더 크게 */
.cluster::after { content:""; position:absolute; left:50%; bottom:-4px; width:14px; height:5px; margin-left:-7px; border-radius:50%;
  background:rgba(0,0,0,.18); filter:blur(1.5px); }
@media (prefers-reduced-motion: reduce) { .pin { transition:none; } }
@media (max-width: 700px) { .mapzone { aspect-ratio:auto; height:460px; } .mapzone::before { background-size:cover; } }

/* ===== 숫자 줄 ===== */
.stats-row { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:18px 24px;
  padding:30px 4px; border-top:1px solid @LINE@; border-bottom:1px solid @LINE@; }
.stats-row div { display:flex; align-items:center; gap:12px; }
.stats-row b { font-size:clamp(30px, 3.4vw, 42px); font-weight:600; letter-spacing:-0.03em; color:@INK@; }
.stats-row span { font-size:12px; color:@SUB@; line-height:1.35; text-transform:uppercase; letter-spacing:.03em; }
@media (max-width: 700px) { .stats-row { display:grid; grid-template-columns:repeat(2, 1fr); } }

/* ===== 카드 ===== */
div[class*="st-key-card"] { background:#fff; border:1px solid @LINE@; border-radius:22px; padding:22px 24px !important; }
div[class*="st-key-soft"] { background:@SOFT@; border-radius:22px; padding:22px 24px !important; }
/* 카드는 그림자만 바뀐다 (움직이면 사진 확대 창이 카드 안에 갇혀 깜빡이므로 transform 은 쓰지 않음) */
div[class*="st-key-tile"] { background:#fff; border:1px solid @LINE@; border-radius:22px; padding:14px 14px 18px 14px !important;
  transition:box-shadow .2s ease, border-color .2s ease; }
div[class*="st-key-tile"]:hover { box-shadow:0 16px 36px rgba(0,0,0,.09); border-color:#D8D8D5; }
.stImage img { border-radius:16px; }
.ph { width:100%; border-radius:16px; display:flex; align-items:flex-end; padding:16px; color:#fff; font-size:16px; font-weight:600; }
.big { font-size:46px; font-weight:600; letter-spacing:-0.03em; line-height:1; color:@INK@; }
.st-key-soft_views, .st-key-soft_score { min-height:250px; justify-content:space-between; gap:18px !important; }
.st-key-soft_views { justify-content:space-between !important; }
.st-key-soft_views .card-title { min-height:40px; display:flex; align-items:center; }   /* 옆 카드의 아이콘 줄과 같은 높이 */
.soft-head { display:flex; align-items:center; gap:12px; }
.soft-head i { font-style:normal; flex:0 0 40px; height:40px; border-radius:12px; background:@INK@; color:#fff; display:flex;
  align-items:center; justify-content:center; font-size:16px; }
.soft-head b { font-size:17px; font-weight:600; }
.chipgrid { display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; }
.chipgrid .view { justify-content:center; background:#FFFFFF; padding:8px 4px; border-radius:12px; }
/* 예전 모양: 칸 없이 점 + 글자, 3칸씩 고르게 */
/* 예전 모양(점 + 글자) — 카드 폭을 3등분해서 칸마다 정가운데 */
.chipgrid.plain { grid-template-columns:repeat(3, 1fr); gap:22px 0; padding:4px 0; }
.chipgrid.plain .view { justify-content:center; background:transparent; padding:0; border-radius:0; font-size:16px; gap:7px; }
.chipgrid.plain .view i { width:10px; height:10px; }
.score-row { display:flex; align-items:flex-end; gap:14px; }
.score-row .big { font-size:52px; }
.score-row small { font-size:14px; color:@SUB@; padding-bottom:8px; }
.score-row .seg { flex:1; margin:0 0 14px 0; height:10px; }
.stack { position:relative; height:132px; width:226px; margin-left:auto; }
.stack div { position:absolute; width:150px; height:105px; border-radius:14px; border:3px solid #fff; box-shadow:0 8px 20px rgba(0,0,0,.18);
  background-size:cover !important; background-position:center !important; }

/* 시선 분석 요약 칸 */
.mini-stats { display:grid; grid-template-columns:repeat(3, 1fr); gap:10px; margin-top:6px; }
.mini-stats > div { background:@SOFT@; border-radius:14px; padding:14px 14px 12px 14px; display:flex; flex-direction:column; gap:6px; }
.mini-stats small { font-size:12.5px; color:@SUB@; }
.mini-stats b { font-weight:600; display:flex; flex-wrap:wrap; gap:4px; align-items:center; min-height:26px; }
.mini-stats b .view { background:#fff; }
.mini-stats b.num { font-size:24px; letter-spacing:-0.02em; }
.mini-stats em { font-style:normal; font-size:12.5px; color:@SUB@; }
.top-words { margin-top:6px; background:@SOFT@; border-radius:14px; padding:14px 16px; }
.top-words small { display:block; font-size:12.5px; color:@SUB@; margin-bottom:8px; }
.tw { display:flex; align-items:center; gap:12px; padding:5px 0; font-size:14.5px; }
.tw .r { flex:0 0 20px; height:20px; border-radius:6px; background:@INK@; color:#fff; font-size:11.5px; font-weight:700;
  display:flex; align-items:center; justify-content:center; }
.tw .w { flex:0 0 96px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.tw .bar { flex:1; height:8px; border-radius:999px; background:#E6E6E3; overflow:hidden; }
.tw .bar i { display:block; height:100%; border-radius:999px; background:@INK@; }
.tw .c { flex:0 0 24px; text-align:right; color:@SUB@; font-size:13px; }

/* 시선 분석: 같은 줄의 두 카드는 높이를 맞춘다 */
.st-key-card_all, .st-key-card_debate { min-height:500px; }
.st-key-card_me, .st-key-card_words { min-height:580px; }

/* 시선이 가장 갈린 건물 — 순위 목록 (줄 전체를 누르면 그 기록으로) */
.rank { display:block; padding:16px 0; margin:0; border-radius:0; text-decoration:none !important; color:@INK@ !important;
  transition:background .15s; }
.rank + .rank { border-top:1px solid @LINE@; }
.rank:hover .tt b { text-decoration:underline; }
.rank:hover .th { box-shadow:0 0 0 2px @INK@; }
.rk-top { display:flex; align-items:center; gap:12px; }
.rk { flex:0 0 26px; height:26px; border-radius:8px; background:@INK@; color:#fff; font-size:13px; font-weight:700;
  display:flex; align-items:center; justify-content:center; }
.th { flex:0 0 46px; height:46px; border-radius:12px; background-size:cover !important; background-position:center !important; }
.tt { flex:1; min-width:0; display:flex; flex-direction:column; }
.tt b { font-size:15.5px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.tt small, .sc small { font-size:12.5px; color:@SUB@; }
.sc { display:flex; flex-direction:column; align-items:flex-end; }
.sc b { font-size:26px; font-weight:600; letter-spacing:-0.02em; line-height:1; }
.seg { display:flex; gap:3px; height:8px; margin:14px 0 8px 0; }
.seg div { border-radius:999px; }
.leg { display:flex; flex-wrap:wrap; gap:4px 14px; font-size:12.5px; color:@SUB@; }
.leg i { display:inline-block; width:7px; height:7px; border-radius:50%; margin-right:5px; vertical-align:1px; }

/* 관점 블록 · 배지 · 태그 · 정보 줄 */
.vtiles { display:flex; gap:6px; height:120px; }
.vtiles.sm { height:70px; }
.vt { border-radius:14px; padding:10px 12px; display:flex; flex-direction:column; justify-content:space-between; min-width:52px; }
.vt b { font-size:20px; font-weight:600; } .vtiles.sm .vt b { font-size:15px; }
.vt span { font-size:12.5px; font-weight:600; }
.empty { display:flex; align-items:center; justify-content:center; min-height:90px; border-radius:16px; background:@SOFT@;
  color:@SUB@; font-size:14px; text-align:center; padding:14px; }
.view { display:inline-flex; align-items:center; gap:6px; padding:3px 11px; border-radius:999px; font-size:13px; font-weight:500;
  color:@INK@; background:@SOFT@; vertical-align:middle; white-space:nowrap; }
.view i { width:8px; height:8px; border-radius:50%; display:inline-block; }
.tag { display:inline-block; padding:4px 12px; margin:0 6px 6px 0; border-radius:999px; font-size:13px; color:@SUB@; background:@SOFT@; }
.info-row { display:flex; justify-content:space-between; gap:16px; padding:11px 0; border-bottom:1px solid @LINE@; font-size:15px; }
.info-row span:first-child { color:@SUB@; white-space:nowrap; }
.notice { background:@SOFT@; border-radius:16px; padding:14px 18px; font-size:14px; line-height:1.75; color:@SUB@; }
.notice b { color:@INK@; }
.feat-row { display:flex; gap:14px; align-items:flex-start; }
.feat-row > i { font-style:normal; flex:0 0 42px; height:42px; border-radius:12px; background:@INK@; color:#fff; display:flex;
  align-items:center; justify-content:center; font-size:17px; }
.step { display:flex; gap:16px; padding:18px 0; border-bottom:1px solid @LINE@; }
.step > i { font-style:normal; flex:0 0 32px; height:32px; border-radius:50%; background:@INK@; color:#fff; display:flex;
  align-items:center; justify-content:center; font-size:15px; margin-top:-2px; font-weight:700; }
.step b { font-size:17px; } .step p { margin:4px 0 0 0; font-size:15px; color:@SUB@; line-height:1.7; text-wrap:balance; }
.cmt { display:flex; gap:14px; padding:16px 0; border-bottom:1px solid @LINE@; }
.cmt > i { font-style:normal; flex:0 0 40px; height:40px; border-radius:50%; background:@SOFT@; color:@INK@; display:flex;
  align-items:center; justify-content:center; font-weight:700; }
.cmt p { margin:6px 0 0 0; font-size:15.5px; line-height:1.7; }

/* ===== 버튼 · 입력 ===== */
.stButton>button, .stFormSubmitButton>button { border-radius:999px; min-height:44px; padding:0 20px; font-weight:600;
  border:1px solid @LINE@; background:#fff; color:@INK@; }
.stButton>button:hover, .stFormSubmitButton>button:hover { border-color:@INK@; color:@INK@; background:#fff; }
.stButton>button[kind^="primary"], .stFormSubmitButton>button[kind^="primary"] { background:@INK@; color:#fff; border-color:@INK@; }
.stButton>button[kind^="primary"]:hover, .stFormSubmitButton>button[kind^="primary"]:hover { background:#333; color:#fff; }
.stButton>button[kind="tertiary"] { border:none; background:transparent; min-height:30px; padding:0; color:@SUB@; }
.stButton>button[kind="tertiary"]:hover { color:@INK@; text-decoration:underline; }
button:focus-visible { outline:3px solid #2F6CA8 !important; outline-offset:2px; }
.stTextInput input, .stTextArea textarea { background:#fff; border-radius:12px; font-size:16px; }
div[data-testid="stForm"] { border:none; padding:0; }
[role="radiogroup"] > button[data-variant="pills"] { border-radius:999px; min-height:38px; background:#fff; border-color:@LINE@; }
[role="radiogroup"] > button[data-variant="pills"][aria-checked="true"] { background:@INK@; border-color:@INK@; }
[role="radiogroup"] > button[data-variant="pills"][aria-checked="true"] p { color:#fff; font-weight:600; }

/* ===== 사진 올리기: 점선 드래그 & 드롭 칸 ===== */
[data-testid="stFileUploaderDropzone"] { display:flex; flex-direction:column; align-items:center; justify-content:center;
  gap:12px; min-height:210px; padding:28px 20px !important; border:2px dashed #BDBDBD !important; border-radius:18px !important;
  background:#FAFAFA !important; text-align:center; cursor:pointer; transition:border-color .2s, background .2s; }
[data-testid="stFileUploaderDropzone"]:hover { border-color:@INK@ !important; background:#F3F3F3 !important; }
[data-testid="stFileUploaderDropzone"]::before { content:"📷"; font-size:34px; line-height:1; }
[data-testid="stFileUploaderDropzone"] button { order:2; border-radius:999px !important; border:none !important;
  background:@INK@ !important; min-height:42px; padding:0 20px !important; }
[data-testid="stFileUploaderDropzone"] button p { font-size:0 !important; }
[data-testid="stFileUploaderDropzone"] button p::after { content:"내 컴퓨터에서 찾기"; font-size:15px; font-weight:600; color:#fff; }
[data-testid="stFileUploaderDropzone"] button [data-testid="stIconMaterial"] { color:#fff !important; }
[data-testid="stFileUploaderDropzoneInstructions"], [data-testid="stFileUploaderDropzoneInstructions"] div { order:3; width:100%; }
[data-testid="stFileUploaderDropzoneInstructions"] span { font-size:0 !important; white-space:normal !important; display:block; }
[data-testid="stFileUploaderDropzoneInstructions"] span::before { content:"버튼을 누르거나, 사진을 이곳에 끌어다 놓으세요 (드래그 & 드롭)";
  display:block; font-size:14.5px; color:#2F5FA8; font-weight:500; margin-bottom:6px; line-height:1.5; }
[data-testid="stFileUploaderDropzoneInstructions"] span::after { content:"JPG · PNG · WEBP  |  여러 장 가능  |  파일 1개당 최대 200MB";
  display:block; font-size:13px; color:@SUB@; line-height:1.5; }
.upload-note { font-size:13px; color:#B03A2E; line-height:1.6; margin-top:8px; }

/* ===== 왼쪽 메뉴 (☰ MENU 로 열고 닫기) ===== */
section[data-testid="stSidebar"] { background:#fff; border-right:1px solid @LINE@; }
section[data-testid="stSidebar"] > div { background:transparent; }
section[data-testid="stSidebar"] > [data-testid="stSidebarContent"] { background:#fff !important; }
[data-testid="stSidebarResizeHandle"] { display:none; }
[data-testid="stSidebarContent"] { padding:0 !important; display:flex; flex-direction:column; height:100vh; }
[data-testid="stSidebarHeader"] { height:0 !important; min-height:0 !important; padding:0 !important; margin:0 !important; }
[data-testid="stSidebarHeader"] [data-testid="stLogoSpacer"] { display:none; }
[data-testid="stSidebarUserContent"] { padding:84px 20px 20px 20px !important; flex:1; display:flex; flex-direction:column; min-height:0; }
[data-testid="stSidebarUserContent"] > div { flex:1; display:flex; flex-direction:column; }
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { flex:1; gap:2px; }
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] > div:last-child { margin-top:auto; }
[data-testid="stSidebarUserContent"] [data-testid="stMarkdownContainer"] { margin-bottom:0 !important; }
[data-testid="stSidebarUserContent"] .stButton>button { justify-content:flex-start; border:none; background:transparent; min-height:48px;
  padding:0 14px; border-radius:14px; font-size:15px; font-weight:500; color:@INK@; }
[data-testid="stSidebarUserContent"] .stButton>button > div { width:100%; justify-content:flex-start; }
[data-testid="stSidebarUserContent"] .stButton>button:hover { background:@SOFT@; }
[data-testid="stSidebarUserContent"] .stButton>button[kind^="primary"] { background:@SOFT@; color:@INK@; font-weight:700; }
.side-title { font-size:12px; font-weight:600; color:@SUB@; letter-spacing:.08em; margin:0 0 10px 14px; }
.side-foot { border-top:1px solid @LINE@; padding:16px 14px 4px 14px; font-size:14px; font-weight:600; color:@INK@; }
.side-foot small { display:block; font-size:12px; font-weight:400; color:@SUB@; margin-top:2px; }

/* ===== ☰ MENU 버튼 (열려 있을 때도, 닫혀 있을 때도 같은 자리) ===== */
[data-testid="stSidebarCollapseButton"] { display:flex !important; visibility:visible !important; opacity:1 !important;
  position:fixed !important; top:16px; left:18px; z-index:1001; }
[data-testid="stExpandSidebarButton"] { position:fixed !important; top:16px !important; left:18px !important; z-index:1001; }
[data-testid="stSidebarCollapseButton"] button, button[data-testid="stExpandSidebarButton"] {
  display:inline-flex !important; align-items:center; justify-content:center; width:auto !important; height:38px !important;
  min-width:104px; padding:0 16px !important; border-radius:999px !important; background:@SOFT@ !important;
  border:1px solid @LINE@ !important; }
[data-testid="stSidebarCollapseButton"] button:hover, button[data-testid="stExpandSidebarButton"]:hover { background:#ECECEA !important; }
[data-testid="stSidebarCollapseButton"] button > span, button[data-testid="stExpandSidebarButton"] > span { display:none !important; }
[data-testid="stSidebarCollapseButton"] button::after, button[data-testid="stExpandSidebarButton"]::after {
  content:"☰  MENU"; white-space:pre; font-size:12.5px; font-weight:600; letter-spacing:.14em; color:@INK@; }
@media (max-width: 640px) { [data-testid="stMainBlockContainer"] { padding:76px 16px 60px 16px; } .st-key-topnav { padding-left:0; } }

@PILLS@
</style>
"""
    tokens = {"BG": BG, "SOFT": SOFT, "INK": INK, "SUB": SUB, "LINE": LINE, "ACCENT": ACCENT,
              "PILLS": "\n".join(pill_rules)}
    for key, value in tokens.items():
        css = css.replace(f"@{key}@", value)
    return css


st.markdown(build_css(), unsafe_allow_html=True)

# 크롬 자동 번역이 '맥락'을 '요소'처럼 다른 단어로 바꾸지 않도록 페이지에 '번역하지 말 것' 표시를 단다
import streamlit.components.v1 as components
components.html("""<script>
const d = window.parent.document;
d.documentElement.setAttribute('translate', 'no');
d.documentElement.classList.add('notranslate');
if (!d.querySelector('meta[name="google"]')) {
  const m = d.createElement('meta'); m.name = 'google'; m.content = 'notranslate'; d.head.appendChild(m);
}
</script>""", height=0)

# ------------------------------------------------------------------
# 상태 관리
# ------------------------------------------------------------------
st.session_state.setdefault("page", "FEED")
st.session_state.setdefault("post_id", None)
st.session_state.setdefault("form_round", 0)
st.session_state.setdefault("liked", set())      # 이번 접속에서 좋아요 누른 기록 번호

# 화면이 바뀔 때마다 파일에서 새로 읽는다.
# → 링크로 여러 사람이 동시에 접속해도 다른 사람이 방금 남긴 글·시선이 보이고,
#   내가 저장할 때 다른 사람의 시선을 덮어쓰지 않는다.
ensure_sample_data()          # 처음 실행이면 샘플 글 5개를 만들어 둔다
posts = load_posts()

# 지도 위 핀·카드를 누르면 주소 끝에 ?post=번호 가 붙어서 들어온다 → 그 기록으로 이동
if "post" in st.query_params:
    try:
        st.session_state.page = "DETAIL"
        st.session_state.post_id = int(st.query_params["post"])
    except ValueError:
        pass
    st.query_params.clear()


def commit(message=None):
    save_posts(posts)
    if message:
        st.session_state.flash = message


def go(page, post_id=None):
    st.session_state.page = page
    st.session_state.post_id = post_id
    st.session_state.nav_seq = st.session_state.get("nav_seq", 0) + 1   # 화면이 바뀌었다는 표시 → 맨 위로


def esc(text):
    return html.escape(str(text))


@st.cache_data(show_spinner=False)
def word_cloud_png(items):
    """워드클라우드를 PNG로 만들어 저장해 둔다. 단어가 그대로면 다시 그리지 않아 화면이 바로 뜬다."""
    fig = word_cloud(dict(items))
    if fig is None:
        return None
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


def show_fig(fig):
    st.pyplot(fig, width="stretch")
    plt.close(fig)


@st.cache_data(show_spinner=False)
def map_data_uri(width=1800, height=840, seed=11):
    """[PIL] 흰 건축 모형처럼 보이는 도시를 비스듬히(아이소메트릭) 내려다본 지도 이미지를 직접 그린다.
    - 판상·타워(셋백)·ㄷ자·중정형 건물, 층마다 창문 격자, 옥상 테두리
    - 길가의 흰 가로수, 곡선 산책로가 있는 광장
    - 건물과 나무가 바닥에 드리우는 부드러운 그림자
    - 두 배 크기로 그린 뒤 줄여서 선을 부드럽게
    돌려주는 값: (이미지 문자열, 핀을 꽂을 수 있는 옥상 위치 목록)"""
    import math
    import random
    from PIL import ImageDraw, ImageFilter
    rnd = random.Random(seed)
    S = 2
    W, H = width * S, height * S
    img = Image.new("RGB", (W, H), "#E8E4DF")                    # 바닥 (따뜻한 회백색)
    d = ImageDraw.Draw(img)
    u = 15 * S
    c30, s30 = math.cos(math.radians(30)), math.sin(math.radians(30))
    ox, oy = W * 0.5, -H * 0.62

    def P(x, y, z=0):
        return ((x - y) * c30 * u + ox, (x + y) * s30 * u - z * u + oy)

    BLOCK, STREET = 13, 4
    items, plazas = [], []
    for bi in range(-3, 10):
        for bj in range(-3, 10):
            x0, y0 = bi * (BLOCK + STREET), bj * (BLOCK + STREET)
            # 보도 (블록 바닥) + 경계선
            d.polygon([P(x0 - .6, y0 - .6), P(x0 + BLOCK + .6, y0 - .6), P(x0 + BLOCK + .6, y0 + BLOCK + .6), P(x0 - .6, y0 + BLOCK + .6)],
                      fill="#EEEAE5")                                             # 보도
            # 가로수 (블록 바깥쪽 두 변)
            for t in range(1, BLOCK, 3):
                if rnd.random() < .7: items.append(("tree", x0 + t, y0 + BLOCK + 1.6, rnd.uniform(.75, 1.0)))
                if rnd.random() < .7: items.append(("tree", x0 + BLOCK + 1.6, y0 + t, rnd.uniform(.75, 1.0)))
            if False:                                 # (광장 없음 — 모든 블록을 건물로 채움)
                plazas.append((x0, y0))
                for _ in range(5):
                    items.append(("tree", x0 + rnd.uniform(1.5, BLOCK - 1.5), y0 + rnd.uniform(1.5, BLOCK - 1.5), rnd.uniform(.8, 1.15)))
                continue
            if rnd.random() < .18:                    # 가끔 ㄷ자 / 중정형
                h = rnd.choice([2.5, 3, 4, 5])
                items.append(("box", x0, y0, BLOCK, 3.6, 0, h))
                items.append(("box", x0, y0 + 3.6, 3.6, BLOCK - 3.6, 0, h + rnd.choice([0, 1, 2])))
                items.append(("box", x0 + 3.6, y0 + BLOCK - 3.6, BLOCK - 3.6, 3.6, 0, h + rnd.choice([0, 1])))
                continue

            # 블록을 크기가 제각각인 필지로 나누기 (길게 자르기를 몇 번 반복)
            lots = [(x0, y0, BLOCK, BLOCK)]
            for _ in range(rnd.randint(1, 4)):
                lots.sort(key=lambda r: r[2] * r[3], reverse=True)
                lx, ly, lw, ld = lots.pop(0)          # 가장 큰 필지를 둘로
                if max(lw, ld) < 5:
                    lots.append((lx, ly, lw, ld))
                    break
                if lw >= ld:
                    c = rnd.uniform(.3, .7) * lw
                    lots += [(lx, ly, c, ld), (lx + c, ly, lw - c, ld)]
                else:
                    c = rnd.uniform(.3, .7) * ld
                    lots += [(lx, ly, lw, c), (lx, ly + c, lw, ld - c)]

            for (lx, ly, lw, ld) in lots:
                g = .45                                # 건물 사이 틈
                bx, by, bw, bd = lx + g, ly + g, lw - 2 * g, ld - 2 * g
                if bw < 1.5 or bd < 1.5:
                    continue
                roll = rnd.random()                    # 높이 단계: 저층 / 중층 / 고층 / 타워
                if roll < .35:
                    h = rnd.uniform(1.2, 3.0)
                elif roll < .72:
                    h = rnd.uniform(3.5, 7.0)
                elif roll < .92:
                    h = rnd.uniform(8.0, 13.0)
                else:
                    h = rnd.uniform(15.0, 22.0)
                if h > 9 and bw > 3.5 and bd > 3.5 and rnd.random() < .6:
                    podium = rnd.uniform(1.5, 3.0)     # 저층부(포디움) 위에 타워
                    items.append(("box", bx, by, bw, bd, 0, podium))
                    tw, td = bw * rnd.uniform(.45, .7), bd * rnd.uniform(.45, .7)
                    tx, ty = bx + rnd.uniform(0, bw - tw), by + rnd.uniform(0, bd - td)
                    items.append(("box", tx, ty, tw, td, podium, h))
                    if rnd.random() < .5:              # 꼭대기 셋백
                        items.append(("box", tx + .5, ty + .5, tw - 1, td - 1, h, h + rnd.uniform(.8, 1.6)))
                else:
                    items.append(("box", bx, by, bw, bd, 0, h))
                    if h > 4 and bw > 2.6 and bd > 2.6 and rnd.random() < .45:   # 계단식 셋백
                        sw, sd = bw * rnd.uniform(.5, .8), bd * rnd.uniform(.5, .8)
                        items.append(("box", bx + (bw - sw) / 2, by + (bd - sd) / 2, sw, sd, h, h + rnd.uniform(1, 2.5)))

    # 광장 곡선 산책로
    for (x0, y0) in plazas:
        cx, cy = x0 + BLOCK / 2, y0 + BLOCK / 2
        for r in (2.2, 4.6):
            pts = [P(cx + r * math.cos(t / 40 * 2 * math.pi), cy + r * math.sin(t / 40 * 2 * math.pi)) for t in range(41)]
            d.line(pts, fill="#DCD8D2", width=S)
        d.line([P(x0, cy), P(x0 + BLOCK, cy)], fill="#DCD8D2", width=S)
        d.line([P(cx, y0), P(cx, y0 + BLOCK)], fill="#DCD8D2", width=S)

    # 그림자 (건물 + 나무) — 바닥에 칠하고 흐리게
    def hull(points):
        pts = sorted(set(points))
        def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
        lo, up = [], []
        for p in pts:
            while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
            lo.append(p)
        for p in reversed(pts):
            while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
            up.append(p)
        return lo[:-1] + up[:-1]
    shade = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shade)
    SX, SY = 0.85, 0.30
    for it in items:
        if it[0] == "box" and it[5] == 0:
            _, x, y, w, dp, z0, z1 = it
            foot = [(x, y), (x + w, y), (x + w, y + dp), (x, y + dp)]
            sd.polygon(hull([P(a, b) for a, b in foot + [(a + z1 * SX, b + z1 * SY) for a, b in foot]]), fill=175)
        elif it[0] == "tree":
            _, x, y, r = it
            cx, cy = P(x + 1.4 * SX, y + 1.4 * SY)
            sd.ellipse([cx - r * u * .9, cy - r * u * .5, cx + r * u * .9, cy + r * u * .5], fill=130)
    shade = shade.filter(ImageFilter.GaussianBlur(5 * S))
    img.paste(Image.new("RGB", (W, H), "#A9ABB1"), (0, 0), shade)       # 그림자 (푸른 회색)
    d = ImageDraw.Draw(img)

    def quad(a, b, c, e, fill):                        # 외곽선 없이 면의 명암만으로
        d.polygon([a, b, c, e], fill=fill)

    def windows(x, y, w, dp, z0, z1, face):
        floors = int((z1 - z0) / 0.9)
        if floors < 2: return
        for f in range(floors):
            za, zb = z0 + f * .9 + .28, z0 + f * .9 + .7
            if face == "L":       # +y 면, x 방향으로 배열
                n = int(w / .8)
                for i in range(n):
                    xa = x + (w - n * .8) / 2 + i * .8 + .2
                    d.polygon([P(xa, y + dp, za), P(xa + .4, y + dp, za), P(xa + .4, y + dp, zb), P(xa, y + dp, zb)], fill="#D7D2CC")
            else:                 # +x 면, y 방향으로 배열
                n = int(dp / .8)
                for i in range(n):
                    ya = y + (dp - n * .8) / 2 + i * .8 + .2
                    d.polygon([P(x + w, ya, za), P(x + w, ya + .4, za), P(x + w, ya + .4, zb), P(x + w, ya, zb)], fill="#A6A9B0")

    def key(it):
        if it[0] == "box":
            _, x, y, w, dp, z0, z1 = it
            return (x + w / 2 + y + dp / 2, z0)
        return (it[1] + it[2] + .5, 0)
    id_map = Image.new("I", (W, H), 0)            # 화면의 각 점에 '맨 앞에 보이는 건물 번호'를 기록
    idd = ImageDraw.Draw(id_map)
    roofs = []                                    # (번호, 옥상 중심 x, y, 높이)
    for it in sorted(items, key=key):
        if it[0] == "tree":
            _, x, y, r = it
            cx, cy = P(x, y, 0)
            d.line([(cx, cy), (cx, cy - .9 * u)], fill="#B9B6B2", width=S)
            top = cy - (0.9 + r) * u
            d.ellipse([cx - r * u, top - r * u * .9, cx + r * u, top + r * u * .9], fill="#C8C9CD")          # 나무 그늘 쪽
            d.ellipse([cx - r * u * .95, top - r * u * .88, cx + r * u * .45, top + r * u * .45], fill="#F1EEEA")  # 빛 받는 쪽
            d.ellipse([cx - r * u * .55, top - r * u * .3, cx + r * u * .2, top + r * u * .55], fill="#E2DFDA")   # 부드러운 중간톤
            idd.ellipse([cx - r * u, top - r * u * .9, cx + r * u, top + r * u * .9], fill=0)
            continue
        _, x, y, w, dp, z0, z1 = it
        n = len(roofs) + 1
        for poly in ([P(x + w, y, z0), P(x + w, y + dp, z0), P(x + w, y + dp, z1), P(x + w, y, z1)],
                     [P(x, y + dp, z0), P(x + w, y + dp, z0), P(x + w, y + dp, z1), P(x, y + dp, z1)],
                     [P(x, y, z1), P(x + w, y, z1), P(x + w, y + dp, z1), P(x, y + dp, z1)]):
            idd.polygon(poly, fill=n)
        rx, ry = P(x + w / 2, y + dp / 2, z1)
        roofs.append((n, rx, ry, z1, min(w, dp)))
        quad(P(x + w, y, z0), P(x + w, y + dp, z0), P(x + w, y + dp, z1), P(x + w, y, z1), "#B4B6BC")   # 오른쪽 면 (그늘, 푸른 회색)
        windows(x, y, w, dp, z0, z1, "R")
        quad(P(x, y + dp, z0), P(x + w, y + dp, z0), P(x + w, y + dp, z1), P(x, y + dp, z1), "#E6E2DD")  # 왼쪽 면 (햇빛)
        windows(x, y, w, dp, z0, z1, "L")
        quad(P(x, y, z1), P(x + w, y, z1), P(x + w, y + dp, z1), P(x, y + dp, z1), "#F4F1ED")           # 지붕
        if w > 2 and dp > 2:                                                                             # 파라펫 선
            i = .35
            d.polygon([P(x + i, y + i, z1), P(x + w - i, y + i, z1), P(x + w - i, y + dp - i, z1), P(x + i, y + dp - i, z1)],
                      outline="#E3DFD9", width=S)
    # 다른 건물에 가려지지 않고 옥상 중심이 실제로 보이는 건물만 → 핀 자리 후보 (가로 %, 세로 %, 높이)
    spots = []
    for (n, rx, ry, z1, side) in roofs:
        if side < 2.5 or not (0 <= rx < W and 0 <= ry < H):
            continue
        if id_map.getpixel((int(rx), int(ry))) == n:
            spots.append((round(rx / W * 100, 2), round(ry / H * 100, 2), z1))
    img = img.resize((width, height), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), spots


def view_badge(view):
    return (f'<span class="view"><i style="background:{VIEW_COLORS[view]}"></i>'
            f'{esc(view)}</span>')


def tags_html(tags):
    return "".join(f'<span class="tag">#{esc(t)}</span>' for t in tags)


def view_tiles(counts, small=False, empty_text="아직 시선이 없습니다"):
    """관점 비율을 둥근 블록으로. 블록 너비 = 비율, 블록 안에 % 와 관점 이름을 직접 적는다."""
    percents = to_percent(counts)
    blocks = ""
    for v in VIEW_NAMES:
        p = percents[v]
        if p <= 0:
            continue
        ink = INK if v in LIGHT_VIEWS else "#FFFFFF"
        blocks += (f'<div class="vt" style="flex:{p} 1 0;background:{VIEW_COLORS[v]};color:{ink}" '
                   f'title="{v} {p:.0f}%"><b>{p:.0f}%</b><span>{esc(v)}</span></div>')
    if not blocks:
        return f'<div class="empty">{esc(empty_text)}</div>'
    return f'<div class="vtiles{" sm" if small else ""}">{blocks}</div>'


@st.cache_data(show_spinner=False)
def upright(path, max_side=2000):
    """휴대폰 사진의 회전 정보(EXIF)를 반영해 바르게 세운 사진 (상세 화면용, 너무 크면 줄임)"""
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    img.thumbnail((max_side, max_side))
    return img


def upright_bytes(uploaded):
    """올린 사진을 저장하기 전에 바르게 돌린다. 돌릴 필요가 없으면 원본 그대로."""
    data = uploaded.getvalue()
    try:
        img = Image.open(io.BytesIO(data))
        fixed = ImageOps.exif_transpose(img)
        if fixed is img or img.getexif().get(0x0112, 1) == 1:     # 회전 정보 없음
            return uploaded.name, data
        buf = io.BytesIO()
        fixed.convert("RGB").save(buf, format="JPEG", quality=90)
        return os.path.splitext(uploaded.name)[0] + ".jpg", buf.getvalue()
    except Exception:                                              # 사진을 못 읽으면 원본 저장
        return uploaded.name, data


@st.cache_data(show_spinner=False)
def thumbnail(path, ratio=4 / 3, width=900):
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    return ImageOps.fit(img, (width, int(width / ratio)))


@st.cache_data(show_spinner=False)
def photo_data_uri(path, ratio=16 / 9, width=1000):
    """사진을 CSS 배경에 넣을 수 있는 문자열로 만든다 (원래 색 그대로)."""
    img = thumbnail(path, ratio, width)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def first_photo(post):
    for name in post["images"]:
        path = image_path(name)
        if path:
            return path
    return None


def background_of(post, ratio=16 / 9, width=1000):
    path = first_photo(post)
    if path:
        return f"url('{photo_data_uri(path, ratio, width)}')"
    # 사진이 없으면 기록마다 다른 흰 건축 모형 그림 (아래쪽은 글자가 보이게 살짝 어둡게)
    return (f"linear-gradient(to top, rgba(17,17,17,.62), rgba(17,17,17,0) 58%),"
            f"url('{model_cover_uri(post['id'])}') center / cover")


@st.cache_data(show_spinner=False)
def model_cover_uri(seed):
    """지도와 같은 방법으로, 기록 번호마다 다른 배치의 흰 건축 모형 그림을 만든다 (한 번 만들면 저장해 둠)"""
    return map_data_uri(720, 540, seed=100 + seed)[0]


def show_cover(post, ratio=4 / 3):
    path = first_photo(post)
    if path:
        st.image(thumbnail(path, ratio), width="stretch")
        return
    st.markdown(f'<div class="ph" style="background:{background_of(post, ratio)};'
                f'aspect-ratio:{ratio}">{esc(post["building"] or post["title"])}</div>', unsafe_allow_html=True)


def view_picker(label, key):
    with st.container(key=f"viewpick_{key}"):
        return st.pills(label, VIEW_NAMES, key=key,
                        help=" / ".join(f"{v}: {d}" for v, d in VIEWS.items()))


def page_head(title, sub):
    st.markdown(f'<div class="gap"></div><div class="page-title">{esc(title)}</div>'
                f'<div class="page-sub">{esc(sub)}</div><div class="gap"></div>', unsafe_allow_html=True)


# ------------------------------------------------------------------
# 메뉴 (위쪽 가로 메뉴 + ☰ MENU 로 여는 왼쪽 메뉴)
# ------------------------------------------------------------------
MENU = [("FEED", "홈"), ("WRITE", "기록하기"), ("SEARCH", "찾아보기"),
        ("INSIGHT", "시선 분석"), ("GUIDE", "이용 가이드")]
current = "FEED" if st.session_state.page == "DETAIL" else st.session_state.page

with st.sidebar:
    for page, label in MENU:
        if st.button(label, key=f"side_{page}", width="stretch",
                     type="primary" if page == current else "secondary"):
            go(page)
            st.rerun()
    st.markdown(f'<div class="side-foot">{esc(STUDENT_LABEL)}<small>LAYER. · 공간을 기록하고, 시선을 쌓다.</small></div>',
                unsafe_allow_html=True)

with st.container(key="topnav", horizontal=True, vertical_alignment="center", gap="large"):
    st.markdown('<div class="logo"><svg width="30" height="30" viewBox="0 0 32 32"><rect width="32" height="32" rx="7.5" fill="#111"/><rect x="8" y="8" width="7" height="16" fill="#fff"/><rect x="17" y="14" width="7" height="10" fill="#fff"/><rect x="10" y="11" width="3" height="1" fill="#111"/><rect x="10" y="14" width="3" height="1" fill="#111"/><rect x="10" y="17" width="3" height="1" fill="#111"/></svg>LAYER.</div>', unsafe_allow_html=True, width="content")
    st.space("stretch")                                  # 로고와 버튼 사이를 벌림
    if st.button("＋ 기록하기", key="top_cta", type="primary", width="content"):
        go("WRITE")
        st.rerun()

if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"))


# ------------------------------------------------------------------
# 기록 카드 그리드
# ------------------------------------------------------------------
# 가로로 살짝 넓은 하트 (글자 ♥ 대신 SVG로 그려서 모양을 맞춤)
HEART = ('<svg class="heart" width="12.5" height="11" viewBox="0 0 28 22" preserveAspectRatio="none"><path fill="#E5484D" '
         'd="M14 22C10 18.6 0 12.6 0 6.4 0 2.8 2.9 0 6.6 0 9.8 0 12.4 1.9 14 4.4 15.6 1.9 18.2 0 21.4 0 '
         '25.1 0 28 2.8 28 6.4 28 12.6 18 18.6 14 22Z"/></svg>')


def post_card(post, key):
    with st.container(key=f"tile_{key}_{post['id']}"):
        show_cover(post, ratio=4 / 3)
        meta = " · ".join(x for x in [post["building"] or post["location"], post["architect"]] if x)
        st.markdown(f'<div class="card-title one-line" style="margin:12px 4px 0 4px">{esc(post["title"])}</div>'
                    f'<div class="meta one-line" style="margin:0 4px">{esc(meta) or "&nbsp;"}</div>'
                    f'<div style="margin:10px 4px 6px 4px">{view_badge(post["my_view"])} '
                    f'<span class="meta">&nbsp;시선 {len(post["comments"])} · {HEART}{post.get("likes", 0)}</span></div>',
                    unsafe_allow_html=True)
        if st.button("열어보기 →", key=f"open_{key}_{post['id']}", width="stretch"):
            go("DETAIL", post["id"])
            st.rerun()


def card_grid(items, key, columns=4):
    if not items:
        st.markdown('<div class="notice">조건에 맞는 기록이 없습니다. 조건을 바꾸거나 새 기록을 남겨 보세요.</div>',
                    unsafe_allow_html=True)
        return
    for start in range(0, len(items), columns):
        cols = st.columns(columns, gap="medium")
        for col, post in zip(cols, items[start:start + columns]):
            with col:
                post_card(post, key)


# ------------------------------------------------------------------
# 1. 홈
# ------------------------------------------------------------------
def page_feed():
    stats = overall_stats(posts)
    latest = posts[0] if posts else None

    # --- 큰 제목 (문장 안에 사진 알약) ---
    pill_bg = background_of(latest, ratio=1.8, width=300) if latest else PATTERNS[0]
    st.markdown('<div class="gap-m"></div>'
                f'<h1 class="hero-title">내가 본 건축을 기록하고,<br>'
                f'다른 <span class="hpill" style="background:{pill_bg}"></span> 시선과 비교하세요</h1>'
                '<div class="lead">답사에서 찍은 건축 사진을 올리면, 다른 사람은 형태·빛·재료·동선·맥락·감정 중 '
                '무엇을 먼저 봤는지 골라 시선을 남깁니다.</div>', unsafe_allow_html=True)

    # --- 검색 카드 ---
    with st.container(key="searchbar"):
        c1, c2, c3, c4 = st.columns([2.2, 1.3, 1.3, 0.45], vertical_alignment="bottom")
        q = c1.text_input("검색어", key="home_q", placeholder="건물, 건축가, 단어…")
        v = c2.selectbox("관점", ["전체"] + VIEW_NAMES, key="home_v")
        k = c3.selectbox("건물 유형", ["전체"] + CATEGORIES, key="home_k")
        with c4:
            with st.container(key="searchgo"):
                if st.button("검색", key="home_go", icon=":material/search:"):
                    st.session_state["q"] = q
                    st.session_state["s_view"] = v
                    st.session_state["s_cat"] = k
                    go("SEARCH")
                    st.rerun()

    # --- 지도처럼 보이는 영역: 사진 핀 + 가운데 최신 기록 카드 ---
    if latest:
        map_uri, roof_spots = map_data_uri()
        # 가운데 카드 아래 핀: 카드 바로 아래쪽 건물 옥상
        under = [r for r in roof_spots if 44 <= r[0] <= 56 and 78 <= r[1] <= 92]
        anchor = min(under, key=lambda r: abs(r[0] - 50) + abs(r[1] - 84)) if under else (50, 84, 0)
        # 나머지 핀: 카드에 가리지 않는 옥상 중에서, 서로 멀리 떨어진 곳을 고름 (높은 건물 우선)
        free = [r for r in roof_spots if (r[0] < 33 or r[0] > 67) and 10 <= r[1] <= 90 and 5 <= r[0] <= 95]
        free.sort(key=lambda r: -r[2])                         # 높은 건물 우선
        pools = [[r for r in free if r[0] < 50], [r for r in free if r[0] >= 50]]
        ordered, side = [], 0
        while len(ordered) < len(posts) - 1 and (pools[0] or pools[1]):
            pool = pools[side] or pools[1 - side]               # 왼쪽 · 오른쪽 번갈아
            pick = next((r for r in pool if all(abs(r[0] - c[0]) * 2.1 + abs(r[1] - c[1]) > 26 for c in ordered)), None)
            if pick is None:
                pools[side if pools[side] else 1 - side] = []
            else:
                ordered.append(pick)
                pool.remove(pick)
            side = 1 - side
        pins = ""
        for (x, y, _), p in zip(ordered, posts[1:]):
            pins += (f'<a class="pin" href="?post={p["id"]}" target="_self" title="{esc(p["title"])}" '
                     f'style="left:{x}%;top:{y}%">{PIN_SVG}</a>')
        div_score = diversity_score(post_view_distribution(latest))
        ICON_PIN = '<svg viewBox="0 0 24 24"><path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>'
        ICON_EYE = '<svg viewBox="0 0 24 24"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>'
        ICON_SPARK = '<svg viewBox="0 0 24 24"><path d="M4 18l5-6 4 3 7-9"/></svg>'
        place = " · ".join(x for x in [latest["building"], latest["location"]] if x) or latest["category"]
        feature = (f'<a class="feature" href="?post={latest["id"]}" target="_self">'
                   f'<div class="img" style="background:{background_of(latest, 16 / 10, 700)}"><em>New</em></div>'
                   f'<b>{esc(latest["title"])}</b>'
                   f'<div class="loc">{ICON_PIN}{esc(place)}</div>'
                   f'<div class="facts"><span>{ICON_EYE}시선 {len(latest["comments"])}개</span>'
                   f'<span>{ICON_SPARK}다양성 {div_score}</span>'
                   f'<span><i style="width:8px;height:8px;border-radius:50%;display:inline-block;background:{VIEW_COLORS[latest["my_view"]]}"></i>{esc(latest["my_view"])}</span></div>'
                   f'<div class="sep"></div>'
                   f'<div class="row"><span class="price">{div_score}<em>/100 다양성</em></span>'
                   f'<span class="go">열어보기</span></div></a>'
                   f'<div class="cluster" title="최신 기록 위치" style="left:{anchor[0]}%;top:{anchor[1]}%">{PIN_SVG}</div>')
        st.markdown(f'<div class="mapzone" style="--map:url(\'{map_uri}\')">{pins}{feature}</div>',
                    unsafe_allow_html=True)

    # --- 숫자 줄 ---
    debated = most_debated(posts, 1)
    st.markdown('<div class="stats-row">'
                f'<div><b>{stats["posts"]}</b><span>기록한<br>건물</span></div>'
                f'<div><b>{stats["comments"]}</b><span>남겨진<br>시선</span></div>'
                f'<div><b>{stats["people"]}</b><span>참여한<br>사람</span></div>'
                f'<div><b>{debated[0][0] if debated else 0}</b><span>최고 시선<br>다양성</span></div>'
                '</div>', unsafe_allow_html=True)

    # --- 소개 + 카드 묶음 ---
    st.markdown('<div class="gap-l"></div>', unsafe_allow_html=True)
    left, right = st.columns([1, 1.25], gap="large")
    with left:
        st.markdown('<div class="eyebrow">왜 LAYER.인가요</div>'
                    '<div class="sec-title">같은 건물을 다르게 보는,<br>우리만의 건축 기록장</div>'
                    '<div class="gap-m"></div>'
                    '<p class="desc">건축 레퍼런스는 SNS 저장함, 사진 폴더, 메모장에 흩어지기 쉽습니다. '
                    'LAYER.는 내가 직접 보고 찍은 건축을 한곳에 모으고, 그 위에 다른 사람의 시선을 '
                    '한 겹씩 쌓아 같은 건물이 어떻게 다르게 보이는지 나란히 비교하게 해 줍니다.</p>', unsafe_allow_html=True)
        if st.button("지금 기록하기  →", key="intro_cta", type="primary"):
            go("WRITE")
            st.rerun()
    with right:
        a, b = st.columns(2, gap="small")
        with a:
            with st.container(key="soft_views"):
                chips = "".join(view_badge(v) for v in VIEW_NAMES)
                st.markdown('<div class="card-title" style="font-size:18px"><span class="num">6</span>가지 관점</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="chipgrid plain">{chips}</div>', unsafe_allow_html=True)
                st.markdown('<p class="desc" style="font-size:14px;margin:0">건축 비평에서 쓰는 기준으로 '
                            '내가 무엇을 먼저 봤는지 고릅니다.</p>', unsafe_allow_html=True)
        with b:
            with st.container(key="soft_score"):
                top = debated[0] if debated else None
                st.markdown('<div class="soft-head"><i>◎</i><b>시선 다양성</b></div>', unsafe_allow_html=True)
                if top:
                    pc = to_percent(post_view_distribution(top[1]))
                    seg = "".join(f'<div style="flex:{pc[v]} 1 0;background:{VIEW_COLORS[v]}"></div>'
                                  for v in VIEW_NAMES if pc[v] > 0)
                    st.markdown(f'<div class="score-row"><span class="big">{top[0]}</span><small>/ 100</small>'
                                f'<div class="seg">{seg}</div></div>', unsafe_allow_html=True)
                    st.markdown(f'<p class="desc" style="font-size:14px;margin:0">가장 시선이 갈린 건물 · '
                                f'<b style="color:{INK}">{esc(top[1]["title"])}</b></p>', unsafe_allow_html=True)
                else:
                    st.markdown('<div class="score-row"><span class="big">0</span><small>/ 100</small></div>'
                                '<p class="desc" style="font-size:14px;margin:0">시선이 쌓이면 계산됩니다.</p>',
                                unsafe_allow_html=True)
        with st.container(key="soft_recent"):
            recent = []
            for p in posts:
                for c in p["comments"]:
                    recent.append((c["created_at"], c, p))
            recent.sort(key=lambda x: x[0], reverse=True)
            x, y = st.columns([1.15, 1], vertical_alignment="center", gap="medium")
            if recent:
                _, c, p = recent[0]
                word = c["word"] or c["view"]
                x.markdown(f'<div class="card-title">최근 시선</div>'
                           f'<p class="desc" style="font-size:14px;margin:4px 0 0 0"><b style="color:{INK}">'
                           f'“{esc(word)}”</b> — {esc(c["nickname"])} {view_badge(c["view"])}<br>{esc(p["title"])}</p>',
                           unsafe_allow_html=True)
            else:
                x.markdown('<div class="card-title">최근 시선</div><p class="desc">아직 시선이 없습니다.</p>',
                           unsafe_allow_html=True)
            stack = "".join(f'<div style="left:{i * 34}px;top:{i * 14}px;transform:rotate({(i - 1) * 4}deg);'
                            f'background:{background_of(p, 1.4, 360)}"></div>' for i, p in enumerate(posts[:3]))
            y.markdown(f'<div class="stack">{stack}</div>', unsafe_allow_html=True)

    # --- 아카이브 ---
    st.markdown('<div class="gap-l"></div>', unsafe_allow_html=True)
    a, b = st.columns([1, 1.5], vertical_alignment="top", gap="large")
    a.markdown('<div class="eyebrow">ARCHIVE</div><div class="sec-title">기록된 건축</div>'
               '<p class="desc" style="margin-top:10px">직접 보고 기록한 건축들. 관점과 유형으로 골라&nbsp;볼&nbsp;수&nbsp;있어요.</p>',
               unsafe_allow_html=True)
    with b:
        view = view_picker("작성자의 관점", key="feed_view")
        used = [c for c in CATEGORIES if any(p["category"] == c for p in posts)]
        r1, r2 = st.columns([1, 1], vertical_alignment="bottom")
        category = r1.pills("건물 유형", used, key="feed_cat")
        order = r2.segmented_control("정렬", SORT_OPTIONS, key="feed_sort", default="최신순")
    st.markdown('<div class="gap"></div>', unsafe_allow_html=True)
    if not posts:
        st.markdown('<div class="notice">아직 기록이 없습니다. 오른쪽 위 <b>＋ 기록하기</b>로 첫 건축을 올려 보세요.</div>',
                    unsafe_allow_html=True)
    else:
        card_grid(sort_posts(filter_posts(posts, category or "전체", view or "전체"), order or "최신순"), key="feed")


# ------------------------------------------------------------------
# 상세
# ------------------------------------------------------------------
def page_detail():
    post = find_post(posts, st.session_state.post_id)
    if post is None:
        go("FEED")
        st.rerun()

    st.markdown('<div class="gap"></div>', unsafe_allow_html=True)
    if st.button("← 홈으로", type="tertiary"):
        go("FEED")
        st.rerun()

    counts = post_view_distribution(post)
    st.markdown(f'<div class="eyebrow">{esc(post["category"])} · NO.{post["id"]:03d}</div>'
                f'<div class="sec-title">{esc(post["title"])}</div>'
                f'<p class="desc" style="margin-top:8px">{esc(" · ".join(x for x in [post["building"], post["architect"], post["location"]] if x))}</p>'
                '<div class="gap"></div>', unsafe_allow_html=True)

    liked = post["id"] in st.session_state.liked
    with st.container(key="like_on" if liked else "like_off"):     # 누른 뒤에는 하트만 빨간색 (CSS)
        clicked = st.button(f"좋아요 {post.get('likes', 0)}", key="like_btn",
                            icon=":material/favorite:" if liked else ":material/favorite_border:")
    if clicked:
        if liked:
            st.toast("이미 좋아요를 눌렀어요.")
        else:
            like_post(posts, post["id"])
            st.session_state.liked.add(post["id"])        # 같은 사람이 여러 번 누르지 않게 (set)
            commit("좋아요를 남겼습니다.")
            st.rerun()
    st.markdown('<div class="gap"></div>', unsafe_allow_html=True)

    left, right = st.columns([1.6, 1], gap="large")
    with left:
        found = [image_path(n) for n in post["images"] if image_path(n)]
        if found:
            with st.container(key="detail_cover"):                        # 오른쪽 건물 정보 카드와 높이를 맞춤
                st.image(thumbnail(found[0], 16 / 10, 1600), width="stretch")
            if len(found) > 1:
                thumbs = st.columns(min(len(found) - 1, 4))
                for col, path in zip(thumbs, found[1:5]):
                    col.image(thumbnail(path, 1), width="stretch")
        else:
            with st.container(key="detail_cover"):
                show_cover(post, ratio=16 / 10)
        st.markdown(f'<div class="gap-m"></div><div class="body">{esc(post["content"])}</div>'
                    f'<div style="margin-top:16px">{tags_html(post["tags"])}</div>', unsafe_allow_html=True)
    with right:
        with st.container(key="card_info"):
            rows = [("건물", post["building"]), ("건축가", post["architect"]), ("위치", post["location"]),
                    ("유형", post["category"]), ("작성자", post["author"]), ("작성일", post["created_at"])]
            info = "".join(f'<div class="info-row"><span>{k}</span><span>{esc(v)}</span></div>' for k, v in rows if v)
            st.markdown('<div class="card-title">건물 정보</div>' + info +
                        f'<div class="info-row"><span>작성자의 시선</span><span>{view_badge(post["my_view"])}</span></div>'
                        f'<div class="info-row" style="border:none"><span>시선 다양성</span><span><b>{diversity_score(counts)}</b> / 100</span></div>',
                        unsafe_allow_html=True)

    st.markdown('<div class="gap-l"></div><div class="eyebrow">SAME BUILDING, DIFFERENT EYES</div>'
                f'<div class="sec-title" style="font-size:28px">{esc(compare_with_author(post))}</div>'
                '<div class="gap"></div>', unsafe_allow_html=True)
    st.markdown(view_tiles(counts, empty_text="아직 다른 시선이 없습니다. 아래에서 첫 시선을 남겨 보세요."),
                unsafe_allow_html=True)

    st.markdown('<div class="gap-m"></div>', unsafe_allow_html=True)
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        with st.container(key="soft_comment"):
            st.markdown('<div class="card-title">나는 이렇게 봤다</div><p class="meta">무엇이 가장 먼저 보였나요?</p>',
                        unsafe_allow_html=True)
            with st.form(f"comment_{post['id']}", clear_on_submit=True):
                view = view_picker("관점 *", key=f"cview_{post['id']}")
                text = st.text_area("생각 *", height=120, max_chars=500, placeholder="이 건물에 대한 생각을 남겨 보세요")
                c1, c2 = st.columns(2)
                nickname = c1.text_input("닉네임 *")
                word = c2.text_input("한 단어로 (선택)", placeholder="예) 고요")
                if st.form_submit_button("시선 보내기", type="primary", width="stretch"):
                    try:
                        add_comment(posts, post["id"], nickname, view or "", text, word)
                        commit("시선을 남겼습니다.")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
    with right:
        st.markdown(f'<div class="card-title">남겨진 시선 {len(post["comments"])}</div>', unsafe_allow_html=True)
        if not post["comments"]:
            st.markdown('<div class="gap"></div><div class="empty">아직 시선이 없습니다</div>', unsafe_allow_html=True)
        for c in reversed(post["comments"]):
            word = f' &nbsp;<b>“{esc(c["word"])}”</b>' if c["word"] else ""
            a, b = st.columns([7, 1], vertical_alignment="top")
            a.markdown(f'<div class="cmt"><i>{esc(c["nickname"][:1])}</i><div>'
                       f'<b>{esc(c["nickname"])}</b> &nbsp;{view_badge(c["view"])}{word}'
                       f'<p>{esc(c["text"])}</p><div class="meta">{c["created_at"]}</div></div></div>',
                       unsafe_allow_html=True)
            if b.button("삭제", key=f"delc_{post['id']}_{c['id']}", type="tertiary"):
                delete_comment(posts, post["id"], c["id"])
                commit("시선을 삭제했습니다.")
                st.rerun()

    st.markdown('<div class="gap-m"></div>', unsafe_allow_html=True)
    with st.expander("이 기록 수정 · 삭제"):
        with st.form(f"edit_{post['id']}"):
            title = st.text_input("제목", post["title"])
            c1, c2, c3 = st.columns(3)
            building = c1.text_input("건물 이름", post["building"])
            architect = c2.text_input("건축가", post["architect"])
            location = c3.text_input("위치", post["location"])
            category = st.selectbox("건물 유형", CATEGORIES,
                                    index=CATEGORIES.index(post["category"]) if post["category"] in CATEGORIES else 0)
            content = st.text_area("본문", post["content"], height=200)
            tags = st.text_input("태그 (쉼표로 구분)", ", ".join(post["tags"]))
            my_view = st.selectbox("작성자의 시선", VIEW_NAMES, index=VIEW_NAMES.index(post["my_view"]))
            new_files = st.file_uploader("사진 추가 (여러 장 가능)", type=["jpg", "jpeg", "png", "webp"],
                                         accept_multiple_files=True, key=f"edit_files_{post['id']}_{st.session_state.get('edit_round', 0)}")
            replace = st.checkbox("기존 사진은 지우고 새 사진으로 바꾸기", disabled=not post["images"])
            if st.form_submit_button("수정 저장", type="primary"):
                try:
                    edit_post(posts, post["id"], title=title, content=content, tags_text=tags, my_view=my_view,
                                   building=building, architect=architect, location=location, category=category)
                    if new_files:
                        if replace:
                            post["images"] = []
                        for f in new_files:                                   # 새 사진을 저장하고 목록에 추가
                            name, data = upright_bytes(f)
                            post["images"].append(save_image(name, data, post["id"]))
                    st.session_state.edit_round = st.session_state.get("edit_round", 0) + 1   # 사진 칸 비우기
                    commit("수정했습니다.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        sure = st.checkbox("삭제하면 사진과 시선도 함께 지워집니다. 확인했습니다.")
        if st.button("이 기록 삭제", disabled=not sure):
            delete_post(posts, post["id"])
            commit("삭제했습니다.")
            go("FEED")
            st.rerun()


# ------------------------------------------------------------------
# 2. 기록하기
# ------------------------------------------------------------------
def page_write():
    r = st.session_state.form_round
    page_head("내가 본 건축", "* 표시만 필수예요. 나머지는 쓰고 싶은 만큼만 채우세요.")
    left, right = st.columns([1, 1.4], gap="large")
    with left:
        with st.container(key="card_w1"):
            st.markdown('<div class="card-title">01 · 사진</div><p class="meta">답사나 여행에서 직접 찍은 사진</p>',
                        unsafe_allow_html=True)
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
        with st.container(key="card_w2"):
            st.markdown('<div class="card-title">02 · 어떤 건물인가요</div><p class="meta">건물 이름·건축가·위치는 아는 만큼만</p>',
                        unsafe_allow_html=True)
            title = st.text_input("제목 *", key=f"title_{r}", placeholder="예) 빛으로 짓는 교회")
            c1, c2, c3 = st.columns(3)
            building = c1.text_input("건물 이름", key=f"bld_{r}", placeholder="빛의 교회")
            architect = c2.text_input("건축가", key=f"arc_{r}", placeholder="안도 다다오")
            location = c3.text_input("위치", key=f"loc_{r}", placeholder="오사카")
            category = st.pills("건물 유형", CATEGORIES, default="기타", key=f"cat_{r}")
        st.markdown('<div class="gap"></div>', unsafe_allow_html=True)
        with st.container(key="card_w3"):
            st.markdown('<div class="card-title">03 · 나의 시선</div><p class="meta">가장 먼저 보인 관점 하나와 자유로운 생각</p>',
                        unsafe_allow_html=True)
            my_view = view_picker("무엇이 가장 먼저 보였나요? *", key=f"wview_{r}")
            content = st.text_area("자유롭게 쓰기 *", key=f"content_{r}", height=240,
                                   placeholder="무엇을 보았고, 어떻게 느꼈고, 내 설계에 무엇을 가져가고 싶은지…")
            c1, c2 = st.columns(2)
            tags = c1.text_input("태그", key=f"tags_{r}", placeholder="빛, 노출콘크리트, 여백")
            author = c2.text_input("작성자 (닉네임) *", key=f"author_{r}")
        st.markdown('<div class="gap"></div>', unsafe_allow_html=True)
        if st.button("기록하기", type="primary", width="stretch"):
            try:
                post = add_post(posts, title, content, author, my_view or "", building,
                                     architect, location, category or "기타", tags)
                for f in files or []:
                    name, data = upright_bytes(f)
                    post["images"].append(save_image(name, data, post["id"]))
                commit("기록했습니다.")
                st.session_state.form_round += 1
                go("DETAIL", post["id"])
                st.rerun()
            except ValueError as e:
                st.error(str(e))


# ------------------------------------------------------------------
# 3. 찾아보기
# ------------------------------------------------------------------
def page_search():
    page_head("기록 찾아보기", "건물 · 건축가 · 본문 · 태그 · 시선에서 찾아요.")
    with st.container(key="card_search"):
        c1, c2, c3 = st.columns([2.2, 1.2, 1.2])
        keyword = c1.text_input("검색어", key="q", placeholder="예) 콘크리트, 안도, 고요")
        view = c2.selectbox("관점", ["전체"] + VIEW_NAMES, key="s_view")
        cat = c3.selectbox("건물 유형", ["전체"] + CATEGORIES, key="s_cat")
        freq = word_frequency(posts)
        popular = [w for w, _ in sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]]
        if popular:
            pick = st.pills("자주 나온 단어", popular, key="q_pick")
            if pick:
                keyword = pick
    results = filter_posts(search_posts(posts, keyword or ""), cat, view)
    label = f"“{esc(keyword)}” " if keyword else ""
    st.markdown(f'<div class="gap"></div><p class="meta">{label}결과 <b>{len(results)}</b>개</p>', unsafe_allow_html=True)
    card_grid(results, key="search")


# ------------------------------------------------------------------
# 4. 시선 분석
# ------------------------------------------------------------------
def page_insight():
    page_head("우리는 건축을 어떻게 보는가", "기록과 시선이 쌓일수록 선명해집니다.")
    if not posts:
        st.markdown('<div class="notice">아직 분석할 기록이 없습니다.</div>', unsafe_allow_html=True)
        return
    stats = overall_stats(posts)
    st.markdown('<div class="stats-row">'
                f'<div><b>{stats["posts"]}</b><span>기록한<br>건물</span></div>'
                f'<div><b>{stats["comments"]}</b><span>남겨진<br>시선</span></div>'
                f'<div><b>{stats["people"]}</b><span>참여한<br>사람</span></div>'
                f'<div><b>{stats["architects"]}</b><span>기록된<br>건축가</span></div></div><div class="gap-m"></div>',
                unsafe_allow_html=True)

    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(key="card_all"):
            st.markdown('<div class="card-title">모두의 시선</div><p class="meta">작성자 관점 + 모든 시선 (Matplotlib)</p>',
                        unsafe_allow_html=True)
            all_counts = overall_view_distribution(posts)
            show_fig(view_bars(all_counts))
            most = max(all_counts.values())
            least = min(all_counts.values())
            top_v = [v for v in VIEW_NAMES if all_counts[v] == most]
            low_v = [v for v in VIEW_NAMES if all_counts[v] == least]
            st.markdown('<div class="mini-stats">'
                        f'<div><small>가장 많이 본 관점</small><b>{" · ".join(view_badge(v) for v in top_v)}</b><em>{most}번</em></div>'
                        f'<div><small>가장 적게 본 관점</small><b>{" · ".join(view_badge(v) for v in low_v)}</b><em>{least}번</em></div>'
                        f'<div><small>관점 선택 수</small><b class="num">{sum(all_counts.values())}</b><em>작성자 + 시선</em></div>'
                        '</div>', unsafe_allow_html=True)
    with right:
        with st.container(key="card_debate"):
            st.markdown('<div class="card-title">시선이 가장 갈린 건물</div><p class="meta">시선 다양성 점수 순</p>',
                        unsafe_allow_html=True)
            debated = most_debated(posts)
            if not debated:
                st.markdown('<div class="empty">시선이 2개 이상인 기록이 생기면 보여 줍니다</div>', unsafe_allow_html=True)
            rows = ""
            for rank, (score, post) in enumerate(debated, start=1):
                percents = to_percent(post_view_distribution(post))
                seg = "".join(f'<div style="flex:{percents[v]} 1 0;background:{VIEW_COLORS[v]}"></div>'
                              for v in VIEW_NAMES if percents[v] > 0)
                leg = "".join(f'<span><i style="background:{VIEW_COLORS[v]}"></i>{v} {percents[v]:.0f}%</span>'
                              for v in VIEW_NAMES if percents[v] > 0)
                rows += (f'<a class="rank" href="?post={post["id"]}" target="_self">'
                         f'<div class="rk-top"><span class="rk">{rank}</span>'
                         f'<span class="th" style="background:{background_of(post, 1, 120)}"></span>'
                         f'<span class="tt"><b>{esc(post["title"])}</b><small>시선 {len(post["comments"])}개 · {esc(post["building"] or post["category"])}</small></span>'
                         f'<span class="sc"><b>{score}</b><small>다양성</small></span></div>'
                         f'<div class="seg">{seg}</div><div class="leg">{leg}</div></a>')
            st.markdown(f'<div class="ranklist">{rows}</div>', unsafe_allow_html=True)

    st.markdown('<div class="gap"></div>', unsafe_allow_html=True)
    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(key="card_me"):
            st.markdown('<div class="card-title">나의 시선</div><p class="meta">한 사람이 주로 쓰는 관점</p>',
                        unsafe_allow_html=True)
            name = st.selectbox("사람 선택", all_people(posts))
            profile = person_profile(posts, name)
            if profile["top"]:
                st.markdown(f'<p style="font-size:16.5px"><b>{esc(name)}</b> 님은 건축을 주로 {view_badge(profile["top"])} '
                            f' 관점으로 봅니다.</p><p class="meta">기록·시선 {profile["total"]}개 기준</p>',
                            unsafe_allow_html=True)
                try:                                   # 그래프를 조금 크게 (예전 archilog_charts.py 면 기본 크기로)
                    fig = view_bars(profile["counts"], highlight=profile["top"], size=(7, 4.1))
                except TypeError:
                    fig = view_bars(profile["counts"], highlight=profile["top"])
                show_fig(fig)
    with right:
        with st.container(key="card_words"):
            st.markdown('<div class="card-title">한 단어로 본 건축</div>'
                        '<p class="meta">태그와 시선의 ‘한 단어’ · 클수록 자주 등장 (WordCloud)</p>', unsafe_allow_html=True)
            freq = word_frequency(posts)
            png = word_cloud_png(tuple(sorted(freq.items())))
            if png:
                st.image(png, width="stretch")
            top5 = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:5]
            if top5:
                most = top5[0][1]
                rows = "".join(f'<div class="tw"><span class="r">{i}</span><span class="w">{esc(word)}</span>'
                               f'<span class="bar"><i style="width:{cnt / most * 100:.0f}%"></i></span><span class="c">{cnt}</span></div>'
                               for i, (word, cnt) in enumerate(top5, start=1))
                st.markdown(f'<div class="top-words"><small>자주 나온 단어 TOP 5</small>{rows}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------
# 5. 이용 가이드
# ------------------------------------------------------------------
def page_guide():
    page_head("이용 가이드", "처음 왔다면 이것만 읽어 주세요.")
    left, right = st.columns([1, 1], gap="large", vertical_alignment="center")
    with left:
        steps = [("1", "기록하기", "왼쪽 위 ☰ MENU에서 ‘기록하기’를 누르고, 사진과 생각을 올려요. 가장 먼저 눈에 들어온 관점&nbsp;하나를 골라 주세요."),
                 ("2", "시선 남기기", "다른 사람의 기록을 열어 보세요. 같은 건물이 나에게는 어떻게 보였는지 관점을 골라&nbsp;남겨요."),
                 ("3", "비교하기", "기록마다 시선 분포가 그려져요. ‘시선 분석’에서는 전체 경향과 나의 시선을 한눈에 볼&nbsp;수&nbsp;있어요.")]
        st.markdown("".join(f'<div class="step"><i>{n}</i><div><b>{t}</b><p>{d}</p></div></div>'
                            for n, t, d in steps), unsafe_allow_html=True)
    with right:
        with st.container(key="card_views6"):
            st.markdown('<div class="card-title"><span class="num">6</span>가지 관점</div><p class="meta">건축 비평에서 쓰는 기준</p>'
                        + "".join(f'<div class="info-row"><span>{view_badge(v)}</span><span>{esc(d)}</span></div>'
                                  for v, d in VIEWS.items()), unsafe_allow_html=True)
    st.markdown('<div class="gap-m"></div><div class="notice">모든 기록과 사진은 이 컴퓨터의 <b>data</b>, <b>images</b> 폴더에 '
                '저장됩니다. 프로그램을 껐다 켜도 그대로 남아 있어요.</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------
pages = {"FEED": page_feed, "DETAIL": page_detail, "WRITE": page_write,
         "SEARCH": page_search, "INSIGHT": page_insight, "GUIDE": page_guide}
# 메뉴로 화면을 바꾸면 스크롤을 맨 위로 올린다 (nav_seq 가 바뀔 때만 스크립트가 다시 실행됨)
components.html(f"""<script>
/* nav {st.session_state.get("nav_seq", 0)} */
const d = window.parent.document;
const toTop = () => {{
  window.parent.scrollTo(0, 0);
  d.querySelectorAll('[data-testid="stMain"], [data-testid="stAppViewContainer"], section.main, .stMain')
   .forEach(e => e.scrollTop = 0);
}};
toTop(); setTimeout(toTop, 60); setTimeout(toTop, 250);
</script>""", height=0)

pages[st.session_state.page]()

# 모든 화면 맨 아래 공통 푸터
st.markdown(f'<div class="site-foot"><span><b>LAYER.</b> &nbsp;공간을 기록하고, 시선을 쌓다.</span>'
            f'<span>© 2026 {esc(STUDENT_LABEL)} · AI기반프로그래밍입문 기말 프로젝트</span></div>',
            unsafe_allow_html=True)
