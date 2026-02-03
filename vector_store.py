import os
import glob
import numpy as np
import tiktoken
from openai import OpenAI
import config


# client = OpenAI(api_key=config.OPENAI_API_KEY) # Moved to functions


def get_files(directory):
    """
    Recursively find all text-based files in the directory.
    Ignores hidden files and binary extensions roughly.
    """
    files = []
    # Simple recursive glob
    path = os.path.join(directory, "**/*")
    for file_path in glob.glob(path, recursive=True):
        if os.path.isfile(file_path):
            # Support text and PDF
            if file_path.lower().endswith(('.txt', '.md', '.py', '.js', '.html', '.json', '.yml', '.yaml', '.pdf')):
                 files.append(file_path)
    return files

def load_file(file_path):
    """Reads content of a file. Supports text and PDF."""
    try:
        text = ""
        if file_path.lower().endswith('.pdf'):
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            for page in reader.pages:
                text += page.extract_text() + "\n"
        else:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()

        if not text:
            print(f"Warning: No text extracted from {file_path}")
        else:
            print(f"Successfully extracted {len(text)} characters from {file_path}")
            
        return text
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return ""

def split_text(text, max_tokens=config.CHUNK_SIZE):
    """
    Splits text into chunks of roughly max_tokens using tiktoken.
    This is a safe way to chunk.
    """
    tokenizer = tiktoken.get_encoding("cl100k_base")
    tokens = tokenizer.encode(text)
    
    chunks = []
    for i in range(0, len(tokens), max_tokens - config.CHUNK_OVERLAP):
        chunk_tokens = tokens[i : i + max_tokens]
        chunk_text = tokenizer.decode(chunk_tokens)
        chunks.append(chunk_text)
    return chunks

def get_embeddings(texts):
    """
    Generates embeddings for a list of texts.
    OpenAI API supports batching.
    """
    if not texts:
        return []
    
    # Clean newlines which can be noisy for embeddings
    cleaned_texts = [t.replace("\n", " ") for t in texts]
    
    if not config.OPENAI_API_KEY:
        print("Warning: No OpenAI API Key. Using mock embeddings.")
        # Return mock embeddings (1536 dimensions for text-embedding-3-small)
        return [list(np.zeros(1536)) for _ in texts]

    client = OpenAI(api_key=config.OPENAI_API_KEY)
    response = client.embeddings.create(input=cleaned_texts, model=config.EMBEDDING_MODEL)
    return [data.embedding for data in response.data]

class VectorStore:
    def __init__(self):
        self.chunks = [] # List of dicts: {'text': str, 'embedding': list, 'source': str}

    def clear(self):
        """Clears the vector store."""
        self.chunks = []
        print("Vector store cleared.")

    def add_documents(self, directory):
        """Loads, chunks, embeds, and stores documents from directory."""
        files = get_files(directory)
        print(f"Found {len(files)} files in {directory}...")
        
        all_chunks = []
        all_sources = []
        
        for f in files:
            content = load_file(f)
            if not content:
                continue
            
            file_chunks = split_text(content)
            for chunk in file_chunks:
                all_chunks.append(chunk)
                all_sources.append(f)
        
        if not all_chunks:
            print("No text content found.")
            return

        print(f"Generated {len(all_chunks)} chunks. Generating embeddings...")
        
        # Batching embeddings to avoid too huge payload if many files
        batch_size = 100
        for i in range(0, len(all_chunks), batch_size):
            batch_texts = all_chunks[i : i + batch_size]
            batch_embeddings = get_embeddings(batch_texts)
            
            for j, embedding in enumerate(batch_embeddings):
                self.chunks.append({
                    'text': batch_texts[j],
                    'embedding': embedding,
                    'source': all_sources[i + j]
                })
        
        print("Indexing complete.")

    def search(self, query, top_k=config.TOP_K_RESULTS):
        """
        Embeds query and returns top_k most similar chunks.
        """
        query_vec = get_embeddings([query])[0]
        
        results = []
        for item in self.chunks:
            # Cosine similarity: (A . B) / (||A|| * ||B||)
            # OpenAI embeddings are normalized, so dot product is sufficient
            score = np.dot(query_vec, item['embedding'])
            results.append((score, item))
        
        results.sort(key=lambda x: x[0], reverse=True)
        return [res[1] for res in results[:top_k]]
