#!/bin/bash
# quick_setup.sh - 빠른 설정 스크립트

echo "🚀 타로 상담 서비스 빠른 설정"
echo "=============================="

# 현재 디렉토리 확인
CURRENT_DIR=$(pwd)
if [[ ! "$CURRENT_DIR" == */Tarot_chat ]]; then
    echo "❌ 잘못된 디렉토리입니다."
    echo "   다음 명령어로 이동하세요:"
    echo "   cd /Users/zirran/project/Tarot_chat"
    exit 1
fi

# Secret Key가 이미 설정되었는지 확인
if ! grep -q "your-secret-key-here" .env; then
    echo "✅ Secret Key가 이미 설정되어 있습니다."
else
    echo "🔐 Secret Key를 생성합니다..."
    SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
    
    # .env 파일 백업
    cp .env .env.backup
    
    # Secret Key 업데이트
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        sed -i '' "s/your-secret-key-here/$SECRET_KEY/g" .env
    else
        # Linux
        sed -i "s/your-secret-key-here/$SECRET_KEY/g" .env
    fi
    
    echo "✅ Secret Key가 설정되었습니다!"
fi

# 데이터 파일 복사
if [ ! -f "data/tarot_all_combined_cleaned.csv" ]; then
    echo "📁 타로 카드 데이터 파일 복사..."
    cp ../tarot_all_combined_cleaned.csv data/ 2>/dev/null || {
        echo "⚠️  데이터 파일을 찾을 수 없습니다."
        echo "   수동으로 복사해주세요:"
        echo "   cp /Users/zirran/project/tarot_all_combined_cleaned.csv data/"
    }
fi

echo ""
echo "✅ 설정 완료!"
echo ""
echo "이제 다음 명령어로 서비스를 시작하세요:"
echo "./start_service.sh"
