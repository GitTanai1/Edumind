from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
import os

from core.embeddings import search_chunks
from agent.prompts import RAG_QA_PROMPT

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    google_api_key=os.getenv("GEMINI_API_KEY")
)

conversation_memory = {}

def get_history(document_id: int) -> str:
    if document_id not in conversation_memory:
        return "No previous conversation."
    
    history_list = conversation_memory[document_id]
    formatted = ""
    for exchange in history_list:
        formatted += f"User: {exchange['question']}\nAI: {exchange['answer']}\n"
    return formatted

def save_to_history(document_id: int, question: str, answer: str):
    if document_id not in conversation_memory:
        conversation_memory[document_id] = []
    
    conversation_memory[document_id].append({
        "question": question,
        "answer": answer
    })
    
    conversation_memory[document_id] = conversation_memory[document_id][-5:]

def answer_question(document_id: int, question: str) -> dict:
    relevant_chunks = search_chunks(document_id, question, n_results=5)
    
    context = ""
    for i, chunk in enumerate(relevant_chunks):
        context += f"--- Chunk {i+1} ---\n{chunk}\n\n"
    
    history = get_history(document_id)
    
    prompt = RAG_QA_PROMPT.format(
        context=context,
        question=question,
        history=history
    )
    try:
        response = llm.invoke(prompt)
        answer = response.content
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "quota" in error_msg.lower() or "RESOURCE_EXHAUSTED" in error_msg:
            answer = "I'm currently unavailable due to API rate limits. The free tier allows limited requests per day. Please try again later."
        elif "503" in error_msg or "UNAVAILABLE" in error_msg:
            answer = "The AI service is temporarily unavailable due to high demand. Please try again in a few minutes."
        else:
            answer = "I encountered an error processing your request. Please try again."
    
    save_to_history(document_id, question, answer)
    
    return {
        "answer": answer,
        "sources": [f"chunk_{i+1}" for i in range(len(relevant_chunks))]
    }