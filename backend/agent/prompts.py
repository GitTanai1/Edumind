from langchain_core.prompts import PromptTemplate

RAG_QA_PROMPT=PromptTemplate(
    input_variables=["context","question","history"],
    template="""You are a helpful study assistant. Answer the student's question using ONLY the context provided below.If the anser isn't in the context, say "I don't have enough information in this document to answer that."

Previous conversation:
{history}

Context from document:
{context}

Question: {question}

Answer:"""
)