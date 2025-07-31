#!/bin/bash
# run.sh - 타로 상담 웹 애플리케이션 실행 스크립트

echo "🔮 타로 상담 웹 애플리케이션을 시작합니다..."

# 가상환경 확인
if [ ! -d "venv" ]; then
    echo "📦 가상환경을 생성합니다..."
    python3 -m venv venv
fi

# 가상환경 활성화
echo "🔄 가상환경을 활성화합니다..."
source venv/bin/activate

# 패키지 설치 확인
echo "📚 필요한 패키지를 확인합니다..."
pip install -r requirements.txt

# 환경 변수 확인
if [ ! -f ".env" ]; then
    echo "⚠️  .env 파일이 없습니다. .env.example을 복사해주세요."
    exit 1
fi

# OpenAI API 키 확인
if grep -q "sk-your-actual-api-key-here" .env; then
    echo "⚠️  .env 파일에 실제 OpenAI API 키를 설정해주세요."
    exit 1
fi

# 데이터 파일 확인
if [ ! -f "data/tarot_all_combined_cleaned.csv" ]; then
    echo "⚠️  타로 카드 데이터 파일이 없습니다."
    echo "   data/tarot_all_combined_cleaned.csv 파일을 배치해주세요."
    exit 1
fi

# 서버 시작
echo "🚀 Flask 서버를 시작합니다..."
echo "   브라우저에서 http://localhost:5000 으로 접속하세요."
echo "   종료하려면 Ctrl+C를 누르세요."
python app.py
