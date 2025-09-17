# -*- coding: utf-8 -*-
import sys
import readline  # for input history and better UX on CLI
from ex03_style import (
    esng_play,
    DEVICE as DEFAULT_DEVICE,
    VOICE as DEFAULT_VOICE,
    BASE_RATE as DEFAULT_RATE,
    BASE_PITCH as DEFAULT_PITCH,
    BASE_AMP as DEFAULT_AMP,
    BASE_GAP as DEFAULT_GAP,
)


HELP_TEXT = (
    "명령어:\n"
    "  /quit | /exit          종료\n"
    "  /help                  도움말 표시\n"
    "  /voice <esng-voice>    음성 변경 (예: ko, ko+f2)\n"
    "  /device <alsa-dev>     ALSA 장치 설정 (예: plughw:0,0)\n"
    "  /rate <num>            말하기 속도 (기본: {rate})\n"
    "  /pitch <num>           피치 (기본: {pitch})\n"
    "  /amp <num>             볼륨(앰프) (기본: {amp})\n"
    "  /gap <num-ms>          단어 간 간격(ms) (기본: {gap})\n"
    "입력 팁:\n"
    "  - SSML을 그대로 입력하려면 <speak ...> 로 시작하면 자동으로 SSML로 처리됩니다.\n"
    "  - 일반 문장은 그대로 치면 즉시 재생됩니다.\n"
).format(rate=DEFAULT_RATE, pitch=DEFAULT_PITCH, amp=DEFAULT_AMP, gap=DEFAULT_GAP)


def is_ssml(text: str) -> bool:
    stripped = text.lstrip()
    return stripped.startswith("<speak")


def main() -> int:
    device = DEFAULT_DEVICE
    voice = DEFAULT_VOICE
    rate = DEFAULT_RATE
    pitch = DEFAULT_PITCH
    amp = DEFAULT_AMP
    gap = DEFAULT_GAP

    print("실시간 TTS 입력 모드입니다. 문장을 입력하면 바로 재생합니다.")
    print("'/help' 를 입력하면 명령어를 볼 수 있습니다. 종료: /quit")

    try:
        while True:
            try:
                line = input("> ").strip()
            except EOFError:
                # e.g., Ctrl+D
                print()
                break

            if not line:
                continue

            if line in {"/quit", "/exit"}:
                break

            if line == "/help":
                print(HELP_TEXT)
                continue

            if line.startswith("/voice "):
                voice = line.split(" ", 1)[1].strip()
                print(f"[설정] voice = {voice}")
                continue

            if line.startswith("/device "):
                device = line.split(" ", 1)[1].strip()
                print(f"[설정] device = {device}")
                continue

            if line.startswith("/rate "):
                try:
                    rate = int(line.split(" ", 1)[1].strip())
                    print(f"[설정] rate = {rate}")
                except ValueError:
                    print("[오류] 숫자를 입력하세요. 예) /rate 170")
                continue

            if line.startswith("/pitch "):
                try:
                    pitch = int(line.split(" ", 1)[1].strip())
                    print(f"[설정] pitch = {pitch}")
                except ValueError:
                    print("[오류] 숫자를 입력하세요. 예) /pitch 40")
                continue

            if line.startswith("/amp "):
                try:
                    amp = int(line.split(" ", 1)[1].strip())
                    print(f"[설정] amp = {amp}")
                except ValueError:
                    print("[오류] 숫자를 입력하세요. 예) /amp 150")
                continue

            if line.startswith("/gap "):
                try:
                    gap = int(line.split(" ", 1)[1].strip())
                    print(f"[설정] gap = {gap}")
                except ValueError:
                    print("[오류] 숫자를 입력하세요. 예) /gap 3")
                continue

            # 텍스트 재생
            try:
                ssml = is_ssml(line)
                esng_play(
                    line,
                    device=device,
                    voice=voice,
                    rate=rate,
                    pitch=pitch,
                    amp=amp,
                    word_gap=gap,
                    ssml=ssml,
                )
            except FileNotFoundError as e:
                print("[오류] espeak-ng 또는 aplay 가 설치되지 않았습니다.")
                print(f"       {e}")
            except Exception as e:
                print(f"[오류] 재생 중 문제 발생: {e}")

    except KeyboardInterrupt:
        print("\n종료합니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())


