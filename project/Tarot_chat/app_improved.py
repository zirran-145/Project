# app_improved.py
from flask import Flask, render_template, request, jsonify, session, send_file
from flask_cors import CORS
import json
import asyncio
from datetime import datetime
import os
import sys
from dotenv import load_dotenv
import uuid
import logging

# .env 파일 로드
load_dotenv()

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 백엔드 모듈 import를 위해 경로 추가
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 백엔드 클래스들 import
from tarot_chat_backend import ProgressiveConversationAnalyzer, ConversationStage
from tarot_embedding_recommender import TarotEmbeddingRecommender

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'your-secret-key-here')
app.config['SESSION_TYPE'] = 'filesystem'  # 파일 시스템 기반 세션 사용
CORS(app)

# OpenAI API 키 설정
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', 'your-api-key-here')

# 전역 인스턴스
analyzer = ProgressiveConversationAnalyzer(OPENAI_API_KEY)
recommender = None  # 필요할 때 초기화

# 임시 상담 데이터 저장소 (프로덕션에서는 Redis나 DB 사용 권장)
consultations_store = {}

@app.route('/')
def index():
    """메인 페이지 렌더링"""
    return render_template('index.html')

@app.route('/api/start_consultation', methods=['POST'])
def start_consultation():
    """상담 세션 시작"""
    session_id = str(uuid.uuid4())
    
    # 상담 데이터 초기화
    consultations_store[session_id] = {
        'session_id': session_id,
        'conversation_history': [],
        'current_analysis': analyzer._get_empty_analysis(),
        'stage': 'initial_sharing',
        'created_at': datetime.now().isoformat()
    }
    
    # 세션에는 ID만 저장
    session['session_id'] = session_id
    
    logger.info(f"New consultation started: {session_id}")
    
    return jsonify({
        'status': 'success',
        'session_id': session_id,
        'message': '안녕하세요! 편안하게 고민을 말씀해 주세요.'
    })

@app.route('/api/send_message', methods=['POST'])
def send_message():
    """사용자 메시지 처리 및 응답 생성"""
    data = request.json
    user_message = data.get('message', '')
    session_id = session.get('session_id')
    
    if not user_message:
        return jsonify({'error': 'Message is required'}), 400
    
    if not session_id or session_id not in consultations_store:
        return jsonify({'error': 'Invalid session. Please start a new consultation.'}), 400
    
    # 상담 데이터 가져오기
    consultation = consultations_store[session_id]
    conversation_history = consultation['conversation_history']
    current_analysis = consultation['current_analysis']
    
    # 사용자 메시지 추가
    conversation_history.append({
        'sender': 'user',
        'content': user_message,
        'timestamp': datetime.now().isoformat()
    })
    
    logger.info(f"User message in session {session_id}: {user_message[:50]}...")
    
    try:
        # 비동기 함수를 동기적으로 실행
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        response, updated_analysis, stage = loop.run_until_complete(
            analyzer.process_conversation_turn(
                conversation_history.copy(),  # 복사본 전달
                current_analysis.copy()  # 복사본 전달
            )
        )
        
        loop.close()
        
        # 봇 응답 추가
        conversation_history.append({
            'sender': 'bot',
            'content': response,
            'timestamp': datetime.now().isoformat()
        })
        
        # 상담 데이터 업데이트
        consultation['conversation_history'] = conversation_history
        consultation['current_analysis'] = updated_analysis
        consultation['stage'] = stage.value
        
        # 완성도 계산
        completion = analyzer.get_completion_percentage(updated_analysis)
        
        logger.info(f"Bot response in session {session_id}: {response[:50]}...")
        logger.info(f"Analysis completion: {completion}%, Stage: {stage.value}")
        logger.info(f"Current analysis: {json.dumps(updated_analysis, ensure_ascii=False, indent=2)}")
        
        return jsonify({
            'status': 'success',
            'message': response,
            'completion': completion,
            'stage': stage.value,
            'analysis_preview': {
                'personality': updated_analysis.get('worry_subject', {}).get('personality', '분석중'),
                'main_cause': updated_analysis.get('worry_object', {}).get('main_cause', '분석중'),
                'emotions': updated_analysis.get('worry_subject', {}).get('emotions', '분석중')
            },
            'analysis': updated_analysis if stage == ConversationStage.ANALYSIS_COMPLETE else None
        })
        
    except Exception as e:
        logger.error(f"Error in send_message: {str(e)}", exc_info=True)
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500

@app.route('/api/get_current_status', methods=['GET'])
def get_current_status():
    """현재 상담 상태 조회"""
    session_id = session.get('session_id')
    
    if not session_id or session_id not in consultations_store:
        return jsonify({'error': 'No active consultation'}), 404
    
    consultation = consultations_store[session_id]
    completion = analyzer.get_completion_percentage(consultation['current_analysis'])
    
    return jsonify({
        'status': 'success',
        'session_id': session_id,
        'stage': consultation['stage'],
        'completion': completion,
        'message_count': len(consultation['conversation_history']),
        'current_analysis': consultation['current_analysis']
    })

@app.route('/api/get_card_recommendations', methods=['POST'])
def get_card_recommendations():
    """분석 결과를 기반으로 타로 카드 추천"""
    global recommender
    
    session_id = session.get('session_id')
    
    if not session_id or session_id not in consultations_store:
        return jsonify({'error': 'No active consultation'}), 404
    
    consultation = consultations_store[session_id]
    current_analysis = consultation['current_analysis']
    
    if not current_analysis:
        return jsonify({'error': 'No analysis available'}), 400
    
    try:
        # 추천 시스템 초기화 (필요한 경우)
        if recommender is None:
            csv_path = "data/tarot_all_combined_cleaned.csv"
            if not os.path.exists(csv_path):
                return jsonify({'error': 'Tarot card data not found'}), 500
            recommender = TarotEmbeddingRecommender(csv_path)
        
        # 카드 추천 실행
        recommendations = recommender.recommend_cards_from_analysis(current_analysis)
        
        # 상담 데이터에 저장
        consultation['card_recommendations'] = recommendations
        
        logger.info(f"Card recommendations generated for session {session_id}")
        
        return jsonify({
            'status': 'success',
            'recommendations': recommendations
        })
        
    except Exception as e:
        logger.error(f"Error in get_card_recommendations: {str(e)}", exc_info=True)
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500

@app.route('/api/save_consultation', methods=['POST'])
def save_consultation():
    """상담 내용 저장"""
    session_id = session.get('session_id')
    
    if not session_id or session_id not in consultations_store:
        return jsonify({'error': 'No active consultation'}), 404
    
    consultation = consultations_store[session_id]
    
    # 저장용 데이터 구성
    result = {
        'session_id': session_id,
        'timestamp': consultation['created_at'],
        'saved_at': datetime.now().isoformat(),
        'conversation_count': len(consultation['conversation_history']),
        'analysis': consultation['current_analysis'],
        'card_recommendations': consultation.get('card_recommendations', []),
        'conversation_history': consultation['conversation_history'],
        'stage': consultation['stage']
    }
    
    # 파일로 저장
    filename = f"consultations/tarot_consultation_{session_id}.json"
    os.makedirs('consultations', exist_ok=True)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Consultation saved: {filename}")
    
    return jsonify({
        'status': 'success',
        'filename': filename
    })

@app.route('/api/clear_session', methods=['POST'])
def clear_session():
    """현재 세션 초기화"""
    session_id = session.get('session_id')
    
    if session_id and session_id in consultations_store:
        del consultations_store[session_id]
    
    session.clear()
    
    return jsonify({
        'status': 'success',
        'message': 'Session cleared'
    })

@app.route('/history')
def history():
    """상담 기록 페이지"""
    consultations = []
    consultations_dir = 'consultations'
    
    if os.path.exists(consultations_dir):
        for filename in os.listdir(consultations_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(consultations_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        consultation = json.load(f)
                        consultations.append(consultation)
                except Exception as e:
                    logger.error(f"Error loading {filename}: {e}")
    
    # 최신순으로 정렬
    consultations.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    
    return render_template('history.html', consultations=consultations)

@app.route('/consultation/<session_id>')
def consultation_detail(session_id):
    """상담 상세 페이지"""
    filepath = f"consultations/tarot_consultation_{session_id}.json"
    
    if not os.path.exists(filepath):
        return render_template('404.html'), 404
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            consultation = json.load(f)
        return render_template('consultation_detail.html', consultation=consultation)
    except Exception as e:
        logger.error(f"Error loading consultation {session_id}: {e}")
        return render_template('500.html'), 500

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

if __name__ == '__main__':
    # 필요한 디렉토리 생성
    os.makedirs('consultations', exist_ok=True)
    os.makedirs('data', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    # 포트 설정
    port = int(os.environ.get('FLASK_PORT', 5000))
    
    app.run(debug=True, port=port, host='0.0.0.0')
