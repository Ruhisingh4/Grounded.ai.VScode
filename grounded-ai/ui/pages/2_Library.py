# ui/pages/2_Library.py

import streamlit as st

def display_library():
    st.title("Document Library")
    st.write("Upload your documents and view the library of ingested documents.")

    uploaded_file = st.file_uploader("Choose a file", type=["pdf", "docx"])
    if uploaded_file is not None:
        # Here you would handle the file upload and ingestion process
        st.success("File uploaded successfully!")

    # Placeholder for displaying the list of documents in the library
    st.subheader("Ingested Documents")
    # This would be populated with actual document data from the database
    st.write("No documents available yet.")

if __name__ == "__main__":
    display_library()