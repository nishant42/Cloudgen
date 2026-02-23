from unittest.mock import patch
from cloud_lens.rag.vault import SemanticVault
from cloud_lens.rag.embedder import CloudEmbedder

def test_embedder_initialization():
    """
    Test that the CloudEmbedder parses its model name correctly.
    Note: We mock the actual Ollama HTTP calls to prevent the test
    from forcing a 300MB model download in CI environments.
    """
    with patch('ollama.Client') as mock_client:
        embedder = CloudEmbedder(model_name="test-model")
        assert embedder.model_name == "test-model"

def test_semantic_vault_mock_mode_without_uri():
    """
    If no MONGODB_URI is provided, the Vault should initialize
    in Mock Mode gracefully without crashing.
    """
    with patch('os.environ.get', return_value=None):
        with patch('ollama.Client'):
            vault = SemanticVault()
            assert vault.client is None
            
            # These should log warnings but not raise exceptions
            vault.store_chunks([])
            results = vault.query_cloud("Where are my public instances?")
            assert results == []
