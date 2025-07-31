# extract_backend_classes.py
# tarot_chat.ipynb에서 백엔드 클래스를 추출하는 스크립트

import json
import re

def extract_classes_from_notebook():
    """Jupyter notebook에서 Python 클래스들을 추출"""
    
    with open('/Users/zirran/project/tarot_chat.ipynb', 'r', encoding='utf-8') as f:
        notebook = json.load(f)
    
    # 클래스 코드를 찾을 패턴
    analyzer_cells = []
    recommender_cells = []
    found_analyzer = False
    found_recommender = False
    
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            source = ''.join(cell['source'])
            
            # ProgressiveConversationAnalyzer 관련 코드 찾기
            if 'class ProgressiveConversationAnalyzer' in source:
                analyzer_cells.append(source)
                found_analyzer = True
            elif found_analyzer and 'def ' in source and 'class' not in source:
                # 클래스 이후의 함수들도 포함
                if 'interactive_counseling_test' not in source:
                    continue
            
            # TarotEmbeddingRecommender 클래스 찾기
            if 'class TarotEmbeddingRecommender' in source:
                recommender_cells.append(source)
                found_recommender = True
    
    # Tarot_chat v3에서 ProgressiveConversationAnalyzer 찾기
    for i, cell in enumerate(notebook['cells']):
        if cell['cell_type'] == 'code':
            source = ''.join(cell['source'])
            if 'class ProgressiveConversationAnalyzer:' in source and 'v2' in source:
                # v2 버전의 클래스를 찾음
                analyzer_cells = [source]
                break
    
    # tarot_chat_backend.py 생성
    print("Creating tarot_chat_backend.py...")
    with open('/Users/zirran/project/Tarot_chat/tarot_chat_backend.py', 'w', encoding='utf-8') as f:
        f.write("""# tarot_chat_backend.py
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

""")
        if analyzer_cells:
            f.write('\n'.join(analyzer_cells))
        else:
            print("Warning: ProgressiveConversationAnalyzer not found in notebook")
    
    # tarot_embedding_recommender.py 생성
    print("Creating tarot_embedding_recommender.py...")
    with open('/Users/zirran/project/Tarot_chat/tarot_embedding_recommender.py', 'w', encoding='utf-8') as f:
        f.write("""# tarot_embedding_recommender.py
# Tarot Card Embedding-based Recommender System

import pandas as pd
import numpy as np
import json
import pickle
from typing import List, Dict, Tuple, Optional
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import os

""")
        if recommender_cells:
            f.write('\n'.join(recommender_cells))
        else:
            print("Warning: TarotEmbeddingRecommender not found in notebook")
    
    print("✅ 백엔드 클래스 파일이 생성되었습니다:")
    print("   - tarot_chat_backend.py")
    print("   - tarot_embedding_recommender.py")

if __name__ == "__main__":
    extract_classes_from_notebook()
