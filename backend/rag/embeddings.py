"""Build the persistent ChromaDB knowledge base from Kerala agricultural PDFs."""

import time
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

RAG_DIR = Path(__file__).resolve().parent
PDF_FOLDER = RAG_DIR.parent / "documents"
CHROMA_DB_PATH = RAG_DIR / "chroma_db"

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def load_documents():
    documents = []
    pdf_files = sorted(PDF_FOLDER.glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files in {PDF_FOLDER}")

    skipped = 0
    for i, pdf in enumerate(pdf_files, start=1):
        try:
            print(f"[{i}/{len(pdf_files)}] Loading: {pdf.name}")
            pages = PyPDFLoader(str(pdf)).load()
            for page in pages:
                page.metadata["source_file"] = pdf.name
            documents.extend(pages)
        except Exception as exc:
            skipped += 1
            print(f"Skipped {pdf.name}: {exc}")

    print(f"Loaded pages: {len(documents)} | Skipped PDFs: {skipped}")
    return documents


def split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    chunks = splitter.split_documents(documents)
    print(f"Chunks created: {len(chunks)}")
    return chunks


def create_vector_db(chunks):
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(CHROMA_DB_PATH),
    )
    print(f"ChromaDB saved successfully to {CHROMA_DB_PATH}")


def main():
    start = time.time()
    documents = load_documents()
    chunks = split_documents(documents)
    create_vector_db(chunks)
    print(f"Completed in {(time.time() - start) / 60:.2f} minutes")


if __name__ == "__main__":
    main()
