import os

# API Key
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Model Settings
EMBEDDING_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4o"  # Or gpt-3.5-turbo

# Chunking Settings
CHUNK_SIZE = 500  # tokens
CHUNK_OVERLAP = 50  # tokens

# Search Settings
TOP_K_RESULTS = 3
