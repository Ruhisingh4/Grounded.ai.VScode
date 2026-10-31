# ui/pages/1_Chat.py

import streamlit as st

def main():
    st.title("Grounded.ai Chat Assistant")
    st.write("Welcome to the Grounded.ai chat assistant. Ask your questions below:")

    question = st.text_input("Your Question:")
    
    if st.button("Ask"):
        if question:
            # Placeholder for the answer from the backend
            answer = "This is where the answer will be displayed."
            citations = []  # Placeholder for citations
            
            st.write("**Answer:**", answer)
            if citations:
                st.write("**Citations:**")
                for citation in citations:
                    st.write(citation)
        else:
            st.warning("Please enter a question.")

if __name__ == "__main__":
    main()