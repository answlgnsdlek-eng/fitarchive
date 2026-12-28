# fitarchive.kr

핏 아카이브 코디 정보·아이템 링크 사이트 (GitHub Pages).

- 데이터: `data/looks.json` (최신 편이 맨 앞), 룩 사진: `img/`
- 생성: `python3 build.py` → `index.html`, `e/<id>.html`, `sitemap.xml`
- 매일 제작 후 새 편을 data에 추가하고 build → commit → push

## 해설 글과 구글 검색 (2026-12-29, 애드센스 재신청 준비)

- `data/notes/<편 id>.md`가 있는 편만 광고 코드를 넣고 구글 검색과 사이트맵에 내보낸다. 없는 편은 페이지는 그대로 열리지만 광고 코드가 없고 구글에서만 제외된다(googlebot noindex). 새로 추가하는 편도 자동으로 이 규칙을 따른다.
- 형식: 도입 글, `## 1`~`## 4` 룩별 설명, `## 제목` 마무리 글. 자동 문장으로 채우지 말고 그 편의 옷을 보고 직접 쓴다.
