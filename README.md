# clay-science-shorts

최신 과학·의생명 연구를 **1분짜리 3D 클레이 세로 쇼츠**로 만드는 틀이에요.
소재 찾기부터 연구 검증, 대본, 이미지, 목소리, 편집, 썸네일, 제목·설명, 고정 댓글까지 한 흐름으로 정리했어요.

A workflow + scripts for turning new science papers into 1-minute vertical clay-style shorts
(ComfyUI Z-Image → rembg → Gemini TTS → HyperFrames).

```
소재 찾기 → 연구 검증 → 훅 → 대본 → 콘티 → 이미지 → 목소리 → 편집 → 검수 → 렌더
                                                     → 썸네일 · 제목 · 설명 · 고정 댓글
```

- 전체 방법: [docs/PLAYBOOK.md](docs/PLAYBOOK.md)
- 기획서 틀: [templates/기획서.md](templates/기획서.md)
- 업로드 문구 틀: [templates/업로드_문구.md](templates/업로드_문구.md)
- 예시 에피소드 설정: [example/](example/) (가상의 예시, 실제 연구 아님)

## 준비물

| 도구 | 용도 |
|---|---|
| Python 3.10+ | 스크립트 (`pip install -r requirements.txt`) |
| [ComfyUI](https://github.com/comfyanonymous/ComfyUI) + Z-Image Turbo 모델 | 클레이 이미지 생성 (로컬 GPU) |
| [rembg](https://github.com/danielgatis/rembg) (BiRefNet) | 스티커 누끼 |
| Gemini API 키 (1개 이상) | 내레이션 TTS |
| ffmpeg | 길이 측정, 쉬는 지점 찾기, 배경음악 더킹 |
| Node.js + [HyperFrames](https://hyperframes.heygen.com) | HTML → 영상 편집·렌더 |
| 글꼴 | [fonts/README.md](fonts/README.md) |

## 설정

```bash
cp config.example.json config.json   # 경로, 모델 파일 이름, API 키 환경변수 이름
```
API 키는 파일에 쓰지 말고 환경변수(`GEMINI_API_KEY`, `GEMINI_API_KEY_2`, …)로 넣어요.

## 한 편 만드는 순서

```bash
EP=episodes/ep01        # 에피소드 폴더 (example/ 의 json 4개를 복사해서 시작)

# 1) 이미지 후보 → 접촉 시트 보고 고르기 → assets/picked 로 복사
python scripts/gen_assets.py $EP
python scripts/cutout.py $EP/assets/cut $EP/assets/picked/prop_*.png $EP/assets/picked/mascot*.png

# 2) 목소리
python scripts/tts_rotate.py $EP/lines.json $EP/audio/vo_raw
python scripts/vo_clean.py $EP/audio/vo_raw $EP/audio/vo

# 3) 편집 프로젝트 만들기 → 검사 → 장면 캡처 → 렌더
python scripts/build.py $EP
cd $EP/edit
npx --yes hyperframes@0.9.72 check --json
npx --yes hyperframes@0.9.72 snapshot --at <build.py가 출력한 시간들>
npx --yes hyperframes@0.9.72 render --output ../final.mp4

# 4) 썸네일
python scripts/thumbnail.py $EP
```

## episode.json 한눈에 보기

- `scenes[]`: 대사 한 줄 = 장면 하나
  - `line`: 목소리 파일 이름 (`L01` → `audio/vo/L01.wav`)
  - `captions`: 자막 조각들. 목소리의 쉬는 지점에서 자동으로 넘어감
  - `bg`: 배경 이미지 (없으면 크림색 종이)
  - `keywords`: 위쪽 큰 글자 박스 (`part`부터 다음 키워드까지)
  - `items` / `texts` / `tags` / `stamps`: 스티커, 큰 숫자, 알약 모양 태그, 도장
    - 위치 `x, y, w` (1080×1920 기준), 등장 `part` + `at`초, `anim`: pop / drop / slide / fade / slam / none
    - 움직임 `bob`, `wobble`, `pulse`, `spin`, 사라짐 `hide_part`
  - `sfx`: 효과음 추가 (pop, drop, slide, slam 등장에는 자동으로 붙음)
- `end_card`: 마스코트 + 한 줄 + 출처 + "의학적 조언 아님"
- `bgm`: 목소리 밑에서 자동으로 작아지게 섞음

글자는 x 100–880, y 288–1248 안에 두세요 (쇼츠·릴스 공통 안전 영역).

## 포함하지 않은 것

- 배경음악·효과음 파일: 직접 받으세요 (예: Pixabay, 각 사이트의 라이선스를 따르세요).
- 모델 가중치, 글꼴 파일, 생성된 이미지·영상.

## 원칙

- 진짜 연구만, 출처(논문·DOI)를 설명란에.
- 결과는 **무엇과 비교한 값인지** 함께 말하고, 한계("아직 몰라요")를 꼭 넣기.
- 건강 조언 금지. "의학적 조언 아님" 표시.

## License

MIT (code and docs). Third-party tools, models, fonts and audio keep their own licenses.
