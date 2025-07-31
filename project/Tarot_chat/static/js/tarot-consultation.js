// static/js/tarot-consultation.js

// 전역 변수
let conversationHistory = [];
let currentAnalysis = null;
let stage = 'initial_sharing';
let sessionId = null;

// API 엔드포인트
const API_BASE = '';  // 같은 도메인이므로 비워둠

// 배경 별 생성
function createStars() {
    const starsContainer = document.getElementById('stars');
    const starCount = 100;
    
    for (let i = 0; i < starCount; i++) {
        const star = document.createElement('div');
        star.className = 'star';
        star.style.left = Math.random() * 100 + '%';
        star.style.top = Math.random() * 100 + '%';
        star.style.animationDelay = Math.random() * 5 + 's';
        starsContainer.appendChild(star);
    }
}

// 상담 시작
async function startConsultation() {
    try {
        // 서버에 상담 시작 요청
        const response = await fetch(`${API_BASE}/api/start_consultation`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            sessionId = data.session_id;
            
            // UI 업데이트
            document.getElementById('startScreen').classList.add('hidden');
            document.getElementById('chatContainer').classList.add('active');
            document.getElementById('inputContainer').classList.add('active');
            document.getElementById('analysisProgress').classList.add('active');
            
            // 진행 단계 업데이트
            document.getElementById('step1').classList.remove('active');
            document.getElementById('step2').classList.add('active');
            
            // 환영 메시지
            addBotMessage("안녕하세요! 저는 당신의 타로 상담사입니다. 편안하게 현재 겪고 계신 어려움이나 고민을 말씀해 주세요.");
        }
    } catch (error) {
        console.error('Error starting consultation:', error);
        alert('상담을 시작할 수 없습니다. 다시 시도해주세요.');
    }
}

// 메시지 전송
async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    // UI 업데이트
    addUserMessage(message);
    input.value = '';
    
    // 버튼 비활성화
    const sendButton = document.getElementById('sendButton');
    sendButton.disabled = true;
    
    // 타이핑 인디케이터 표시
    showTypingIndicator();
    
    try {
        // 서버에 메시지 전송
        const response = await fetch(`${API_BASE}/api/send_message`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message: message })
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            removeTypingIndicator();
            addBotMessage(data.message);
            
            // 분석 진행률 업데이트
            updateProgress(data.completion);
            
            // 상태 업데이트
            stage = data.stage;
            
            // 분석 완료 확인
            if (data.stage === 'analysis_complete') {
                currentAnalysis = data.analysis;
                setTimeout(() => completeAnalysis(), 1500);
            }
        } else {
            throw new Error(data.error || 'Unknown error');
        }
        
    } catch (error) {
        console.error('Error sending message:', error);
        removeTypingIndicator();
        addBotMessage("죄송합니다. 일시적인 오류가 발생했습니다. 다시 시도해주세요.");
    } finally {
        sendButton.disabled = false;
    }
}

// 분석 완료 처리
async function completeAnalysis() {
    // 진행 단계 업데이트
    document.getElementById('step2').classList.remove('active');
    document.getElementById('step3').classList.add('active');
    
    // 입력 비활성화
    document.getElementById('inputContainer').style.display = 'none';
    
    // 카드 추천 표시
    showTypingIndicator();
    
    try {
        // 카드 추천 요청
        const response = await fetch(`${API_BASE}/api/get_card_recommendations`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            removeTypingIndicator();
            displayCardRecommendations(data.recommendations);
            
            // 상담 내용 저장
            saveConsultation();
        } else {
            throw new Error(data.error || 'Unknown error');
        }
        
    } catch (error) {
        console.error('Error getting card recommendations:', error);
        removeTypingIndicator();
        addBotMessage("카드 추천 중 오류가 발생했습니다. 다시 시도해주세요.");
    }
}

// 카드 추천 결과 표시
function displayCardRecommendations(recommendations) {
    // 카드 결과 영역 표시
    document.getElementById('cardResults').classList.add('active');
    
    const cardList = document.getElementById('cardList');
    cardList.innerHTML = ''; // 기존 내용 초기화
    
    recommendations.forEach((card, index) => {
        const cardItem = document.createElement('div');
        cardItem.className = 'card-item';
        cardItem.style.animationDelay = `${index * 0.2}s`;
        
        // 점수 정보 포맷팅
        const scores = card.scores ? `
            <div class="card-scores">
                <small>매칭 점수 - 성격: ${card.scores.personality_match}, 상황: ${card.scores.situation_match}</small>
            </div>
        ` : '';
        
        cardItem.innerHTML = `
            <div class="card-name">${index + 1}. ${card.card_name}</div>
            <span class="card-direction">${card.direction}</span>
            <div class="card-reason">${card.reason}</div>
            <div class="card-message">${card.message}</div>
            ${scores}
        `;
        cardList.appendChild(cardItem);
    });
}

// 상담 내용 저장
async function saveConsultation() {
    try {
        const response = await fetch(`${API_BASE}/api/save_consultation`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        console.log('Consultation saved:', data.filename);
    } catch (error) {
        console.error('Error saving consultation:', error);
    }
}

// 메시지 추가 함수들
function addUserMessage(message) {
    const chatContainer = document.getElementById('chatContainer');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user';
    
    const time = new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' });
    
    messageDiv.innerHTML = `
        <div class="message-content">${escapeHtml(message)}</div>
        <div class="message-time">${time}</div>
    `;
    
    chatContainer.appendChild(messageDiv);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function addBotMessage(message) {
    const chatContainer = document.getElementById('chatContainer');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot';
    
    const time = new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' });
    
    messageDiv.innerHTML = `
        <div class="message-content">${escapeHtml(message)}</div>
        <div class="message-time">${time}</div>
    `;
    
    chatContainer.appendChild(messageDiv);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// 타이핑 인디케이터
function showTypingIndicator() {
    const chatContainer = document.getElementById('chatContainer');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot typing-message';
    typingDiv.innerHTML = `
        <div class="typing-indicator">
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        </div>
    `;
    chatContainer.appendChild(typingDiv);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function removeTypingIndicator() {
    const typingMessage = document.querySelector('.typing-message');
    if (typingMessage) {
        typingMessage.remove();
    }
}

// 진행률 업데이트
function updateProgress(percentage) {
    document.getElementById('progressPercent').textContent = `${Math.round(percentage)}%`;
    document.getElementById('progressFill').style.width = `${percentage}%`;
}

// 엔터키 처리
function handleKeyPress(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// HTML 이스케이프 함수 (XSS 방지)
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 페이지 로드 시 초기화
window.onload = function() {
    createStars();
    
    // 입력창에 포커스
    document.getElementById('chatInput').focus();
};
