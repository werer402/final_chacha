import torch
import torch.nn.functional as F
from sentence_transformers import SentenceTransformer, util
import json
import os
from pathlib import Path

class FlexRouter:
    def __init__(self, model_name='paraphrase-multilingual-MiniLM-L12-v2'):
        self.model = SentenceTransformer(model_name)
        self.embeddings = None
        self.roles = []
        self.texts = []

    def load_base(self, json_path):
        """Загружает базу диалогов и индексирует их"""
        # if not os.path.exists(json_path):
        #     raise FileNotFoundError(f"Файл {json_path} не найден!")
        base_dir = Path(__file__).parent.parent   # adjust if needed
        full_path = base_dir/ "AI" / json_path
        with open(full_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Вытаскиваем тексты и соответствующие им роли
        self.texts = [item['messages'][0]['text'] for item in data]
        self.roles = [item['roles'][0] for item in data]
        
        print(f"⏳ Индексация {len(self.texts)} записей...")
        self.embeddings = self.model.encode(self.texts, convert_to_tensor=True)
        print("✅ ИИ-роутер готов. База знаний загружена.")

    def get_logits(self, message):
        """
        Анализирует сообщение и возвращает вероятности (логиты) для каждой роли.
        Никаких ID и проверок отпусков здесь нет — только чистая математика.
        """
        # Кодируем входящее сообщение
        query_vec = self.model.encode(message, convert_to_tensor=True)
        
        # Считаем косинусное сходство со всей базой
        cosine_scores = util.cos_sim(query_vec, self.embeddings)[0]
        
        # Берем ТОП-15 похожих примеров из базы для точности
        top_k = 15
        top_results = torch.topk(cosine_scores, k=top_k)
        
        # Собираем оценки по каждой роли
        role_stats = {
            "technologist": [], 
            "economist": [], 
            "dispatcher": [], 
            "sales": [], 
            "manager": []
        }
        
        for i in range(top_k):
            idx = top_results.indices[i].item()
            score = top_results.values[i].item()
            role = self.roles[idx]
            if role in role_stats:
                role_stats[role].append(score)
            
        # Считаем средний логгит (уверенность) для каждой роли
        logits = {}
        for role, scores in role_stats.items():
            # Если примеров этой роли нет в Топ-15, ставим 0.0
            logits[role] = sum(scores) / len(scores) if scores else 0.0
            
        return logits