import argparse
import sys
import os
from openai import OpenAI
import config
from vector_store import VectorStore

def main():
    parser = argparse.ArgumentParser(description="Local RAG Chatbot")
    parser.add_argument("--docs", type=str, required=True, help="Path to the folder containing documents")
    args = parser.parse_args()

    if not os.path.exists(args.docs):
        print(f"Error: Directory '{args.docs}' does not exist.")
        sys.exit(1)

    print(f"Initializing chatbot with documents from: {args.docs}")
    
    # 1. Initialize & Index
    store = VectorStore()
    store.add_documents(args.docs)
    
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    
    print("\nChatbot ready! Type 'exit' or 'quit' to stop.")
    print("------------------------------------------------")

    # 2. Interactive Loop
    while True:
        try:
            user_input = input("\nYou: ").strip()
        except KeyboardInterrupt:
            print("\nExiting...")
            break
            
        if user_input.lower() in ("exit", "quit"):
            break
        if not user_input:
            continue

        # 3. Retrieve
        relevant_chunks = store.search(user_input, top_k=config.TOP_K_RESULTS)
        
        # 4. Construct Context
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

        # 5. Generate
        try:
            response = client.chat.completions.create(
                model=config.CHAT_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                temperature=0  # Low temp for factual consistency
            )
            
            answer = response.choices[0].message.content
            print(f"\nBot: {answer}")
            
            # (Optional) Explicitly listing citations if the model didn't, but the prompt asks it to.
            # We can also just print the sources found:
            # print(f"\n[Sources used: {', '.join(citations)}]")

        except Exception as e:
            print(f"Error during generation: {e}")

if __name__ == "__main__":
    main()
