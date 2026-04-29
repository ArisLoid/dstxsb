import numpy as np
from typing import List, Dict, Tuple, Optional
import hashlib
import json
from collections import defaultdict


class NearestNeighborSearch:
    def __init__(self, dimension: int = 128, trees: int = 10):
        self.dimension = dimension
        self.trees = trees
        self.annoy_index = None
        self.item_mapping = {}
        self.reverse_mapping = {}
        self.items = []
        self._init_index()

    def _init_index(self):
        try:
            from annoy import AnnoyIndex
            self.annoy_index = AnnoyIndex(self.dimension, 'angular')
        except ImportError:
            print("警告: Annoy未安装，将使用备用的KNN实现")
            self.annoy_index = None
            self.vectors = []

    def _text_to_vector(self, text: str, product_info: Dict = None) -> np.ndarray:
        if not text and not product_info:
            return np.zeros(self.dimension, dtype=np.float32)

        all_text = text or ''
        if product_info:
            for key, value in product_info.items():
                if isinstance(value, str):
                    all_text += ' ' + value
                elif isinstance(value, list):
                    all_text += ' ' + ' '.join(value)
                elif isinstance(value, dict):
                    all_text += ' ' + json.dumps(value)

        vector = self._simple_hash_vector(all_text)
        return vector.astype(np.float32)

    def _simple_hash_vector(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dimension, dtype=np.float32)

        words = text.lower().split()
        
        for word in words:
            hash_val = int(hashlib.md5(word.encode()).hexdigest()[:8], 16)
            
            for i in range(8):
                index = (hash_val + i) % self.dimension
                weight = 1.0 / (i + 1)
                vector[index] += weight
                vector[(index + self.dimension // 2) % self.dimension] -= weight * 0.5

        if np.linalg.norm(vector) > 0:
            vector = vector / np.linalg.norm(vector)

        return vector

    def _extract_feature_vector(self, product_info: Dict) -> np.ndarray:
        vector = np.zeros(self.dimension, dtype=np.float32)

        features = []
        
        if product_info.get('brand'):
            features.append(product_info['brand'])
        
        if product_info.get('model'):
            features.append(product_info['model'])
        
        if product_info.get('product_name'):
            features.append(product_info['product_name'])
        
        if product_info.get('keywords'):
            features.extend(product_info['keywords'])
        
        if product_info.get('specs'):
            for key, value in product_info['specs'].items():
                features.append(f"{key}:{value}")
        
        if product_info.get('color'):
            features.append(product_info['color'])
        
        if product_info.get('size'):
            features.append(product_info['size'])

        all_text = ' '.join(features)
        return self._simple_hash_vector(all_text)

    def add_item(self, item_id: str, product_info: Dict, metadata: Dict = None):
        vector = self._extract_feature_vector(product_info)
        
        if self.annoy_index is not None:
            idx = len(self.items)
            self.annoy_index.add_item(idx, vector)
            self.item_mapping[idx] = item_id
            self.reverse_mapping[item_id] = idx
        else:
            idx = len(self.items)
            self.vectors.append(vector)
            self.item_mapping[idx] = item_id
            self.reverse_mapping[item_id] = idx

        self.items.append({
            'id': item_id,
            'product_info': product_info,
            'metadata': metadata or {},
            'vector': vector
        })

    def build_index(self):
        if self.annoy_index is not None:
            self.annoy_index.build(self.trees)

    def search(self, query_product_info: Dict, top_k: int = 10, 
               search_k: int = 100) -> List[Tuple[str, float, Dict]]:
        query_vector = self._extract_feature_vector(query_product_info)
        
        if self.annoy_index is not None:
            indices, distances = self.annoy_index.get_nns_by_vector(
                query_vector, top_k, search_k=search_k, include_distances=True
            )
            
            results = []
            for idx, distance in zip(indices, distances):
                item_id = self.item_mapping[idx]
                item = self.items[idx]
                similarity = 1.0 - distance
                results.append((item_id, similarity, item))
        
        else:
            results = self._brute_force_search(query_vector, top_k)

        return results

    def _brute_force_search(self, query_vector: np.ndarray, top_k: int) -> List[Tuple[str, float, Dict]]:
        similarities = []
        
        for i, item in enumerate(self.items):
            if self.vectors:
                item_vector = self.vectors[i]
            else:
                item_vector = item.get('vector', np.zeros(self.dimension))
            
            if np.linalg.norm(query_vector) > 0 and np.linalg.norm(item_vector) > 0:
                similarity = np.dot(query_vector, item_vector) / (
                    np.linalg.norm(query_vector) * np.linalg.norm(item_vector)
                )
            else:
                similarity = 0.0
            
            similarities.append((item['id'], similarity, item))

        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]

    def search_by_text(self, query_text: str, top_k: int = 10) -> List[Tuple[str, float, Dict]]:
        query_vector = self._text_to_vector(query_text)
        return self._search_by_vector(query_vector, top_k)

    def _search_by_vector(self, query_vector: np.ndarray, top_k: int) -> List[Tuple[str, float, Dict]]:
        if self.annoy_index is not None:
            indices, distances = self.annoy_index.get_nns_by_vector(
                query_vector, top_k, include_distances=True
            )
            
            results = []
            for idx, distance in zip(indices, distances):
                item_id = self.item_mapping[idx]
                item = self.items[idx]
                similarity = 1.0 - distance
                results.append((item_id, similarity, item))
        
        else:
            results = self._brute_force_search(query_vector, top_k)

        return results

    def calculate_similarity(self, product1: Dict, product2: Dict) -> float:
        vec1 = self._extract_feature_vector(product1)
        vec2 = self._extract_feature_vector(product2)
        
        if np.linalg.norm(vec1) > 0 and np.linalg.norm(vec2) > 0:
            similarity = np.dot(vec1, vec2) / (
                np.linalg.norm(vec1) * np.linalg.norm(vec2)
            )
            return max(0.0, similarity)
        return 0.0

    def filter_by_similarity(self, results: List[Tuple[str, float, Dict]], 
                              threshold: float = 0.5) -> List[Tuple[str, float, Dict]]:
        return [(item_id, sim, item) for item_id, sim, item in results if sim >= threshold]

    def get_items_count(self) -> int:
        return len(self.items)

    def get_item(self, item_id: str) -> Optional[Dict]:
        if item_id in self.reverse_mapping:
            idx = self.reverse_mapping[item_id]
            return self.items[idx]
        return None

    def clear(self):
        self._init_index()
        self.item_mapping = {}
        self.reverse_mapping = {}
        self.items = []
        self.vectors = []

    def save_index(self, filepath: str):
        if self.annoy_index is not None:
            self.annoy_index.save(filepath)
        
        metadata = {
            'dimension': self.dimension,
            'trees': self.trees,
            'item_mapping': self.item_mapping,
            'reverse_mapping': self.reverse_mapping,
            'items': [
                {k: v for k, v in item.items() if k != 'vector'}
                for item in self.items
            ]
        }
        
        import json
        with open(f"{filepath}.meta.json", 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

    def load_index(self, filepath: str):
        if self.annoy_index is not None:
            self.annoy_index.load(filepath)
        
        import json
        try:
            with open(f"{filepath}.meta.json", 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            self.dimension = metadata.get('dimension', self.dimension)
            self.trees = metadata.get('trees', self.trees)
            self.item_mapping = {int(k): v for k, v in metadata.get('item_mapping', {}).items()}
            self.reverse_mapping = metadata.get('reverse_mapping', {})
            self.items = metadata.get('items', [])
            
            self.vectors = []
            for item in self.items:
                product_info = item.get('product_info', {})
                vector = self._extract_feature_vector(product_info)
                self.vectors.append(vector)
                
        except FileNotFoundError:
            print("警告: 元数据文件未找到")


class TextSimilarityCalculator:
    @staticmethod
    def jaccard_similarity(str1: str, str2: str) -> float:
        set1 = set(str1.lower().split())
        set2 = set(str2.lower().split())
        
        if not set1 and not set2:
            return 1.0
        if not set1 or not set2:
            return 0.0
        
        intersection = set1 & set2
        union = set1 | set2
        
        return len(intersection) / len(union)

    @staticmethod
    def levenshtein_distance(str1: str, str2: str) -> int:
        m, n = len(str1), len(str2)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        
        for i in range(m + 1):
            dp[i][0] = i
        for j in range(n + 1):
            dp[0][j] = j
        
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if str1[i - 1] == str2[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1]
                else:
                    dp[i][j] = min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1]) + 1
        
        return dp[m][n]

    @staticmethod
    def levenshtein_similarity(str1: str, str2: str) -> float:
        distance = TextSimilarityCalculator.levenshtein_distance(str1.lower(), str2.lower())
        max_len = max(len(str1), len(str2))
        
        if max_len == 0:
            return 1.0
        
        return 1.0 - distance / max_len

    @staticmethod
    def combined_similarity(str1: str, str2: str) -> float:
        if not str1 or not str2:
            return 0.0
        
        jaccard = TextSimilarityCalculator.jaccard_similarity(str1, str2)
        levenshtein = TextSimilarityCalculator.levenshtein_similarity(str1, str2)
        
        return 0.5 * jaccard + 0.5 * levenshtein
