#!/usr/bin/env python3
# generate_secret_key.py
import secrets

print("🔐 Flask Secret Key 생성기")
print("-" * 40)
print("아래 키를 복사해서 .env 파일의 FLASK_SECRET_KEY에 붙여넣으세요:")
print()
print(secrets.token_hex(32))
print()
print("⚠️  이 키는 절대 공개하지 마세요!")
