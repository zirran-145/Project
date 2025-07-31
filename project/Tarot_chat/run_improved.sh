#!/bin/bash
# run_improved.sh
# 개선된 타로 상담 서비스 실행 스크립트

echo "🔮 타로 상담 서비스 (개선 버전) 시작하기"
echo "=================================="

# Python 가상환경 활성화
if [ -d "venv" ]; then
    echo "✅ 가상환경 활성화 중..."
    source venv/bin/activate
else
    echo "❌ 가상환경이 없습니다. setup.sh를 먼저 실행하세요."
    exit 1
fi

# .env 파일 확인
if [ ! -f ".env" ]; then
    echo "❌ .env 파일이 없습니다."
    echo "📝 .env.example을 복사하여 .env 파일을 만들고 API 키를 설정하세요."
    cp .env.example .env
    echo "✅ .env 파일이 생성되었습니다. API 키를 설정해주세요."
    exit 1
fi

# 필요한 디렉토리 생성
echo "📁 필요한 디렉토리 생성 중..."
mkdir -p consultations
mkdir -p logs
mkdir -p data

# 타로 카드 데이터 확인
if [ ! -f "data/tarot_all_combined_cleaned.csv" ]; then
    echo "❌ 타로 카드 데이터가 없습니다."
    echo "📝 data/tarot_all_combined_cleaned.csv 파일을 추가해주세요."
    exit 1
fi

# 개선된 백엔드 파일이 있는지 확인
if [ -f "tarot_chat_backend_improved.py" ]; then
    echo "✅ 개선된 백엔드 파일 사용"
    cp tarot_chat_backend_improved.py tarot_chat_backend.py
fi

# 개선된 앱 파일이 있는지 확인
if [ -f "app_improved.py" ]; then
    echo "✅ 개선된 앱 파일로 실행"
    export FLASK_APP=app_improved.py
else
    export FLASK_APP=app.py
fi

# Flask 개발 모드 설정
export FLASK_ENV=development
export FLASK_DEBUG=1

# 포트 설정 (기본값: 5000)
PORT=${FLASK_PORT:-5000}

echo ""
echo "🚀 서버 시작 중..."
echo "📍 주소: http://localhost:$PORT"
echo ""
echo "종료하려면 Ctrl+C를 누르세요."
echo "=================================="

# Flask 실행
python -m flask run --host=0.0.0.0 --port=$PORT
