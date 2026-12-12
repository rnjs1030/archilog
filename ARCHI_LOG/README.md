# ARCHI.LOG — 같은 건물, 다른 시선

내가 찍은 건축물을 올리고 자유롭게 기록한다. 다른 사람은 **어떤 관점으로 봤는지**(형태·빛·재료·동선·맥락·감정)를 골라 댓글을 단다.
기록이 쌓이면 건물마다 **시선 분포**, **시선 다양성 점수**, **나의 시선**을 분석한다.

## 실행 방법 (Windows + VS Code)

1. VS Code에서 `ARCHI_LOG` 폴더 열기 → 메뉴 `터미널 > 새 터미널`
2. 라이브러리 설치 (처음 한 번)
   ```
   python -m pip install -r requirements.txt
   ```
3. 블로그 화면 실행 → 브라우저가 자동으로 열림
   ```
   python -m streamlit run app.py
   ```
   종료는 터미널에서 `Ctrl + C`
4. (선택) 시연용 샘플 글 5개 만들기. **기존 data/posts.json 을 덮어쓰므로** 처음에만 사용
   ```
   python make_sample.py
   ```
5. (선택) 기능 테스트: `python test_archilog.py`
6. (선택) 웹 화면 없이 터미널로 실행: `python cli.py`

## 파일 구성

| 파일 | 역할 |
|---|---|
| `archilog_core.py` | **핵심 로직**: 저장·불러오기, 작성·수정·삭제, 댓글, 검색, 시선 분석 (순수 파이썬) |
| `archilog_charts.py` | Matplotlib 그래프와 WordCloud |
| `app.py` | Streamlit 블로그 화면 (화면 표시만 담당) |
| `cli.py` | 터미널 메뉴 버전 (수업 범위만 사용) |
| `make_sample.py` | 시연용 샘플 데이터 |
| `test_archilog.py` | 기능 테스트 26개 |
| `data/posts.json` | 게시물·댓글 저장 파일 |
| `images/` | 업로드한 사진 저장 폴더 |

## 강의 개념이 쓰인 곳

| 강의 | 적용 위치 |
|---|---|
| 2강 변수·데이터형 | 설정 값(`DATA_FILE`, `VIEWS`), 게시물 항목 |
| 3강 연산자 | 비율(%) 계산, 다양성 점수 |
| 4강 선택구조 | 입력 검증 (`add_post`, `add_comment`), 필터 |
| 5강 반복구조 | 검색, 집계, 터미널 메뉴 `while` |
| 6강 리스트 | 게시물 목록, 댓글 목록, 태그 |
| 7강 딕셔너리·집합 | 게시물 1개 = 딕셔너리, 관점별 개수 `{관점: 개수}`, 참여자 수 `set()` |
| 8강 함수 | 기능마다 함수로 분리 (`load_posts`, `search_posts` …) |
| 9강 파일·예외처리 | `with open`, `FileNotFoundError`, `JSONDecodeError`, `ValueError` |
| 10강 텍스트 | 태그 분리 `split_tags`, 키워드 검색, 확장자 처리 |
| 11강 NumPy | `to_percent`, `diversity_score`(엔트로피) |
| 12강 시각화 | 시선 분포 막대, 관점별 그래프, 워드클라우드 |

**수업 범위 밖:** `streamlit`(화면 표시), `PIL`(사진 비율 맞추기), `json`(저장 형식). 화면만 Streamlit을 쓰고 핵심 로직은 `archilog_core.py`에 따로 두었다. 같은 로직을 `cli.py`(터미널)에서도 그대로 사용할 수 있다.

## 시선 다양성 점수란?

한 건물에 달린 댓글 관점이 얼마나 고르게 갈렸는지를 0~100으로 나타낸다.
모두 같은 관점이면 0, 6개 관점에 똑같이 나뉘면 100이다. 정보 엔트로피를 최대값으로 나눈 값이다.
```
p = 각 관점 비율 (0 제외)
다양성 = -Σ p·log(p) / log(6) × 100
```
