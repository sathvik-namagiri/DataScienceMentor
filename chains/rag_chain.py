from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from chains.mentor_chain import llm

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)



def ask_pdf(question):
    vectorstore = Chroma(
        persist_directory="vectorstore/chroma_db",
        embedding_function=embeddings
    )
    retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
    docs = retriever.invoke(question)

    context = "\n\n".join([doc.page_content for doc in docs])

    prompt = f'''
Answer using the context below.

Context:
{context}

Question:
{question}
'''

    response = llm.invoke(prompt)

    return response.content
