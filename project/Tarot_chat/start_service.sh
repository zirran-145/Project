#!/bin/bash
# start_service.sh - 타로 상담 서비스 시작 스크립트

echo "🔮 타로 상담 서비스를 시작합니다..."
echo "======================================"

# 1. 권한 설정
echo "1️⃣ 스크립트 실행 권한 설정..."
chmod +x *.sh

# 2. Secret Key 확인
if grep -q "your-secret-key-here" .env; then
    echo "⚠️  Flask Secret Key가 설정되지 않았습니다."
    echo "   python generate_secret_key.py 를 실행하여 키를 생성하고"
    echo "   .env 파일의 FLASK_SECRET_KEY를 업데이트하세요."
    exit 1
fi

# 3. 데이터 파일 복사
if [ ! -f "data/tarot_all_combined_cleaned.csv" ]; then
    echo "2️⃣ 타로 카드 데이터 파일 복사..."
    ./copy_data.sh
fi

# 4. 가상환경 생성 및 활성화
if [ ! -d "venv" ]; then
    echo "3️⃣ Python 가상환경 생성..."
    python3 -m venv venv
fi

echo "4️⃣ 가상환경 활성화..."
source venv/bin/activate

# 5. 패키지 설치
echo "5️⃣ 필요한 패키지 설치..."
pip install --upgrade pip
pip install -r requirements.txt

# 6. 환경 변수 로드 테스트
echo "6️⃣ 환경 설정 확인..."
python -c "
from dotenv import load_dotenv
import os
load_dotenv()
api_key = os.getenv('OPENAI_API_KEY', '')
if api_key and not api_key.startswith('sk-your'):
    print('✅ OpenAI API 키: 설정됨')
else:
    print('❌ OpenAI API 키: 미설정')
    exit(1)
"

if [ $? -ne 0 ]; then
    echo "환경 설정에 문제가 있습니다."
    exit 1
fi

# 7. 서버 시작
echo ""
echo "🚀 Flask 서버를 시작합니다!"
echo "======================================"
echo "📌 접속 주소: http://localhost:5000"
echo "📌 종료: Ctrl+C"
echo "======================================"
echo ""

# Flask 앱 실행
python app.py
