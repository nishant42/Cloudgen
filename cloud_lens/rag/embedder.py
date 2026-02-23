import ollama
import logging
from typing import List

logger = logging.getLogger(__name__)

class CloudEmbedder:
    """
    Connects to a local Ollama instance to generate Vector Embeddings
    for AWS Markdown chunks.
    Requires `nomic-embed-text` to be pulled locally.
    """
    def __init__(self, model_name: str = "nomic-embed-text"):
        self.model_name = model_name
        self.client = ollama.Client(host='http://localhost:11434')
        self._ensure_model()

    def _ensure_model(self):
        """Check if the embedding model is available locally, pull if not."""
        try:
            models = self.client.list()
            # Ollama v0.4+ returns a ListResponse object containing Model objects
            if getattr(models, 'models', None):
                available = [m.model for m in models.models]
            else:
                available = [m.get('name', '') for m in models.get('models', [])]
            
            # Ollama tags versions e.g., nomic-embed-text:latest
            if not any(m.startswith(self.model_name) for m in available):
                logger.info(f"Pulling embedding model {self.model_name}. This may take a minute...")
                self.client.pull(self.model_name)
        except Exception as e:
            logger.error(f"Failed to connect to local Ollama. Ensure Ollama is running. Error: {e}")
            raise

    def embed_text(self, text: str) -> List[float]:
        """
        Converts a Markdown chunk into a numerical vector.
        """
        try:
            response = self.client.embeddings(model=self.model_name, prompt=text)
            return response['embedding'] # List[float] usually 768 dimensions for nomic
        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            raise
