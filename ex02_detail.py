#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TTS (Text-to-Speech) 정밀 제어 시스템

이 스크립트는 두 가지 TTS 백엔드를 제공합니다:
1. eSpeak NG 백엔드: 정밀한 음성 제어 가능 (속도, 피치, 볼륨, 단어간격 등)
2. pyttsx3 백엔드: 간단한 폴백 옵션

주요 기능:
- 한국어 및 다국어 음성 합성
- WAV 파일 생성 및 스트리밍 재생
- ALSA 오디오 장치 관리 및 재시도 로직
- SSML 지원 (eSpeak NG)
- 임시 파일 자동 정리

사용 예시:
    python ex02_detail.py
"""

import os
import subprocess
import tempfile
import time
import pyttsx3

# =============================================================================
# eSpeak NG 백엔드 함수들 - 정밀한 음성 제어 가능
# =============================================================================

def esng_to_wav(text, wav_path, voice="ko", rate=170, pitch=40, amp=150, word_gap=3, ssml=False):
    """
    eSpeak NG 엔진을 사용하여 텍스트를 WAV 파일로 변환
    
    Args:
        text (str): 변환할 텍스트 내용
        wav_path (str): 출력할 WAV 파일 경로
        voice (str): 음성 설정 ("ko", "en-us+f3" 등 언어/보이스 variant 포함 가능)
        rate (int): 말하기 속도 (대략 WPM - Words Per Minute)
        pitch (int): 음높이 (0~99, 기본값 40 근처가 자연스러움)
        amp (int): 출력 증폭 (0~200, 기본값 150)
        word_gap (int): 단어 간격 (10ms 단위, 3이면 30ms)
        ssml (bool): 텍스트를 SSML로 해석할지 여부 (-m 플래그)
    
    Returns:
        None: WAV 파일이 지정된 경로에 생성됨
    
    Raises:
        subprocess.CalledProcessError: eSpeak NG 실행 실패 시
    """
    # eSpeak NG 명령어 구성: 음성, 속도, 피치, 증폭, 단어간격 설정
    cmd = ["espeak-ng", "-v", voice, "-s", str(rate), "-p", str(pitch), "-a", str(amp), "-g", str(word_gap)]
    
    # SSML 모드 활성화 (선택적)
    if ssml:
        cmd.append("-m")
    
    # WAV 파일로 출력하도록 설정
    cmd += ["-w", wav_path]
    
    # 표준입력으로 텍스트 전달 (UTF-8 인코딩)
    subprocess.run(cmd, input=text.encode("utf-8"), check=True)

def esng_play(text, device=None, voice="ko", rate=170, pitch=40, amp=150, word_gap=3, ssml=False):
    """
    eSpeak NG를 사용하여 텍스트를 실시간으로 스트리밍 재생
    
    임시 파일 없이 eSpeak NG → stdout(WAV) → aplay 파이프라인으로 직접 재생
    오디오 장치가 사용 중일 때 자동 재시도 로직 포함
    
    Args:
        text (str): 재생할 텍스트 내용
        device (str, optional): ALSA 오디오 장치명 (None이면 기본 장치 사용)
        voice (str): 음성 설정
        rate (int): 말하기 속도
        pitch (int): 음높이
        amp (int): 출력 증폭
        word_gap (int): 단어 간격
        ssml (bool): SSML 모드 사용 여부
    
    Returns:
        None: 성공적으로 재생 완료
    
    Raises:
        RuntimeError: 모든 재시도 후에도 재생 실패 시
    """
    # eSpeak NG 명령어 구성 (stdout으로 WAV 출력)
    es = ["espeak-ng", "-v", voice, "-s", str(rate), "-p", str(pitch), "-a", str(amp), "-g", str(word_gap), "--stdout"]
    if ssml:
        es.append("-m")
    
    # aplay 명령어 구성 (조용한 모드, WAV 형식, 선택적 장치 지정)
    ap = ["aplay", "-q", "-t", "wav"] + (["-D", device] if device else [])

    # 재시도 로직: 최대 3회 시도
    attempts = 3
    last_err = None
    
    for i in range(1, attempts + 1):
        p1 = None  # eSpeak NG 프로세스
        p2 = None  # aplay 프로세스
        
        try:
            # eSpeak NG 프로세스 시작 (stdin/stdout/stderr 파이프 연결)
            p1 = subprocess.Popen(es, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            # aplay 프로세스 시작 (eSpeak NG의 stdout을 stdin으로 연결)
            p2 = subprocess.Popen(ap, stdin=p1.stdout, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            
            # 부모 프로세스에서 p1.stdout 닫기 (파이프 백프레셔 방지)
            p1.stdout.close()
            
            # 텍스트를 eSpeak NG에 전달 후 EOF 신호
            p1.stdin.write(text.encode("utf-8"))
            p1.stdin.close()
            
            # aplay 프로세스 완료 대기 및 에러 메시지 수집
            _, aplay_err = p2.communicate()
            p1.wait()  # eSpeak NG 프로세스 완료 대기
            
            # eSpeak NG의 에러 메시지 수집
            espeak_err = p1.stderr.read() if p1.stderr else b""

            # 프로세스 종료 코드 확인
            aplay_rc = p2.returncode
            espeak_rc = p1.returncode
            
            # 성공 조건: aplay가 정상 종료되고 eSpeak NG도 정상 종료
            if aplay_rc == 0 and (espeak_rc == 0 or espeak_rc is None):
                time.sleep(0.01)  # 짧은 대기 후 정상 반환
                return

            # 에러 메시지 디코딩 및 저장
            aplay_err_msg = (aplay_err or b"").decode("utf-8", errors="ignore")
            espeak_err_msg = (espeak_err or b"").decode("utf-8", errors="ignore")
            last_err = f"aplay_rc={aplay_rc}, espeak_rc={espeak_rc}, aplay_err={aplay_err_msg.strip()}, espeak_err={espeak_err_msg.strip()}"
            
            # 오디오 장치 관련 에러인 경우 재시도
            if "audio open error" in aplay_err_msg or "Device or resource busy" in aplay_err_msg:
                time.sleep(0.08 * i)  # 점진적 대기 시간 증가
                continue
            break  # 다른 종류의 에러는 즉시 중단
            
        finally:
            # 프로세스 리소스 정리
            try:
                if p1 and p1.stderr:
                    p1.stderr.close()
            except:
                pass
            try:
                if p2 and p2.stderr:
                    p2.stderr.close()
            except:
                pass

    # 모든 재시도 실패 시 예외 발생
    raise RuntimeError(f"스트리밍 재생 실패: {last_err}")

# =============================================================================
# pyttsx3 백엔드 함수들 - 간단한 폴백 옵션
# =============================================================================

def pyttsx3_to_wav(text, wav_path, rate=170, voice_hint="ko"):
    """
    pyttsx3 라이브러리를 사용하여 텍스트를 WAV 파일로 변환
    
    eSpeak NG가 사용 불가능한 환경에서의 폴백 옵션
    정밀 제어는 제한적이지만 기본적인 TTS 기능 제공
    
    Args:
        text (str): 변환할 텍스트 내용
        wav_path (str): 출력할 WAV 파일 경로
        rate (int): 말하기 속도 (기본값 170)
        voice_hint (str): 원하는 음성 힌트 ("ko" 등)
    
    Returns:
        None: WAV 파일이 지정된 경로에 생성됨
    """
    # pyttsx3 엔진 초기화
    e = pyttsx3.init()
    
    # 말하기 속도 설정
    e.setProperty("rate", rate)
    
    # 한국어 보이스 자동 선택 시도 (환경에 따라 다를 수 있음)
    try:
        # 사용 가능한 모든 음성 목록 확인
        for v in e.getProperty("voices"):
            vid = getattr(v, "id", "")  # 음성 ID
            langs = [str(x) for x in getattr(v, "languages", [])]  # 지원 언어 목록
            
            # 음성 ID나 언어 목록에서 힌트와 일치하는 음성 찾기
            if voice_hint in vid or any(voice_hint in s for s in langs):
                e.setProperty("voice", v.id)
                break
    except Exception:
        # 음성 선택 실패 시 기본 음성 사용
        pass
    
    # 텍스트를 WAV 파일로 저장
    e.save_to_file(text, wav_path)
    
    # TTS 처리 완료까지 대기
    e.runAndWait()

def play_wav_device(device, wav_path):
    """
    aplay를 사용하여 WAV 파일을 지정된 오디오 장치로 재생
    
    오디오 장치가 사용 중일 때 자동 재시도 로직 포함
    ALSA 오디오 시스템과 호환되는 장치에서 사용
    
    Args:
        device (str): ALSA 오디오 장치명 (None이면 기본 장치 사용)
        wav_path (str): 재생할 WAV 파일 경로
    
    Returns:
        None: 성공적으로 재생 완료
    
    Raises:
        subprocess.CalledProcessError: aplay 실행 실패 시
        RuntimeError: 모든 재시도 후에도 장치 오류 지속 시
    """
    # aplay 명령어 구성: 조용한 모드, WAV 형식, 선택적 장치 지정, 파일 경로
    cmd = ["aplay", "-q", "-t", "wav"] + (["-D", device] if device else []) + [wav_path]
    
    # 재시도 로직: 최대 3회 시도
    attempts = 3
    
    for i in range(1, attempts + 1):
        # aplay 프로세스 실행 및 결과 수집
        proc = subprocess.run(cmd, capture_output=True)
        
        # 성공 시 즉시 반환
        if proc.returncode == 0:
            return
        
        # 에러 메시지 디코딩
        err = proc.stderr.decode("utf-8", errors="ignore") if proc.stderr else ""
        
        # 오디오 장치 관련 에러인 경우 재시도
        if "audio open error" in err or "Device or resource busy" in err:
            time.sleep(0.08 * i)  # 점진적 대기 시간 증가
            continue
        
        # 다른 종류의 에러는 즉시 예외 발생
        raise subprocess.CalledProcessError(proc.returncode, cmd, output=proc.stdout, stderr=proc.stderr)
    
    # 모든 재시도 실패 시 예외 발생
    raise RuntimeError(f"aplay 장치 오류 지속: {err.strip() if err else 'unknown error'}")


# =============================================================================
# 메인 실행 부분 - TTS 시스템 테스트 및 데모
# =============================================================================

if __name__ == "__main__":
    # =============================================================================
    # 설정 변수들
    # =============================================================================
    USE_ESPEAKNG = True   # TTS 백엔드 선택: True=eSpeak NG(정밀제어), False=pyttsx3(폴백)
    DEVICE = "default"    # ALSA 오디오 장치명 (dmix 등 공유 가능한 장치 권장)
    RATE = 170           # 말하기 속도 (WPM)
    TEXT = "장치 테스트 중입니다."  # TTS로 변환할 텍스트

    # =============================================================================
    # 임시 파일 준비
    # =============================================================================
    # 스크립트 디렉토리 기준으로 tmp 폴더 생성
    script_dir = os.path.dirname(os.path.abspath(__file__))
    tmp_dir = os.path.join(script_dir, "tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    # 임시 WAV 파일 생성 (자동 삭제되지 않도록 설정)
    with tempfile.NamedTemporaryFile(dir=tmp_dir, prefix="tts_", suffix=".wav", delete=False) as tmp:
        wav_path = tmp.name

    try:
        # =============================================================================
        # TTS 백엔드별 처리
        # =============================================================================
        if USE_ESPEAKNG:
            # eSpeak NG 백엔드 사용 (정밀 제어 가능)
            print("eSpeak NG 백엔드로 TTS 처리 중...")
            
            # 1단계: 텍스트를 WAV 파일로 변환
            esng_to_wav(
                TEXT,
                wav_path,
                voice="ko",     # 한국어 음성 (다른 언어: "en-us+f3" 등)
                rate=170,       # 말하기 속도 (-s 옵션)
                pitch=40,       # 음높이 (-p 옵션, 0~99)
                amp=150,        # 출력 증폭 (-a 옵션, 0~200)
                word_gap=3,     # 단어 간격 (-g 옵션, 10ms 단위)
                ssml=False      # SSML 모드 사용 여부 (-m 옵션)
            )
            
            # 2단계: 지정된 오디오 장치로 WAV 파일 재생
            play_wav_device(DEVICE, wav_path)
            
            print("eSpeak NG TTS 재생 완료!")

            # (참고) 임시 파일 없이 바로 스트리밍 재생하는 방법:
            # esng_play(TEXT, device=DEVICE, voice="ko", rate=170, pitch=40, amp=150, word_gap=3, ssml=False)
            
        else:
            # pyttsx3 백엔드 사용 (폴백 옵션, 정밀 제어 제한적)
            print("pyttsx3 백엔드로 TTS 처리 중...")
            
            # 1단계: 텍스트를 WAV 파일로 변환
            pyttsx3_to_wav(TEXT, wav_path, rate=RATE, voice_hint="ko")
            
            # 2단계: 지정된 오디오 장치로 WAV 파일 재생
            play_wav_device(DEVICE, wav_path)
            
            print("pyttsx3 TTS 재생 완료!")

    finally:
        # =============================================================================
        # 임시 파일 정리
        # =============================================================================
        if os.path.exists(wav_path):
            try:
                os.remove(wav_path)
                print(f"임시 파일 정리 완료: {wav_path}")
            except OSError as e:
                print(f"임시 파일 삭제 실패: {e}")
