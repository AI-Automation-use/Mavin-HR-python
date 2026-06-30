import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

import streamlit as st
from dotenv import load_dotenv
from openai import AzureOpenAI
from streamlit import runtime


APP_DIR = Path(__file__).resolve().parent
load_dotenv(APP_DIR / ".env")

DEFAULT_AZURE_ENDPOINT = os.getenv("AZURE_ENDPOINT", "")
DEFAULT_AZURE_API_KEY = os.getenv("AZURE_API_KEY", "")
DEFAULT_AZURE_API_VERSION = os.getenv("AZURE_API_VERSION", "2024-12-01-preview")
DEFAULT_VECTOR_STORE_ID = os.getenv("VECTOR_STORE_ID", "")
SUPPORTED_TYPES = ["pdf", "txt", "docx", "pptx", "csv", "md", "json", "html"]


def is_running_with_streamlit():
    return runtime.exists()


def get_client(endpoint: str, api_key: str, api_version: str) -> AzureOpenAI:
    return AzureOpenAI(
        azure_endpoint=endpoint.strip(),
        api_key=api_key.strip(),
        api_version=api_version.strip(),
    )


@st.cache_data(show_spinner=False)
def test_connection(endpoint: str, api_key: str, api_version: str):
    client = get_client(endpoint, api_key, api_version)
    stores = client.vector_stores.list(limit=1)
    count = len(getattr(stores, "data", []) or [])
    return f"Connection successful. Retrieved {count} vector store record(s)."


def find_vector_store_by_name(client: AzureOpenAI, vector_store_name: str):
    after = None

    while True:
        response = client.vector_stores.list(limit=100, after=after)
        for vector_store in response.data:
            if getattr(vector_store, "name", None) == vector_store_name:
                return vector_store

        if not response.has_more or not response.data:
            return None

        after = response.data[-1].id


def resolve_vector_store_id(
    client: AzureOpenAI,
    vector_store_id: str,
    vector_store_name: str,
) -> Optional[str]:
    if vector_store_id.strip():
        client.vector_stores.retrieve(vector_store_id.strip())
        return vector_store_id.strip()

    vector_store = find_vector_store_by_name(client, vector_store_name.strip())
    if vector_store:
        return vector_store.id

    return None


def upload_file(client: AzureOpenAI, vector_store_id: str, uploaded_file):
    suffix = os.path.splitext(uploaded_file.name)[1]
    temp_file_path = None

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(uploaded_file.getbuffer())
            temp_file_path = temp_file.name

        with open(temp_file_path, "rb") as file_handle:
            return client.vector_stores.files.upload_and_poll(
                vector_store_id=vector_store_id,
                file=file_handle,
            )
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)


def show_connection_error(error):
    st.error(f"Connection failed: {error}")
    st.info(
        "Check the endpoint, API key, API version, and whether vector stores are "
        "available for this Azure OpenAI resource."
    )


def show_upload_error(error):
    st.error(f"Upload failed: {error}")
    if "404" in str(error) or "Resource not found" in str(error):
        st.info(
            "The vector store was not found. Confirm the vector store ID/name belongs "
            "to the Azure OpenAI endpoint entered above."
        )


def main():
    st.set_page_config(
        page_title="Azure OpenAI Vector Store Uploader",
        layout="centered",
    )

    st.title("Azure OpenAI Vector Store Uploader")
    st.caption("Upload files into an existing Azure OpenAI vector store.")

    with st.sidebar:
        st.header("Inputs")
        st.write("Values are prefilled from `mavinproj/.env` when available.")

    endpoint = st.text_input(
        "Azure OpenAI endpoint",
        value=DEFAULT_AZURE_ENDPOINT,
        placeholder="https://<your-resource>.openai.azure.com/",
    )
    api_key = st.text_input(
        "API key",
        value=DEFAULT_AZURE_API_KEY,
        type="password",
        placeholder="Enter Azure OpenAI API key",
    )
    api_version = st.text_input(
        "API version",
        value=DEFAULT_AZURE_API_VERSION,
    )

    st.divider()
    st.subheader("Vector Store")

    vector_store_id = st.text_input(
        "Vector store ID",
        value=DEFAULT_VECTOR_STORE_ID,
        placeholder="vs_...",
    )
    vector_store_name = st.text_input(
        "Or vector store name",
        placeholder="example-doc-store",
        disabled=bool(vector_store_id.strip()),
    )

    uploaded_files = st.file_uploader(
        "Choose files",
        type=SUPPORTED_TYPES,
        accept_multiple_files=True,
    )

    if uploaded_files:
        st.info(f"{len(uploaded_files)} file(s) selected for upload.")
        for uploaded_file in uploaded_files:
            st.write(uploaded_file.name)

    test_col, upload_col = st.columns(2)

    with test_col:
        if st.button("Test connection", use_container_width=True):
            if not endpoint.strip() or not api_key.strip() or not api_version.strip():
                st.error("Endpoint, API key, and API version are required.")
            else:
                try:
                    message = test_connection(endpoint, api_key, api_version)
                    st.success(message)
                except Exception as error:
                    show_connection_error(error)

    with upload_col:
        upload_clicked = st.button(
            "Upload files",
            type="primary",
            use_container_width=True,
            disabled=not uploaded_files,
        )

    if upload_clicked:
        if not endpoint.strip() or not api_key.strip() or not api_version.strip():
            st.error("Endpoint, API key, and API version are required.")
            return

        if not vector_store_id.strip() and not vector_store_name.strip():
            st.error("Enter a vector store ID or vector store name.")
            return

        client = get_client(endpoint, api_key, api_version)

        try:
            with st.spinner("Checking vector store"):
                resolved_vector_store_id = resolve_vector_store_id(
                    client,
                    vector_store_id,
                    vector_store_name,
                )

            if not resolved_vector_store_id:
                st.error(f"Vector store '{vector_store_name}' was not found.")
                return

            st.info(f"Using vector store ID: {resolved_vector_store_id}")
            progress = st.progress(0)
            success_count = 0
            failed_files = []

            for index, uploaded_file in enumerate(uploaded_files, start=1):
                try:
                    with st.spinner(f"Uploading and indexing {uploaded_file.name}"):
                        vector_store_file = upload_file(
                            client,
                            resolved_vector_store_id,
                            uploaded_file,
                        )

                    status = getattr(vector_store_file, "status", "unknown")
                    st.success(f"Uploaded {uploaded_file.name}. Status: {status}")
                    success_count += 1
                except Exception as error:
                    failed_files.append((uploaded_file.name, str(error)))
                    st.error(f"Failed {uploaded_file.name}: {error}")

                progress.progress(index / len(uploaded_files))

            if success_count:
                st.success(f"Done. {success_count} file(s) uploaded successfully.")

            if failed_files:
                st.warning("Some files failed to upload.")
                for filename, reason in failed_files:
                    st.write(f"- {filename}: {reason}")

            try:
                latest_store = client.vector_stores.retrieve(resolved_vector_store_id)
                st.subheader("Final vector store status")
                st.json(
                    {
                        "id": getattr(latest_store, "id", None),
                        "name": getattr(latest_store, "name", None),
                        "status": getattr(latest_store, "status", None),
                        "file_counts": getattr(latest_store, "file_counts", None),
                    }
                )
            except Exception:
                pass

        except Exception as error:
            show_upload_error(error)

    st.divider()
    st.subheader("Run Command")
    st.code("streamlit run streamlituiapp.py", language="powershell")


if __name__ == "__main__":
    if not is_running_with_streamlit():
        print("Run this app with Streamlit:")
        print("  streamlit run streamlituiapp.py")
        sys.exit(0)

    main()
