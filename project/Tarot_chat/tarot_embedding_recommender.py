# tarot_embedding_recommender.py
# Tarot Card Embedding-based Recommender System

import pandas as pd
import numpy as np
import json
import pickle
from typing import List, Dict, Tuple, Optional
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import os

class TarotEmbeddingRecommender:
    def __init__(self, tarot_csv_path: str, model_name: str = "jhgan/ko-sroberta-multitask"):
        """
        임베딩 기반 타로 카드 추천 시스템
        
        Args:
            tarot_csv_path: tarot_all_combined_cleaned.csv 파일 경로
            model_name: 한국어 임베딩 모델 (기본값: Ko-SRoBERTa)
        """
        # 한국어 특화 임베딩 모델 로드
        print(f"🔄 임베딩 모델 로딩 중: {model_name}")
        self.model = SentenceTransformer(model_name)
        
        # 타로 카드 데이터 로드
        self.tarot_cards = self._load_tarot_cards(tarot_csv_path)
        
        # 카드 임베딩 로드 또는 생성
        self.embeddings_path = "data/tarot_card_embeddings.pkl"
        self.card_embeddings = self._load_or_create_embeddings()
        
    def _load_tarot_cards(self, csv_path: str) -> pd.DataFrame:
        """타로 카드 데이터 로드"""
        try:
            df = pd.read_csv(csv_path)
            print(f"✅ 총 {len(df)}개의 타로 카드를 로드했습니다.")
            return df
        except Exception as e:
            print(f"❌ 타로 카드 파일 로드 중 오류: {e}")
            return pd.DataFrame()
    
    def _load_or_create_embeddings(self) -> np.ndarray:
        """카드 임베딩을 로드하거나 새로 생성"""
        if os.path.exists(self.embeddings_path):
            print("📂 기존 임베딩 파일을 로드합니다...")
            with open(self.embeddings_path, 'rb') as f:
                return pickle.load(f)
        else:
            print("🔨 카드 임베딩을 생성합니다...")
            embeddings = self._create_card_embeddings()
            os.makedirs(os.path.dirname(self.embeddings_path), exist_ok=True)
            with open(self.embeddings_path, 'wb') as f:
                pickle.dump(embeddings, f)
            print(f"💾 임베딩이 {self.embeddings_path}에 저장되었습니다.")
            return embeddings
    
    def _create_card_embeddings(self) -> np.ndarray:
        """각 카드의 기본정보를 임베딩으로 변환"""
        card_texts = self.tarot_cards['카드 기본정보'].tolist()
        embeddings = self.model.encode(card_texts, show_progress_bar=True)
        return embeddings
    
    def recommend_cards_from_analysis(self, analysis_result: Dict) -> List[Dict]:
        """
        tarot_chat의 분석 결과를 기반으로 카드 추천
        
        Args:
            analysis_result: tarot_chat에서 도출된 전체 분석 결과
        
        Returns:
            추천된 카드 정보 리스트
        """
        # 1단계: personality + attitude로 상위 5개 카드 선정
        top_5_cards = self._select_top_5_cards(analysis_result)
        
        # 2단계: worry_object + environment로 최종 3개 선정 및 정/역방향 결정
        final_recommendations = self._select_final_cards(top_5_cards, analysis_result)
        
        return final_recommendations
    
    def _select_top_5_cards(self, analysis_result: Dict) -> List[Tuple[int, float]]:
        """
        1단계: personality + attitude 기반으로 상위 5개 카드 선정
        
        Returns:
            [(카드 인덱스, 유사도 점수), ...] 형태의 리스트
        """
        # personality와 attitude 추출
        worry_subject = analysis_result.get('worry_subject', {})
        personality = worry_subject.get('personality', '')
        attitude = worry_subject.get('attitude', '')
        emotions = worry_subject.get('emotions', '')
        
        # 상담자 프로필 텍스트 구성
        profile_text = f"""
        성격: {personality}
        태도: {attitude}
        감정: {emotions}
        """
        
        # 프로필 텍스트를 임베딩으로 변환
        profile_embedding = self.model.encode([profile_text])
        
        # 모든 카드와의 코사인 유사도 계산
        similarities = cosine_similarity(profile_embedding, self.card_embeddings)[0]
        
        # 상위 5개 선정
        top_5_indices = np.argsort(similarities)[-5:][::-1]
        top_5_scores = [(int(idx), float(similarities[idx])) for idx in top_5_indices]
        
        print("\n🎯 1단계: Personality + Attitude 기반 상위 5개 카드")
        for idx, score in top_5_scores:
            card_name = self.tarot_cards.iloc[idx]['타로카드 이름']
            print(f"   - {card_name}: {score:.3f}")
        
        return top_5_scores
    
    def _select_final_cards(self, top_5_cards: List[Tuple[int, float]], 
                          analysis_result: Dict) -> List[Dict]:
        """
        2단계: worry_object + environment 고려하여 최종 3개 선정 및 정/역방향 결정
        """
        # worry_object와 environment 정보 추출
        worry_object = analysis_result.get('worry_object', {})
        environment = analysis_result.get('environment', {})
        
        # 각 후보 카드에 대해 추가 점수 계산
        final_scores = []
        
        for card_idx, base_score in top_5_cards:
            card_row = self.tarot_cards.iloc[card_idx]
            
            # 정방향/역방향 텍스트를 worry_object, environment와 비교
            upright_text = str(card_row['정방향'])
            reversed_text = str(card_row['역방향'])
            
            # 상황 텍스트 구성
            situation_text = f"""
            고민 원인: {worry_object.get('main_cause', '')}
            영향 방식: {worry_object.get('impact_method', '')}
            환경 지원: {environment.get('support_level', '')}
            외부 요인: {environment.get('external_factors', '')}
            """
            
            # 정방향/역방향과 상황의 매칭도 계산
            situation_embedding = self.model.encode([situation_text])
            upright_embedding = self.model.encode([upright_text])
            reversed_embedding = self.model.encode([reversed_text])
            
            upright_sim = float(cosine_similarity(situation_embedding, upright_embedding)[0][0])
            reversed_sim = float(cosine_similarity(situation_embedding, reversed_embedding)[0][0])
            
            # 최종 점수 계산 (기본 점수 + 상황 매칭도)
            if upright_sim > reversed_sim:
                direction = "정방향"
                situation_score = upright_sim
                direction_text = upright_text
            else:
                direction = "역방향"
                situation_score = reversed_sim
                direction_text = reversed_text
            
            # 가중치 적용: personality/attitude(60%) + situation(40%)
            final_score = float(base_score * 0.6 + situation_score * 0.4)
            
            final_scores.append({
                'card_idx': int(card_idx),
                'card_name': card_row['타로카드 이름'],
                'final_score': final_score,
                'base_score': float(base_score),
                'situation_score': situation_score,
                'direction': direction,
                'direction_text': direction_text,
                'basic_info': card_row['카드 기본정보']
            })
        
        # 최종 점수로 정렬하여 상위 3개 선택
        final_scores.sort(key=lambda x: x['final_score'], reverse=True)
        top_3_cards = final_scores[:3]
        
        print("\n🔮 2단계: 최종 선정된 3개 카드")
        for i, card in enumerate(top_3_cards):
            print(f"   {i+1}. {card['card_name']} ({card['direction']})")
            print(f"      - 최종 점수: {card['final_score']:.3f}")
            print(f"      - 기본 매칭: {card['base_score']:.3f}, 상황 매칭: {card['situation_score']:.3f}")
        
        # 추천 이유 생성
        recommendations = []
        for card in top_3_cards:
            recommendation = {
                'card_name': card['card_name'],
                'direction': card['direction'],
                'reason': self._generate_recommendation_reason(card, analysis_result),
                'message': self._extract_key_message(card),
                'scores': {
                    'personality_match': round(card['base_score'], 3),
                    'situation_match': round(card['situation_score'], 3),
                    'final_score': round(card['final_score'], 3)
                },
                'full_info': {
                    '기본정보': card['basic_info'],
                    f'{card["direction"]}': card['direction_text']
                }
            }
            recommendations.append(recommendation)
        
        return recommendations
    
    def _generate_recommendation_reason(self, card: Dict, analysis_result: Dict) -> str:
        """카드 추천 이유 생성"""
        personality = analysis_result['worry_subject']['personality']
        attitude = analysis_result['worry_subject']['attitude']
        
        reason = f"이 카드는 '{personality}'인 당신의 성격과 "
        reason += f"'{attitude}'는 현재 태도를 잘 반영합니다. "
        
        if card['direction'] == "정방향":
            reason += "정방향으로 나타나 긍정적인 변화의 가능성을 시사합니다."
        else:
            reason += "역방향으로 나타나 현재 상황의 어려움과 극복 과제를 보여줍니다."
        
        return reason
    
    def _extract_key_message(self, card: Dict) -> str:
        """카드의 핵심 메시지 추출"""
        direction_text = str(card['direction_text'])
        # 첫 2-3문장만 추출
        sentences = direction_text.split('.')[:2]
        key_message = '.'.join(sentences).strip()
        if key_message and not key_message.endswith('.'):
            key_message += '.'
        return key_message if key_message else direction_text[:200] + "..."
    
    def get_card_by_name(self, card_name: str) -> Optional[Dict]:
        """카드 이름으로 특정 카드 정보 조회"""
        mask = self.tarot_cards['타로카드 이름'] == card_name
        if mask.any():
            card = self.tarot_cards[mask].iloc[0]
            return {
                'card_name': card['타로카드 이름'],
                'basic_info': card['카드 기본정보'],
                'upright': card['정방향'],
                'reversed': card['역방향']
            }
        return None
    
    def search_cards_by_keyword(self, keyword: str) -> List[Dict]:
        """키워드로 카드 검색"""
        results = []
        keyword_lower = keyword.lower()
        
        for idx, card in self.tarot_cards.iterrows():
            # 카드 이름이나 기본정보에 키워드가 포함되어 있는지 확인
            if (keyword_lower in str(card['타로카드 이름']).lower() or 
                keyword_lower in str(card['카드 기본정보']).lower()):
                results.append({
                    'card_name': card['타로카드 이름'],
                    'basic_info': card['카드 기본정보'][:100] + "..."
                })
        
        return results
