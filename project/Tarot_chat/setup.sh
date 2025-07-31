#!/bin/bash
# setup.sh - 초기 설정 스크립트

echo "🔧 타로 상담 프로젝트 초기 설정을 시작합니다..."

# 실행 권한 부여
echo "📝 스크립트 실행 권한을 설정합니다..."
chmod +x run.sh
chmod +x setup_data.sh

# 디렉토리 생성
echo "📁 필요한 디렉토리를 생성합니다..."
mkdir -p data
mkdir -p logs
mkdir -p consultations
mkdir -p static/images

# .env 파일 생성
if [ ! -f ".env" ]; then
    echo "📋 .env 파일을 생성합니다..."
    cp .env.example .env
    echo "⚠️  .env 파일에 OpenAI API 키를 설정해주세요!"
fi

# 가상환경 생성
if [ ! -d "venv" ]; then
    echo "🐍 Python 가상환경을 생성합니다..."
    python3 -m venv venv
fi

echo "✅ 초기 설정이 완료되었습니다!"
echo ""
echo "다음 단계:"
echo "1. .env 파일을 열어 OPENAI_API_KEY를 설정하세요"
echo "2. data/tarot_all_combined_cleaned.csv 파일을 준비하세요"
echo "3. ./run.sh 명령으로 서버를 실행하세요"
