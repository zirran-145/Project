# tarot_chat_backend_improved.py
# Progressive Conversation Analyzer for Tarot Consultation - Improved Version

import json
import asyncio
from typing import List, Dict, Optional, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)

try:
    from openai import AsyncOpenAI
    OPENAI_V1 = True
except ImportError:
    import openai
    OPENAI_V1 = False

class ConversationStage(Enum):
    INITIAL_SHARING = "initial_sharing"        # 초기 고민 토로
    INFORMATION_GATHERING = "info_gathering"   # 부족한 정보 수집
    ANALYSIS_COMPLETE = "analysis_complete"    # 분석 완료

class ProgressiveConversationAnalyzer:
    def __init__(self, api_key: str):
        if OPENAI_V1:
            self.ai_client = AsyncOpenAI(api_key=api_key)
        else:
            openai.api_key = api_key
            self.ai_client = None
            
        # 수정된 required_info 구조
        self.required_info = {
            "worry_subject": ["personality", "attitude", "emotions"],
            "worry_object": ["main_cause", "impact_method", "duration"],
            "environment": ["support_level", "external_factors"],
            "supporter": ["available", "type", "support_method"]
        }
        
    async def process_conversation_turn(self, 
                                      conversation_history: List[Dict], 
                                      current_analysis: Dict = None) -> Tuple[str, Dict, ConversationStage]:
        """
        대화 턴을 처리하고 다음 질문이나 분석 결과를 반환
        
        Returns:
            - next_response: 봇의 다음 응답
            - updated_analysis: 업데이트된 분석 결과
            - stage: 현재 대화 단계
        """
        
        if current_analysis is None:
            current_analysis = self._get_empty_analysis()
        
        logger.info(f"Processing turn {len(conversation_history)}")
        logger.info(f"Current analysis before update: {json.dumps(current_analysis, ensure_ascii=False)}")
        
        # 1. 현재까지의 대화로 분석 업데이트
        updated_analysis = await self._update_analysis(conversation_history, current_analysis)
        
        logger.info(f"Updated analysis: {json.dumps(updated_analysis, ensure_ascii=False)}")
        
        # 2. 부족한 정보 파악
        missing_info = self._identify_missing_info(updated_analysis)
        logger.info(f"Missing info: {missing_info}")
        
        # 3. 대화 단계 결정 및 응답 생성
        if len(conversation_history) <= 2:  # 초기 단계
            stage = ConversationStage.INITIAL_SHARING
            next_response = await self._generate_empathetic_response(conversation_history[-1]["content"])
        elif missing_info and len(conversation_history) < 10:  # 정보 수집 단계 (최대 10턴)
            stage = ConversationStage.INFORMATION_GATHERING
            next_response = await self._generate_follow_up_question(
                missing_info, 
                updated_analysis, 
                conversation_history
            )
        else:  # 분석 완료
            stage = ConversationStage.ANALYSIS_COMPLETE
            next_response = await self._generate_summary_response(updated_analysis)
            
        return next_response, updated_analysis, stage

    async def _call_openai_api(self, messages: List[Dict], temperature: float = 0.7) -> str:
        """OpenAI API 호출 (버전 호환성 처리)"""
        try:
            if OPENAI_V1:
                # v1.0+ 사용
                response = await self.ai_client.chat.completions.create(
                    model="gpt-4",
                    messages=messages,
                    response_format={"type": "json_object"} if "JSON" in messages[-1]["content"] else None,
                    temperature=temperature
                )
                return response.choices[0].message.content
            else:
                # v0.x 사용 (동기 방식)
                response = openai.ChatCompletion.create(
                    model="gpt-4",
                    messages=messages,
                    temperature=temperature
                )
                return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            raise

    async def _update_analysis(self, conversation_history: List[Dict], current_analysis: Dict) -> Dict:
        """현재까지의 대화를 바탕으로 분석 정보 업데이트"""
        
        # 전체 대화 내용 사용 (문맥 유지)
        conversation_text = "\n".join([
            f"{'사용자' if msg['sender'] == 'user' else '상담사'}: {msg['content']}" 
            for msg in conversation_history
        ])
        
        prompt = f"""
현재까지의 전체 대화 내용:
{conversation_text}

이전에 파악된 정보:
{json.dumps(current_analysis, indent=2, ensure_ascii=False)}

위 대화 내용을 전체적으로 분석하여 상담자에 대한 정보를 파악하세요.
이전에 파악된 정보가 있다면 유지하면서, 새로운 정보를 추가하거나 더 구체화하세요.
중복되는 내용은 하나로 정리하되, 서로 다른 측면이나 뉘앙스가 있다면 모두 포함하세요.

중요: 
- 각 필드는 200자 이내로 간결하게 정리
- 확실하지 않은 정보는 "분석중" 또는 "불명"으로 표시
- personality는 성격 특성을 콤마로 구분하여 나열
- emotions는 감정 상태를 콤마로 구분하여 나열

업데이트된 JSON만 반환하세요:
{{
    "worry_subject": {{
        "personality": "성격 특성들 (예: 내향적, 완벽주의적, 갈등 회피형)",
        "attitude": "현 상황에 대한 태도", 
        "emotions": "감정 상태들 (예: 불안, 답답함, 혼란)"
    }},
    "worry_object": {{
        "main_cause": "고민의 주요 원인",
        "impact_method": "고민이 어떻게 영향을 주는지",
        "duration": "고민 지속 기간"
    }},
    "environment": {{
        "support_level": "helpful/neutral/harmful/불명",
        "external_factors": "외부 환경 요인"
    }},
    "supporter": {{
        "available": true/false/"불명",
        "type": "가족/친구/동료/전문가/없음/불명",
        "support_method": "구체적 도움 방식"
    }}
}}
"""

        try:
            messages = [
                {"role": "system", "content": "당신은 대화를 정확하게 분석하는 전문 상담사입니다. 상담자가 말한 내용을 왜곡하지 않고 있는 그대로 파악합니다."},
                {"role": "user", "content": prompt}
            ]
            
            response_content = await self._call_openai_api(messages, temperature=0.3)
            
            updated_analysis = json.loads(response_content)
            
            # 깔끔하게 정리
            cleaned_analysis = self._clean_analysis(updated_analysis)
            
            return cleaned_analysis
            
        except Exception as e:
            logger.error(f"분석 업데이트 중 오류: {e}")
            return current_analysis

    def _clean_analysis(self, analysis: Dict) -> Dict:
        """분석 결과를 깔끔하게 정리"""
        cleaned = {}
        
        for category, fields in analysis.items():
            cleaned[category] = {}
            for field, value in fields.items():
                if isinstance(value, str):
                    # 중복 제거
                    if ', ' in value:
                        parts = [p.strip() for p in value.split(',')]
                        unique_parts = []
                        for part in parts:
                            if part and part not in unique_parts:
                                unique_parts.append(part)
                        value = ', '.join(unique_parts[:5])  # 최대 5개까지만
                    
                    # 길이 제한
                    if len(value) > 200:
                        value = value[:197] + "..."
                
                cleaned[category][field] = value
        
        return cleaned

    def _identify_missing_info(self, analysis: Dict) -> List[str]:
        """부족한 정보 항목들을 식별"""
        missing_items = []
        
        for category, fields in self.required_info.items():
            for field in fields:
                value = analysis.get(category, {}).get(field, "")
                
                if (not value or 
                    value in ["분석중", "불명", "분석 필요", ""] or
                    (isinstance(value, str) and value == "불명")):
                    missing_items.append(f"{category}.{field}")
                    
        return missing_items

    async def _generate_follow_up_question(self, missing_info: List[str], 
                                         current_analysis: Dict,
                                         conversation_history: List[Dict]) -> str:
        """부족한 정보를 자연스럽게 수집하기 위한 후속 질문 생성"""
        
        # 우선순위가 높은 정보부터 질문
        priority_order = [
            "worry_object.main_cause", "worry_object.impact_method",
            "worry_subject.emotions", "worry_subject.attitude", 
            "environment.support_level", "supporter.available"
        ]
        
        target_info = None
        for priority_item in priority_order:
            if priority_item in missing_info:
                target_info = priority_item
                break
        
        if not target_info and missing_info:
            target_info = missing_info[0]
        
        # 최근 대화 문맥
        recent_context = "\n".join([
            f"{'사용자' if msg['sender'] == 'user' else '상담사'}: {msg['content']}" 
            for msg in conversation_history[-3:]
        ])
        
        # 타겟 정보에 따른 질문 유형 결정
        question_type_map = {
            "worry_object.main_cause": "고민의 구체적인 원인",
            "worry_object.impact_method": "이 문제가 일상에 미치는 영향",
            "worry_subject.emotions": "현재의 감정 상태",
            "worry_subject.attitude": "상황에 대한 생각이나 태도",
            "environment.support_level": "주변 환경의 지원 정도",
            "supporter.available": "도움을 받을 수 있는 사람의 존재"
        }
        
        question_type = question_type_map.get(target_info, "추가 정보")
        
        prompt = f"""
최근 대화 내용:
{recent_context}

현재 필요한 정보: {question_type}

상담자가 방금 한 말에 자연스럽게 이어지는 후속 질문을 만드세요.
- 상담자의 감정에 공감하면서 질문
- 직접적인 질문보다는 부드럽게 유도
- 대화의 흐름을 자연스럽게 이어가기
- 1-2문장으로 간결하게
- 이전에 했던 질문과 비슷한 질문 금지

질문만 반환하세요.
"""

        try:
            messages = [
                {"role": "system", "content": "당신은 따뜻하고 공감적인 상담사입니다. 상담자의 페이스에 맞춰 대화를 이끌어갑니다."},
                {"role": "user", "content": prompt}
            ]
            
            response_content = await self._call_openai_api(messages, temperature=0.8)
            return response_content.strip()
            
        except Exception as e:
            logger.error(f"질문 생성 중 오류: {e}")
            return "그 부분에 대해 조금 더 이야기해 주실 수 있을까요?"

    async def _generate_empathetic_response(self, user_message: str) -> str:
        """초기 단계에서 공감적 응답 생성"""
        
        prompt = f"""
상담자가 다음과 같이 말했습니다:
"{user_message}"

이에 대해 공감적이고 따뜻한 응답을 생성하세요.
- 상담자의 감정을 인정하고 공감 표현
- 판단하지 않고 수용적인 태도
- 더 편하게 이야기할 수 있도록 격려
- 2-3문장으로 구성
- 자연스럽고 진정성 있는 톤

응답만 반환하세요.
"""

        try:
            messages = [
                {"role": "system", "content": "당신은 따뜻하고 경험 많은 상담사입니다. 상담자의 감정을 깊이 이해하고 공감합니다."},
                {"role": "user", "content": prompt}
            ]
            
            response_content = await self._call_openai_api(messages, temperature=0.8)
            return response_content.strip()
            
        except Exception as e:
            logger.error(f"공감 응답 생성 중 오류: {e}")
            return "말씀해 주셔서 감사합니다. 정말 힘드셨겠어요. 천천히 더 이야기해 주시면 좋겠어요."

    async def _generate_summary_response(self, analysis: Dict) -> str:
        """분석 완료 후 요약 응답 생성"""
        emotions = analysis.get('worry_subject', {}).get('emotions', '분석중')
        main_cause = analysis.get('worry_object', {}).get('main_cause', '분석중')
        
        prompt = f"""
상담자의 주요 감정: {emotions}
고민의 핵심 원인: {main_cause}

상담이 충분히 진행되어 분석이 완료되었습니다.
이제 타로 카드를 선택하는 단계로 넘어가겠다는 마무리 멘트를 작성하세요.

- 지금까지의 대화에 대한 감사 표현
- 상담자의 상황을 이해했다는 확신 전달
- 타로 카드를 통한 조언으로 이어진다는 안내
- 2-3문장으로 따뜻하게 마무리

응답만 반환하세요.
"""

        try:
            messages = [
                {"role": "system", "content": "당신은 전문적이고 따뜻한 타로 상담사입니다."},
                {"role": "user", "content": prompt}
            ]
            
            response_content = await self._call_openai_api(messages, temperature=0.7)
            return response_content.strip()
            
        except Exception as e:
            logger.error(f"요약 응답 생성 중 오류: {e}")
            return "지금까지 말씀해 주신 내용을 충분히 이해했습니다. 당신의 상황을 깊이 공감하며, 이제 가장 적합한 타로 카드를 통해 조언을 드리고자 합니다."

    def _get_empty_analysis(self) -> Dict:
        """빈 분석 구조 반환"""
        return {
            "worry_subject": {
                "personality": "분석중",
                "attitude": "분석중",
                "emotions": "분석중"
            },
            "worry_object": {
                "main_cause": "분석중",
                "impact_method": "분석중",
                "duration": "분석중"
            },
            "environment": {
                "support_level": "불명",
                "external_factors": "분석중"
            },
            "supporter": {
                "available": "불명",
                "type": "불명",
                "support_method": "분석중"
            }
        }

    def get_completion_percentage(self, analysis: Dict) -> float:
        """분석 완성도 계산 (0-100%)"""
        total_fields = sum(len(fields) for fields in self.required_info.values())
        completed_fields = 0
        
        for category, fields in self.required_info.items():
            for field in fields:
                value = analysis.get(category, {}).get(field, "")
                if value and value not in ["분석중", "불명", "분석 필요", ""]:
                    completed_fields += 1
                    
        return (completed_fields / total_fields) * 100
