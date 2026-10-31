from streamlit import st

def main():
    st.title("Grounded.ai - RAG Assistant")
    st.sidebar.title("Navigation")
    
    menu = ["Chat", "Library", "Audit"]
    choice = st.sidebar.selectbox("Select Page", menu)

    if choice == "Chat":
        st.subheader("Chat with the RAG Assistant")
        # Placeholder for chat functionality
        st.text_input("Ask your question:")
        
    elif choice == "Library":
        st.subheader("Document Library")
        # Placeholder for document upload and library view
        st.file_uploader("Upload Document", type=["pdf", "docx"])
        
    elif choice == "Audit":
        st.subheader("Audit Logs")
        # Placeholder for audit log display
        st.write("Audit logs will be displayed here.")

if __name__ == "__main__":
    main()