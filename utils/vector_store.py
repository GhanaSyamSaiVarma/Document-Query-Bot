import re
from typing import List, Dict

class VectorStore:
    """Simple vector store using keyword-based embeddings"""
    
    @staticmethod
    def generate_keywords(text: str, top_k: int = 20) -> List[str]:
        """Extract top keywords from text"""
        # Extract words (4+ characters)
        words = re.findall(r'\b[a-z]{4,}\b', text.lower())
        
        # Count frequency
        word_freq = {}
        for word in words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Sort by frequency and return top K
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, _ in sorted_words[:top_k]]
    
    @staticmethod
    def calculate_similarity(query_keywords: List[str], chunk_keywords: List[str]) -> float:
        """Calculate similarity between query and chunk keywords"""
        if not query_keywords or not chunk_keywords:
            return 0.0
        
        query_set = set(query_keywords)
        chunk_set = set(chunk_keywords)
        
        intersection = len(query_set & chunk_set)
        union = (len(query_set) * len(chunk_set)) ** 0.5
        
        return intersection / union if union > 0 else 0.0
    
    @staticmethod
    def hybrid_search(query: str, vector_store: List[Dict], top_k: int = 10) -> List[Dict]:
        """Perform hybrid search combining semantic and keyword matching"""
        if not vector_store:
            return []
        
        # Generate query keywords
        query_keywords = VectorStore.generate_keywords(query)
        query_terms = [term for term in query.lower().split() if len(term) > 2]
        
        results = []
        
        for item in vector_store:
            # Semantic similarity using keyword overlap
            semantic_score = VectorStore.calculate_similarity(
                query_keywords,
                item['keywords']
            )
            
            # Keyword boost for exact matches
            keyword_score = 0
            text_lower = item['text'].lower()
            
            for term in query_terms:
                if term in text_lower:
                    keyword_score += 0.3
            
            # Combined score
            final_score = semantic_score + keyword_score
            
            results.append({
                **item,
                'score': final_score
            })
        
        # Sort by score and return top K
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]