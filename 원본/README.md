의존성 패키지 설치 스크립트

pip install customtkinter pyaudio numpy pillow psutil gputil keyring openai google-generativeai

# -VTS
# 꼬순이 VTS (Virtual AI Partner) v1.0 💖

꼬순이 VTS는 최신 AI 기술(GPT-4o, Gemini, OpenAI Whisper, Google Cloud TTS)을 결합하여 사용자와 음성으로 대화하고 화면을 함께 분석하는 **개인 맞춤형 AI 가상 파트너** 솔루션입니다.

## 🌟 주요 특징
- **지능형 음성 인식 (STT)**: OpenAI Whisper를 사용하여 높은 정확도로 음성을 인식하며, 사용자가 설정한 '유사 호칭' 기능을 통해 발음 오차를 자동으로 보정합니다.
- **감성적 음성 합성 (TTS)**: OpenAI 및 Google Cloud TTS 엔진을 지원하며, 자체 보간 엔진을 통해 목소리의 피치(Pitch)와 속도를 자유롭게 튜닝할 수 있습니다.
- **화면 분석 (Vision)**: "화면 봐"라는 음성 명령만으로 현재 사용자의 화면을 캡처하고 GPT-4o가 내용을 실시간으로 분석하여 대화에 반영합니다.
- **안전한 API 관리**: `keyring` 라이브러리를 통해 사용자의 API 키를 Windows 시스템 보안 저장소에 암호화하여 보관합니다.
- **자동 파일 관리**: 시스템 운영 중 발생하는 임시 오디오 파일을 실시간으로 자동 삭제하여 쾌적한 환경을 유지합니다.

## 🚀 빠른 시작
1. `Python 3.10+` 환경을 준비합니다.
2. `vt.py(run.bat)`를 실행하면 필요한 라이브러리가 자동으로 설치됩니다.
3. [API 키] 탭에 OpenAI 및 Google Cloud API 키를 입력합니다.
4. "시스템 가동" 버튼을 누르고 "XX아"라고 불러보세요!

## 🛠 기술 스택
- **Language**: Python
- **GUI**: CustomTkinter
- **AI Models**: GPT-4o, Gemini 2.0 Pro, Whisper-1
- **Audio Control**: PyAudio, Pygame, NumPy

버전 12로 나오는 이유는 그냥 재미니로 많이 수정하다보니 그렇게 됐습니다 하드코딩으로 대충 쓰다가 업그레이드 차후에는

로컬 위스퍼 터보 V3(양자화 기술 / CT적용)해서 가장 비싼 위스퍼 STT를 하이브리드로 대체 할 수 있도록 업글 예정입니다.

<img width="741" height="773" alt="image" src="https://github.com/user-attachments/assets/70be1891-c268-4342-ae06-27718c220a1e" />

이런식으로 출력(가상케이블)을 VTS로 되먹이면, 립싱크를 지원합니다.

문의사항은 이슈란에 남겨주세요 사용법 등
