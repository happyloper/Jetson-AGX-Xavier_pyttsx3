# Jetson AGX Xavier TTS 테스트 코드

Jetson AGX Xavier에서 한국어 TTS 테스트용 Python 코드들입니다. eSpeak NG와 pyttsx3를 사용해서 음성 합성 기능을 테스트해볼 수 있습니다.

**⚠️ 주의: AI로 생성된 코드라 완벽하지 않을 수 있습니다. 사용하시는 분의 책임하에 사용해주세요.**

## 📁 파일 구조

### 핵심 파일들

- **`ex01_test.py`** - 기본 TTS 테스트 스크립트
- **`ex02_detail.py`** - 정밀한 TTS 제어 시스템 (메인 백엔드)
- **`ex03_style.py`** - 다양한 음성 스타일 샘플 및 재생 기능
- **`ex04_style_cli.py`** - 대화형 CLI 인터페이스

## 기능

- **eSpeak NG**: 정밀한 음성 제어 (속도, 피치, 볼륨 등)
- **pyttsx3**: 간단한 폴백 옵션
- **SSML 지원**: 다양한 음성 스타일 (밝은 톤, 차분한 톤, 긴박한 톤 등)
- **오디오 장치 관리**: ALSA 지원, 자동 재시도

## 사용법

```bash
# 기본 테스트
python ex01_test.py

# 정밀 제어 시스템
python ex02_detail.py

# 음성 스타일 샘플 재생
python ex03_style.py

# 대화형 CLI 모드
python ex04_style_cli.py
```

## CLI 명령어 (ex04_style_cli.py)

- `/voice <esng-voice>` - 음성 변경 (예: ko, ko+f2)
- `/device <alsa-dev>` - ALSA 장치 설정 (예: plughw:0,0)
- `/rate <num>` - 말하기 속도 (기본: 170)
- `/pitch <num>` - 피치 (기본: 40)
- `/amp <num>` - 볼륨(앰프) (기본: 150)
- `/gap <num-ms>` - 단어 간 간격(ms) (기본: 3)
- `/quit` 또는 `/exit` - 종료
- `/help` - 도움말 표시

**입력 팁:**
- SSML을 그대로 입력하려면 `<speak ...>` 로 시작하면 자동으로 SSML로 처리됩니다.
- 일반 문장은 그대로 치면 즉시 재생됩니다.

## 설치 & 동작 확인 (우분투/Jetson AGX Xavier)

```bash
# 패키지 설치
sudo apt update
sudo apt install espeak-ng espeak-ng-data libespeak-ng1 alsa-utils
pip install --upgrade pyttsx3

# CLI 바로 테스트
espeak-ng -v ko "안녕하세요. e스피크 엔진 테스트입니다."
```

## 파이썬 기본 테스트

```python
import pyttsx3
e = pyttsx3.init()  # 리눅스에선 espeak 드라이버

# 한국어 보이스 선택(있으면)
for v in e.getProperty("voices"):
    vid = getattr(v, "id", "")
    langs = [str(x) for x in getattr(v, "languages", [])]
    if "ko" in vid or any("ko" in s for s in langs):
        e.setProperty("voice", v.id)
        break

e.setProperty("rate", 170)
e.say("안녕하세요. 제트슨에서 e스피크 엔지이를 사용합니다.")
e.runAndWait()
```

## SSML 예제

```xml
<speak xml:lang="ko-KR">
  <prosody rate="fast" pitch="high" volume="loud">
    안녕하세요! 테스트를 시작해 볼게요.
  </prosody>
  <break time="150ms"/>
  <prosody rate="fast" pitch="high" volume="loud">
    모든 준비가 되었어요!
  </prosody>
</speak>
```

**사용 가능한 속성:**
- `rate`: "slow", "medium", "fast", "x-fast", "x-slow"
- `pitch`: "low", "medium", "high", "x-low", "x-high"  
- `volume`: "soft", "medium", "loud", "x-soft", "x-loud"
- `break time`: "80ms", "150ms", "200ms", "250ms", "300ms", "350ms", "400ms"

## 파일별 기능

- **ex01_test.py**: pyttsx3 기본 테스트
- **ex02_detail.py**: eSpeak NG + pyttsx3 이중 백엔드, 정밀 제어
- **ex03_style.py**: 8가지 음성 스타일 샘플 (밝은 톤, 차분한 톤, 긴박한 톤 등)
- **ex04_style_cli.py**: 실시간 입력/재생 CLI 인터페이스
