# Audit Page for Grounded.ai

import streamlit as st
from src.grounded.compliance.audit_log import get_audit_logs

def display_audit_logs():
    """Fetch and display audit logs."""
    logs = get_audit_logs()
    if logs:
        for log in logs:
            st.write(f"Timestamp: {log.timestamp}")
            st.write(f"Action: {log.action}")
            st.write(f"Document ID: {log.document_id}")
            st.write(f"User: {log.user}")
            st.write("---")
    else:
        st.write("No audit logs available.")

def main():
    """Main function to render the audit page."""
    st.title("Audit Logs")
    st.subheader("Compliance Reports and Audit Logs")
    display_audit_logs()

if __name__ == "__main__":
    main()