import os
print("DEBUG: Server script started")
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from openai import OpenAI
import config
from vector_store import VectorStore, get_files

# Initialize App
app = FastAPI()

# Data Models
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    sources: list[str]

# Global State
store = VectorStore()
# Initialize with test_docs by default or from env
DOCS_DIR = os.getenv("DOCS_DIR", "test_docs")

# Load documents on startup (simulated with a simple check, 
# in a real app might want a proper lifecycle event)
if os.path.exists(DOCS_DIR):
    print(f"Loading documents from {DOCS_DIR}...")
    try:
        store.add_documents(DOCS_DIR)
    except Exception as e:
        print(f"Warning: Failed to index documents: {e}")
        print("Chatbot will start but may not answer questions correctly until API key is set.")
else:
    print(f"Warning: {DOCS_DIR} not found. RAG will generally fail until docs are added.")

# client = OpenAI(api_key=config.OPENAI_API_KEY) # Moved to request handler

@app.post("/refresh")
async def refresh_index():
    """Refreshes the document index."""
    try:
        print("Refreshing index...")
        store.clear()
        if os.path.exists(DOCS_DIR):
            store.add_documents(DOCS_DIR)
            return {"message": "Index refreshed successfully", "files_found": len(get_files(DOCS_DIR))}
        else:
            return {"message": "Docs directory not found", "files_found": 0}
    except Exception as e:
        print(f"Error refreshing index: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    user_input = request.message.strip()
    if not user_input:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    try:
        # 1. Retrieve
        relevant_chunks = store.search(user_input, top_k=config.TOP_K_RESULTS)

        # 2. Construct Context
        context_str = ""
        citations = set()
        for chunk in relevant_chunks:
            context_str += f"\n--- Source: {chunk['source']} ---\n{chunk['text']}\n"
            citations.add(os.path.basename(chunk['source']))

        system_prompt = (
            "You are a helpful assistant that answers questions strictly based on the provided context. "
            "If the answer is not in the context, say 'I don't know.' and do not make up information. "
            "Always cite the source file names for your information."
        )

        user_message = f"Context:\n{context_str}\n\nQuestion: {user_input}"

        if not config.OPENAI_API_KEY:
            # Mock response
            return ChatResponse(
                response="[System] No OpenAI API Key detected. This is a mock response to demonstrate the UI. Please set OPENAI_API_KEY in your environment to get real answers.",
                sources=list(citations)
            )

        # 3. Generate
        client = OpenAI(api_key=config.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=config.CHAT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0
        )
        
        answer = response.choices[0].message.content
        return ChatResponse(response=answer, sources=list(citations))

    except Exception as e:
        print(f"Error processing chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Mount Static Files (Frontend)
# We mount this last so API routes take precedence
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    print("DEBUG: About to run uvicorn")
    uvicorn.run(app, host="0.0.0.0", port=8000)
