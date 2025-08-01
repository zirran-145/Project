# tarot_chat_backend.py
# Progressive Conversation Analyzer for Tarot Consultation

import json
import asyncio
from typing import List, Dict, Optional, Tuple
from enum import Enum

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
            
        # 1. 현재까지의 대화로 분석 업데이트
        updated_analysis = await self._update_analysis(conversation_history, current_analysis)
        
        # 2. 부족한 정보 파악
        missing_info = self._identify_missing_info(updated_analysis)
        
        # 3. 대화 단계 결정 및 응답 생성
        if len(conversation_history) <= 2:  # 초기 단계
            stage = ConversationStage.INITIAL_SHARING
            next_response = await self._generate_empathetic_response(conversation_history[-1]["content"])
        elif missing_info and len(conversation_history) < 10:  # 정보 수집 단계 (최대 10턴)
            stage = ConversationStage.INFORMATION_GATHERING
            next_response = await self._generate_follow_up_question(missing_info, updated_analysis)
        else:  # 분석 완료
            stage = ConversationStage.ANALYSIS_COMPLETE
            next_response = await self._generate_summary_response(updated_analysis)
            
        return next_response, updated_analysis, stage

    async def _call_openai_api(self, messages: List[Dict], temperature: float = 0.7) -> str:
        """OpenAI API 호출 (버전 호환성 처리)"""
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

    async def _update_analysis(self, conversation_history: List[Dict], current_analysis: Dict) -> Dict:
        """현재까지의 대화를 바탕으로 분석 정보 업데이트"""
        
        # 최근 2-3개 메시지만 사용하여 점진적 분석
        recent_messages = conversation_history[-3:] if len(conversation_history) > 3 else conversation_history
        conversation_text = "\n".join([
            f"{'사용자' if msg['sender'] == 'user' else '상담사'}: {msg['content']}" 
            for msg in recent_messages
        ])
        
        prompt = f"""
현재까지 파악된 상담자 정보:
{json.dumps(current_analysis, indent=2, ensure_ascii=False)}

새로운 대화 내용:
{conversation_text}

위 새로운 대화 내용을 바탕으로 기존 정보를 업데이트하거나 새로운 정보를 추가하세요.
기존에 파악된 정보가 있더라도, 새로운 대화에서 추가적인 세부사항이나 다른 측면이 드러나면 기존 정보에 보완하거나 더 구체적으로 업데이트하세요.
확실하지 않은 정보는 "분석중" 또는 "불명"으로 표시하세요.

업데이트된 JSON만 반환하세요:
{{
    "worry_subject": {{
        "personality": "성격 특성 (예: 내향적, 완벽주의적, 도전을 회피하는 등)",
        "attitude": "현 상황에 대한 태도", 
        "emotions": "감정 상태"
    }},
    "worry_object": {{
        "main_cause": "고민의 주요 원인",
        "impact_method": "고민 객체가 주체에게 고민을 일으키는 방식, 어떻게 영향을 주고 있는지",
        "duration": "고민 지속 기간"
    }},
    "environment": {{
        "support_level": "helpful/neutral/harmful/불명",
        "external_factors": "외부 환경 요인"
    }},
    "supporter": {{
        "available": true/false/불명,
        "type": "가족/친구/동료/전문가/없음/불명",
        "support_method": "구체적 도움 방식"
    }}
}}
"""

        try:
            messages = [
                {"role": "system", "content": "당신은 대화를 점진적으로 분석하는 전문 상담사입니다."},
                {"role": "user", "content": prompt}
            ]
            
            response_content = await self._call_openai_api(messages, temperature=0.3)
            
            updated_analysis = json.loads(response_content)
            return self._merge_analysis(current_analysis, updated_analysis)
            
        except Exception as e:
            print(f"분석 업데이트 중 오류: {e}")
            return current_analysis

    def _identify_missing_info(self, analysis: Dict) -> List[str]:
        """부족한 정보 항목들을 식별"""
        missing_items = []
        
        for category, fields in self.required_info.items():
            for field in fields:
                value = analysis.get(category, {}).get(field, "")
                
                if (not value or 
                    value in ["분석중", "불명", "분석 필요", ""] or
                    (isinstance(value, (int, float)) and value == 0)):
                    missing_items.append(f"{category}.{field}")
                    
        return missing_items

    async def _generate_follow_up_question(self, missing_info: List[str], current_analysis: Dict) -> str:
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
            
        current_context = json.dumps(current_analysis, ensure_ascii=False)
        
        prompt = f"""
현재까지 파악된 상담자 정보:
{current_context}

부족한 정보: {target_info}

위 부족한 정보를 자연스럽고 공감적으로 수집할 수 있는 질문을 생성하세요.
- 직접적이고 딱딱한 질문 금지
- 상담자의 감정에 공감하며 자연스럽게 이끌어내기
- 한국어로 친근하고 따뜻한 톤 사용
- 상담자가 앞서 언급한 내용에 감정적으로 공감하는 멘트를 작성한 후 질문

질문만 반환하세요.
"""

        try:
            messages = [
                {"role": "system", "content": "당신은 따뜻하고 공감적인 상담사입니다."},
                {"role": "user", "content": prompt}
            ]
            
            response_content = await self._call_openai_api(messages, temperature=0.7)
            return response_content.strip()
            
        except Exception as e:
            print(f"질문 생성 중 오류: {e}")
            return "그 부분에 대해 조금 더 자세히 말씀해 주실 수 있을까요?"

    async def _generate_empathetic_response(self, user_message: str) -> str:
        """초기 단계에서 공감적 응답 생성"""
        
        prompt = f"""
상담자가 다음과 같이 말했습니다:
"{user_message}"

이에 대해 공감적이고 따뜻한 응답을 생성하세요.
- 상담자의 감정을 인정하고 공감 표현
- 더 이야기할 수 있도록 격려
- 한국어로 자연스럽고 친근한 톤

응답만 반환하세요.
"""

        try:
            messages = [
                {"role": "system", "content": "당신은 따뜻하고 경험 많은 상담사입니다."},
                {"role": "user", "content": prompt}
            ]
            
            response_content = await self._call_openai_api(messages, temperature=0.8)
            return response_content.strip()
            
        except Exception as e:
            print(f"공감 응답 생성 중 오류: {e}")
            return "말씀해 주셔서 고맙습니다. 정말 힘드셨겠어요. 좀 더 자세히 이야기해 주시겠어요?"

    async def _generate_summary_response(self, analysis: Dict) -> str:
        """분석 완료 후 요약 응답 생성"""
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

    def _merge_analysis(self, current: Dict, updated: Dict) -> Dict:
        """기존 분석과 새 분석을 점진적으로 누적 병합"""
        merged = current.copy()
        
        for category, fields in updated.items():
            if category not in merged:
                merged[category] = {}
            
            for field, value in fields.items():
                if not value or value in ["분석중", "불명", "분석 필요"]:
                    continue
                    
                current_value = merged[category].get(field, "")
                
                if not current_value or current_value in ["분석중", "불명", "분석 필요"]:
                    merged[category][field] = value
                else:
                    if value not in current_value and len(current_value) < 200:
                        merged[category][field] = f"{current_value}, {value}"
                    elif len(value) > len(current_value) * 1.5:
                        merged[category][field] = value
                    
        return merged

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
