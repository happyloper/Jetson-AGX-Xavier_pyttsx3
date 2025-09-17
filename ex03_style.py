import subprocess
import time
import threading
import re

# =============================================================================
# 설정 상수
# =============================================================================
DEVICE = "default"      # 공유 가능한 ALSA 디바이스(dmix 경유). 필요 시 /device로 변경
VOICE = "ko"            # 한국어
BASE_RATE = 170         # espeak-ng 기본 옵션(SSML과 합쳐짐)
BASE_PITCH = 40
BASE_AMP = 150
BASE_GAP = 3

# 오디오 재생 동기화를 위한 락
_audio_lock = threading.Lock()

# =============================================================================
# TTS 재생 함수
# =============================================================================
def esng_play(text, device=None, voice="ko", rate=170, pitch=40, amp=150, word_gap=3, ssml=False):
    """
    espeak-ng와 aplay를 사용하여 TTS 재생
    
    Args:
        text: 재생할 텍스트
        device: 오디오 디바이스 (기본값: None)
        voice: 음성 언어 (기본값: "ko")
        rate: 말하기 속도 (기본값: 170)
        pitch: 음높이 (기본값: 40)
        amp: 음량 (기본값: 150)
        word_gap: 단어 간격 (기본값: 3)
        ssml: SSML 모드 사용 여부 (기본값: False)
    """
    with _audio_lock:  # 동시 재생 방지
        # espeak-ng 명령어 구성
        espeak_cmd = [
            "espeak-ng", "-v", voice, "-s", str(rate), 
            "-p", str(pitch), "-a", str(amp), "-g", str(word_gap), "--stdout"
        ]
        if ssml:
            espeak_cmd.append("-m")
        
        # aplay 명령어 구성
        aplay_cmd = ["aplay", "-q", "-t", "wav"]
        if device:
            aplay_cmd.extend(["-D", device])

        return _execute_tts_pipeline(espeak_cmd, aplay_cmd, text)


def _execute_tts_pipeline(espeak_cmd, aplay_cmd, text):
    """TTS 파이프라인 실행 및 오류 처리"""
    max_attempts = 3
    last_err = None
    
    for attempt in range(1, max_attempts + 1):
        p1 = None
        p2 = None
        
        try:
            # espeak-ng → aplay 파이프라인 구성
            p1 = subprocess.Popen(
                espeak_cmd, 
                stdin=subprocess.PIPE, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE
            )
            p2 = subprocess.Popen(
                aplay_cmd, 
                stdin=p1.stdout, 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.PIPE
            )

            # p1의 stdout 파이프는 부모에서 닫아 back-pressure 방지
            p1.stdout.close()

            # 텍스트 전달 후 stdin 닫기 (EOF 알림)
            p1.stdin.write(text.encode("utf-8"))
            p1.stdin.close()

            # 프로세스 완료 대기
            _, aplay_err = p2.communicate()
            p1.wait()
            espeak_err = p1.stderr.read() if p1.stderr else b""

            # 성공 확인
            if _is_success(p1.returncode, p2.returncode):
                time.sleep(0.02)  # 장치 해제 타이밍 문제 최소화
                return

            # 오류 처리
            last_err = _format_error_message(p1.returncode, p2.returncode, aplay_err, espeak_err)
            
            if _should_retry(aplay_err):
                time.sleep(0.08 * attempt)
                continue
            
            break

        except Exception as e:
            last_err = str(e)
            _cleanup_processes(p1, p2)
            break
        finally:
            _close_file_handles(p1, p2)

    raise RuntimeError(f"TTS 재생 실패: {last_err}")


def _is_success(espeak_rc, aplay_rc):
    """프로세스 성공 여부 확인"""
    return aplay_rc == 0 and (espeak_rc == 0 or espeak_rc is None)


def _format_error_message(espeak_rc, aplay_rc, aplay_err, espeak_err):
    """오류 메시지 포맷팅"""
    aplay_err_msg = (aplay_err or b"").decode("utf-8", errors="ignore").strip()
    espeak_err_msg = (espeak_err or b"").decode("utf-8", errors="ignore").strip()
    return f"aplay_rc={aplay_rc}, espeak_rc={espeak_rc}, aplay_err={aplay_err_msg}, espeak_err={espeak_err_msg}"


def _should_retry(aplay_err):
    """재시도 여부 확인"""
    aplay_err_msg = (aplay_err or b"").decode("utf-8", errors="ignore")
    return "audio open error" in aplay_err_msg or "Device or resource busy" in aplay_err_msg


def _cleanup_processes(p1, p2):
    """프로세스 정리"""
    for process in [p1, p2]:
        if process:
            try:
                process.terminate()
                process.wait(timeout=0.5)
            except:
                pass


def _close_file_handles(p1, p2):
    """파일 핸들 정리"""
    for process in [p1, p2]:
        if process and process.stderr:
            try:
                process.stderr.close()
            except:
                pass

# =============================================================================
# 음성 스타일 샘플 데이터
# =============================================================================
SAMPLES = [
    # 1) 밝고 경쾌한 톤
    ("밝고 경쾌",
     """<speak xml:lang="ko-KR">
         <prosody rate="fast" pitch="high" volume="loud">
           안녕하세요! 테스트를 시작해 볼게요.
         </prosody>
         <break time="150ms"/>
         <prosody rate="fast" pitch="high" volume="loud">
           모든 준비가 되었어요!
         </prosody>
       </speak>"""),

    # 2) 차분하고 안심시키는 톤
    ("차분·안심",
     """<speak xml:lang="ko-KR">
         <prosody rate="slow" pitch="low" volume="medium">
           천천히 진행하겠습니다.
         </prosody>
         <break time="400ms"/>
         <prosody rate="slow" pitch="low" volume="soft">
           걱정하지 마세요. 지금 상태는 안정적이에요.
         </prosody>
       </speak>"""),

    # 3) 긴박하고 급한 톤
    ("긴박·급함",
     """<speak xml:lang="ko-KR">
         <prosody rate="x-fast" pitch="high" volume="loud">
           지금 즉시 확인이 필요합니다!
         </prosody>
         <break time="80ms"/>
         <prosody rate="x-fast" pitch="high" volume="loud">
           준비가 되면 바로 진행하세요!
         </prosody>
       </speak>"""),

    # 4) 설명하고 가이드하는 톤
    ("설명·가이드톤",
     """<speak xml:lang="ko-KR">
         <prosody rate="medium" pitch="medium" volume="medium">
           첫 번째 단계, 연결 상태를 확인합니다.
         </prosody>
         <break time="250ms"/>
         <prosody rate="medium" pitch="medium" volume="medium">
           다음으로, 장치를 선택하고 출력을 테스트합니다.
         </prosody>
       </speak>"""),

    # 5) 실망스럽고 낮은 톤
    ("낮은 톤(실망)",
     """<speak xml:lang="ko-KR">
         <prosody rate="slow" pitch="x-low" volume="soft">
           아쉽지만, 예상대로 되지 않았습니다.
         </prosody>
         <break time="350ms"/>
         <prosody rate="slow" pitch="low" volume="soft">
           다시 시도해 보겠습니다.
         </prosody>
       </speak>"""),

    # 6) 단호하고 강조하는 톤
    ("단호·강조",
     """<speak xml:lang="ko-KR">
         <prosody rate="medium" pitch="high" volume="loud">
           지금 설정을 그대로 유지하세요.
         </prosody>
         <break time="120ms"/>
         <prosody rate="medium" pitch="high" volume="loud">
           불필요한 변경은 금지합니다.
         </prosody>
       </speak>"""),

    # 7) 질문하고 확인하는 톤
    ("질문·확인",
     """<speak xml:lang="ko-KR">
         <prosody rate="medium" pitch="medium" volume="medium">
           연결이 완료되었나요?
         </prosody>
         <break time="200ms"/>
         <prosody rate="medium" pitch="high" volume="medium">
           테스트를 시작해도 될까요?
         </prosody>
       </speak>"""),

    # 8) 속삭임 느낌의 톤 (낮은 볼륨·낮은 피치·느린 속도로 분위기 연출)
    ("속삭임 느낌",
     """<speak xml:lang="ko-KR">
         <prosody rate="x-slow" pitch="low" volume="x-soft">
           지금은 조용히 진행할게요.
         </prosody>
         <break time="300ms"/>
         <prosody rate="slow" pitch="low" volume="x-soft">
           소리를 줄이고 집중해 주세요.
         </prosody>
       </speak>"""),
]

# =============================================================================
# 유틸리티 함수
# =============================================================================
def extract_dialogue_from_ssml(ssml):
    """SSML에서 실제 대사 텍스트 추출"""
    text_content = re.findall(r'<prosody[^>]*>([^<]+)</prosody>', ssml)
    return ' '.join([text.strip() for text in text_content if text.strip()])


def play_style_samples():
    """음성 스타일 샘플들을 순차적으로 재생"""
    for label, ssml in SAMPLES:
        dialogue = extract_dialogue_from_ssml(ssml)
        
        print(f"[재생] {label}")
        print(f"대사: {dialogue}")
        
        esng_play(
            ssml,
            device=DEVICE,
            voice=VOICE,
            rate=BASE_RATE,
            pitch=BASE_PITCH,
            amp=BASE_AMP,
            word_gap=BASE_GAP,
            ssml=True,
        )
        time.sleep(0.6)  # 샘플 사이 간격


# =============================================================================
# 메인 실행부
# =============================================================================
if __name__ == "__main__":
    play_style_samples()
