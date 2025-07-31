# 🔮 타로 상담 웹 애플리케이션

AI 기반 타로 카드 상담 서비스입니다. 사용자의 고민을 들어주고 적절한 타로 카드를 추천해드립니다.

## 📋 주요 기능

- **실시간 대화형 상담**: 자연스러운 대화를 통해 고민 상담
- **AI 기반 분석**: GPT-4를 활용한 심층적인 상담 분석
- **타로 카드 추천**: 한국어 임베딩 모델을 활용한 맞춤형 카드 추천
- **상담 기록 관리**: 과거 상담 내역 조회 및 다운로드

## 🚀 설치 및 실행

### 1. 사전 요구사항

- Python 3.8 이상
- OpenAI API 키

### 2. 프로젝트 설정

```bash
# 1. 저장소 클론
git clone [repository-url]
cd Tarot_chat

# 2. 환경 변수 설정
cp .env.example .env
# .env 파일을 열어 OPENAI_API_KEY를 실제 키로 변경

# 3. 타로 카드 데이터 준비
# data/tarot_all_combined_cleaned.csv 파일 배치
```

### 3. 실행

#### Mac/Linux
```bash
chmod +x run.sh
./run.sh
```

#### Windows
```cmd
run.bat
```

### 4. 접속

브라우저에서 http://localhost:5000 접속

## 📁 프로젝트 구조

```
Tarot_chat/
├── app.py                          # Flask 메인 서버
├── tarot_chat_backend.py          # 상담 분석 백엔드
├── tarot_embedding_recommender.py  # 카드 추천 시스템
├── requirements.txt               # Python 패키지 의존성
├── .env                          # 환경 변수 (생성 필요)
├── templates/                    # HTML 템플릿
│   ├── base.html
│   ├── index.html
│   ├── history.html
│   └── ...
├── static/                       # 정적 파일
│   ├── css/
│   └── js/
├── data/                        # 데이터 파일
│   └── tarot_all_combined_cleaned.csv
└── consultations/               # 상담 기록
```

## 🛠 기술 스택

- **Backend**: Flask, Python
- **AI/ML**: OpenAI GPT-4, Sentence Transformers
- **Frontend**: HTML5, CSS3, JavaScript
- **Database**: JSON 파일 (추후 DB 마이그레이션 가능)

## 📝 사용 방법

1. **상담 시작**: 메인 페이지에서 "상담 시작하기" 클릭
2. **대화 진행**: 자연스럽게 고민을 이야기
3. **카드 추천**: 충분한 정보가 수집되면 자동으로 3개의 타로 카드 추천
4. **기록 확인**: 상담 기록 페이지에서 과거 상담 내역 확인

## ⚙️ 환경 설정

### 필수 환경 변수

- `OPENAI_API_KEY`: OpenAI API 키 (필수)
- `FLASK_SECRET_KEY`: Flask 세션 암호화 키
- `FLASK_PORT`: 서버 포트 (기본: 5000)

### 선택적 설정

- `EMBEDDING_MODEL`: 임베딩 모델 (기본: jhgan/ko-sroberta-multitask)
- `OPENAI_MODEL`: OpenAI 모델 (기본: gpt-4)

## 🐛 문제 해결

### 포트 충돌
```bash
# .env 파일에서 포트 변경
FLASK_PORT=8080
```

### 메모리 부족
임베딩 모델 로딩 시 메모리 부족 문제가 발생하면:
- 시스템 메모리 확보
- 더 작은 임베딩 모델 사용 고려

## 📄 라이센스

MIT License

## 🤝 기여하기

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📞 문의

프로젝트에 대한 문의사항은 이슈를 통해 남겨주세요.
