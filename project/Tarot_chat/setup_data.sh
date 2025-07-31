#!/bin/bash
# setup_data.sh - 데이터 파일 설정 스크립트

echo "🔄 타로 카드 데이터 파일을 복사합니다..."

# 타로 카드 CSV 파일 복사
if [ -f "../tarot_all_combined_cleaned.csv" ]; then
    cp ../tarot_all_combined_cleaned.csv data/
    echo "✅ tarot_all_combined_cleaned.csv 파일이 복사되었습니다."
else
    echo "❌ tarot_all_combined_cleaned.csv 파일을 찾을 수 없습니다."
    echo "   ../tarot_all_combined_cleaned.csv 경로에 파일을 배치해주세요."
fi

# 권한 설정
chmod -R 755 data/
echo "✅ 데이터 폴더 권한이 설정되었습니다."
