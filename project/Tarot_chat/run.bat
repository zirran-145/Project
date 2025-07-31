@echo off
REM run.bat - 타로 상담 웹 애플리케이션 실행 스크립트 (Windows)

echo 🔮 타로 상담 웹 애플리케이션을 시작합니다...

REM 가상환경 확인
if not exist "venv" (
    echo 📦 가상환경을 생성합니다...
    python -m venv venv
)

REM 가상환경 활성화
echo 🔄 가상환경을 활성화합니다...
call venv\Scripts\activate

REM 패키지 설치 확인
echo 📚 필요한 패키지를 확인합니다...
pip install -r requirements.txt

REM 환경 변수 확인
if not exist ".env" (
    echo ⚠️  .env 파일이 없습니다. .env.example을 복사해주세요.
    pause
    exit /b 1
)

REM 데이터 파일 확인
if not exist "data\tarot_all_combined_cleaned.csv" (
    echo ⚠️  타로 카드 데이터 파일이 없습니다.
    echo    data\tarot_all_combined_cleaned.csv 파일을 배치해주세요.
    pause
    exit /b 1
)

REM 서버 시작
echo 🚀 Flask 서버를 시작합니다...
echo    브라우저에서 http://localhost:5000 으로 접속하세요.
echo    종료하려면 Ctrl+C를 누르세요.
python app.py
