# app.py
from flask import Flask, render_template, request, jsonify, session, send_file
from flask_cors import CORS
import json
import asyncio
from datetime import datetime
import os
import sys
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

# 백엔드 모듈 import를 위해 경로 추가
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 백엔드 클래스들 import
from tarot_chat_backend import ProgressiveConversationAnalyzer, ConversationStage
from tarot_embedding_recommender import TarotEmbeddingRecommender

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'your-secret-key-here')
CORS(app)

# OpenAI API 키 설정
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', 'your-api-key-here')

# 전역 인스턴스
analyzer = ProgressiveConversationAnalyzer(OPENAI_API_KEY)
recommender = TarotEmbeddingRecommender("data/tarot_all_combined_cleaned.csv")

@app.route('/')
def index():
    """메인 페이지 렌더링"""
    return render_template('index.html')

@app.route('/api/start_consultation', methods=['POST'])
def start_consultation():
    """상담 세션 시작"""
    session['conversation_history'] = []
    session['current_analysis'] = None
    session['stage'] = 'initial_sharing'
    session['session_id'] = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    return jsonify({
        'status': 'success',
        'session_id': session['session_id'],
        'message': '상담이 시작되었습니다.'
    })

@app.route('/api/send_message', methods=['POST'])
def send_message():
    """사용자 메시지 처리 및 응답 생성"""
    data = request.json
    user_message = data.get('message', '')
    
    if not user_message:
        return jsonify({'error': 'Message is required'}), 400
    
    # 대화 기록 가져오기
    conversation_history = session.get('conversation_history', [])
    current_analysis = session.get('current_analysis', None)
    
    # 사용자 메시지 추가
    conversation_history.append({
        'sender': 'user',
        'content': user_message,
        'timestamp': datetime.now().isoformat()
    })
    
    try:
        # 백엔드 분석기 실행 (동기 함수로 변경)
        response, updated_analysis, stage = asyncio.run(
            analyzer.process_conversation_turn(
                conversation_history, 
                current_analysis
            )
        )
        
        # 봇 응답 추가
        conversation_history.append({
            'sender': 'bot',
            'content': response,
            'timestamp': datetime.now().isoformat()
        })
        
        # 세션 업데이트
        session['conversation_history'] = conversation_history
        session['current_analysis'] = updated_analysis
        session['stage'] = stage.value
        
        # 완성도 계산
        completion = analyzer.get_completion_percentage(updated_analysis)
        
        return jsonify({
            'status': 'success',
            'message': response,
            'completion': completion,
            'stage': stage.value,
            'analysis': updated_analysis if stage == ConversationStage.ANALYSIS_COMPLETE else None
        })
        
    except Exception as e:
        print(f"Error in send_message: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/get_card_recommendations', methods=['POST'])
def get_card_recommendations():
    """분석 결과를 기반으로 타로 카드 추천"""
    current_analysis = session.get('current_analysis')
    
    if not current_analysis:
        return jsonify({'error': 'No analysis available'}), 400
    
    try:
        # 카드 추천 실행
        recommendations = recommender.recommend_cards_from_analysis(current_analysis)
        
        # 세션에 저장
        session['card_recommendations'] = recommendations
        
        return jsonify({
            'status': 'success',
            'recommendations': recommendations
        })
        
    except Exception as e:
        print(f"Error in get_card_recommendations: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/save_consultation', methods=['POST'])
def save_consultation():
    """상담 내용 저장"""
    session_id = session.get('session_id')
    conversation_history = session.get('conversation_history', [])
    current_analysis = session.get('current_analysis')
    card_recommendations = session.get('card_recommendations', [])
    
    result = {
        'session_id': session_id,
        'timestamp': datetime.now().isoformat(),
        'conversation_count': len(conversation_history),
        'analysis': current_analysis,
        'card_recommendations': card_recommendations,
        'conversation_history': conversation_history
    }
    
    # 파일로 저장
    filename = f"consultations/tarot_consultation_{session_id}.json"
    os.makedirs('consultations', exist_ok=True)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    return jsonify({
        'status': 'success',
        'filename': filename
    })

@app.route('/history')
def history():
    """상담 기록 페이지"""
    # consultations 폴더에서 JSON 파일들 읽기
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
                    print(f"Error loading {filename}: {e}")
    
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
        print(f"Error loading consultation {session_id}: {e}")
        return render_template('500.html'), 500

@app.route('/api/download_consultation/<session_id>')
def download_consultation(session_id):
    """상담 내용 다운로드 (JSON)"""
    filepath = f"consultations/tarot_consultation_{session_id}.json"
    
    if not os.path.exists(filepath):
        return jsonify({'error': 'Consultation not found'}), 404
    
    return send_file(
        filepath,
        mimetype='application/json',
        as_attachment=True,
        download_name=f'tarot_consultation_{session_id}.json'
    )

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
