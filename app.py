import os
import streamlit as st
from database.db import Base, engine, SessionLocal
from database.models import Chat, Message
from chains.mentor_chain import ask_mentor
from chains.rag_chain import ask_pdf
from vectorstore.ingest import create_vectorstore

os.makedirs("uploads", exist_ok=True)

Base.metadata.create_all(bind=engine)

st.set_page_config(
    page_title="AI Data Science Mentor",
    layout="wide"
)

if "chat_id" not in st.session_state:
    st.session_state.chat_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []

def create_new_chat():
    db = SessionLocal()

    new_chat = Chat(title="New Chat")
    db.add(new_chat)
    db.commit()
    db.refresh(new_chat)

    st.session_state.chat_id = new_chat.id
    st.session_state.messages = []

    db.close()

st.sidebar.title("AI Data Science Mentor")

if st.sidebar.button("+ New Chat"):
    create_new_chat()

search_query = st.sidebar.text_input("Search Chats", "")

db = SessionLocal()

chats = db.query(Chat).all()

st.sidebar.subheader("Chat History")

for chat in chats:
    if search_query.lower() in chat.title.lower():
        if st.sidebar.button(chat.title, key=chat.id):
            st.session_state.chat_id = chat.id

            messages = db.query(Message).filter(
                Message.chat_id == chat.id
            ).all()

            st.session_state.messages = [
                {
                    "role": m.role,
                    "content": m.content
                }
                for m in messages
            ]

uploaded_file = st.sidebar.file_uploader(
    "Upload PDF",
    type=["pdf"]
)

if uploaded_file:
    file_path = f"uploads/{uploaded_file.name}"

    if st.session_state.get("processed_file") != file_path:
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        create_vectorstore(file_path)
        st.session_state["processed_file"] = file_path

    st.sidebar.success("PDF uploaded successfully")

if st.sidebar.button("Clear Current Chat"):
    st.session_state.messages = []

st.title("AI Data Science Mentor")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Ask anything about Data Science...")

if prompt:
    if st.session_state.chat_id is None:
        create_new_chat()

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    use_rag = uploaded_file is not None

    if use_rag:
        response = ask_pdf(prompt)
    else:
        response = ask_mentor(prompt)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })

    with st.chat_message("assistant"):
        st.markdown(response)

    db_message_user = Message(
        chat_id=st.session_state.chat_id,
        role="user",
        content=prompt
    )

    db_message_ai = Message(
        chat_id=st.session_state.chat_id,
        role="assistant",
        content=response
    )

    db.add(db_message_user)
    db.add(db_message_ai)
    db.commit()

    current_chat = db.query(Chat).filter(
        Chat.id == st.session_state.chat_id
    ).first()

    if current_chat.title == "New Chat":
        current_chat.title = prompt[:30]
        db.commit()

db.close()
