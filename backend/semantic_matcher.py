"""
Semantic similarity matcher for detecting specific question types
"""
import logging
from sentence_transformers import SentenceTransformer, util
import torch

logger = logging.getLogger(__name__)

class SemanticMatcher:
    """
    Uses sentence transformers to detect semantic similarity between questions
    """
    
    def __init__(self, model_name='all-MiniLM-L6-v2'):
        """
        Initialize the semantic matcher with a lightweight model
        
        Args:
            model_name: Name of the sentence transformer model to use
                       'all-MiniLM-L6-v2' is fast and good for semantic similarity
        """
        try:
            logger.info(f"Loading sentence transformer model: {model_name}")
            self.model = SentenceTransformer(model_name)
            self.model.eval()  # Set to evaluation mode
            logger.info("Sentence transformer model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading sentence transformer model: {e}")
            self.model = None
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate semantic similarity between two texts
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            Similarity score between 0 and 1 (higher means more similar)
        """
        if not self.model:
            logger.warning("Model not loaded, falling back to exact match")
            return 1.0 if text1.lower() == text2.lower() else 0.0
        
        try:
            # Encode both texts
            embeddings = self.model.encode([text1, text2], convert_to_tensor=True)
            
            # Calculate cosine similarity
            similarity = util.cos_sim(embeddings[0], embeddings[1])
            
            return float(similarity.item())
        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            return 0.0
    
    def is_similar_to_any(self, question: str, reference_questions: list, threshold: float = 0.6) -> bool:
        """
        Check if a question is semantically similar to any reference question
        
        Args:
            question: The user's question
            reference_questions: List of reference questions to compare against
            threshold: Minimum similarity score to consider a match (0.0 to 1.0)
            
        Returns:
            True if question is similar to any reference question above threshold
        """
        if not self.model:
            logger.warning("Model not loaded, using keyword fallback")
            question_lower = question.lower()
            return any(ref.lower() in question_lower for ref in reference_questions)
        
        try:
            # Encode the user's question
            question_embedding = self.model.encode(question, convert_to_tensor=True)
            
            # Encode all reference questions
            reference_embeddings = self.model.encode(reference_questions, convert_to_tensor=True)
            
            # Calculate similarities
            similarities = util.cos_sim(question_embedding, reference_embeddings)[0]
            
            # Check if any similarity exceeds threshold
            max_similarity = float(torch.max(similarities).item())
            
            logger.info(f"Question: '{question[:50]}...' | Max similarity: {max_similarity:.3f}")
            
            return max_similarity >= threshold
        except Exception as e:
            logger.error(f"Error in similarity check: {e}")
            # Fallback to keyword matching
            question_lower = question.lower()
            return any(ref.lower() in question_lower for ref in reference_questions)
    
    def find_most_similar(self, question: str, reference_questions: list) -> tuple:
        """
        Find the most similar reference question and its similarity score
        
        Args:
            question: The user's question
            reference_questions: List of reference questions to compare against
            
        Returns:
            Tuple of (most_similar_question, similarity_score)
        """
        if not self.model or not reference_questions:
            return (None, 0.0)
        
        try:
            # Encode the user's question
            question_embedding = self.model.encode(question, convert_to_tensor=True)
            
            # Encode all reference questions
            reference_embeddings = self.model.encode(reference_questions, convert_to_tensor=True)
            
            # Calculate similarities
            similarities = util.cos_sim(question_embedding, reference_embeddings)[0]
            
            # Find the maximum similarity and its index
            max_similarity = float(torch.max(similarities).item())
            max_index = int(torch.argmax(similarities).item())
            
            most_similar = reference_questions[max_index]
            
            logger.info(f"Most similar to '{question[:50]}...': '{most_similar}' (score: {max_similarity:.3f})")
            
            return (most_similar, max_similarity)
        except Exception as e:
            logger.error(f"Error finding most similar: {e}")
            return (None, 0.0)


# Singleton instance
_semantic_matcher = None

def get_semantic_matcher() -> SemanticMatcher:
    """
    Get or create the singleton semantic matcher instance
    """
    global _semantic_matcher
    if _semantic_matcher is None:
        _semantic_matcher = SemanticMatcher()
    return _semantic_matcher

