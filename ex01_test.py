import pyttsx3
e = pyttsx3.init()        # 리눅스에선 내부적으로 eSpeak NG 사용
e.setProperty("rate", 170)
e.say("pyttsx3로 간단 테스트 합니다.")
e.runAndWait()
