import os 
from langchain_chroma import Chroma 
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from core.transcriber import format_timestamp

CHROMA_DIR = "vector_db"
COLLECTION_NAME = "meeting_transcript"
EMBEDDING_MODEL  = "all-MiniLM-L6-v2"

def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name = EMBEDDING_MODEL,
        model_kwargs = {"device" : 'cpu'}
    )

def build_vector_store(transcript : str)->Chroma:
    print("Building vector Store")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size = 500,
        chunk_overlap = 50
    )
    chunks = splitter.split_text(transcript)

    docs = [
        Document(page_content=chunk, metadata = {'chunk_index' : i})
        for i,chunk in enumerate(chunks)
    ]

    embeddings = get_embeddings()
    vector_store = Chroma.from_documents(
        documents= docs,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=CHROMA_DIR
    )

    return vector_store



def load_vector_store() ->Chroma:
    embeddings = get_embeddings()
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function= embeddings,
        persist_directory=CHROMA_DIR
    )

    return vector_store

def get_retriever(vector_store : Chroma, k :int = 4):
    return vector_store.as_retriever(
        search_type = 'similarity',
        search_kwargs = {"k":k}
    )


def build_timestamped_documents(
    segments: list, max_chunk_chars: int = 500, source_url: str | None = None
) -> list:
    """Group timestamped transcript segments without losing their time bounds."""
    docs = []
    current_text = ""
    current_start = None
    current_end = None
    chunk_index = 0

    def add_document():
        nonlocal chunk_index, current_text, current_start, current_end
        if not current_text.strip():
            return
        start_fmt = format_timestamp(current_start)
        end_fmt = format_timestamp(current_end)
        metadata = {
            "chunk_index": chunk_index,
            "start_time": float(current_start),
            "end_time": float(current_end),
            "timestamp_label": f"[{start_fmt} - {end_fmt}]",
        }
        if source_url:
            metadata["source_url"] = source_url
        docs.append(Document(page_content=current_text.strip(), metadata=metadata))
        chunk_index += 1

    for seg in segments:
        text = seg.get("text", "").strip()
        if not text:
            continue
        start = float(seg["start"])
        end = float(seg["end"])

        if current_text and len(current_text) + len(text) + 1 > max_chunk_chars:
            add_document()
            current_text = ""
            current_start = None
            current_end = None

        if current_start is None:
            current_start = start
        current_end = end
        current_text += (" " if current_text else "") + text

    add_document()
    return docs


def build_vector_store_with_timestamps(
    segments: list, source_url: str | None = None
) -> Chroma:
    """Build a fresh vector collection from timestamped transcript segments."""
    print("Building timestamp-aware Vector Store...")
    docs = build_timestamped_documents(segments, source_url=source_url)
    if not docs:
        raise ValueError("No timestamped transcript segments were produced.")

    embeddings = get_embeddings()

    # This collection represents the current test run. Remove prior plain-text or
    # stale transcript entries so retrieval cannot return documents without times.
    existing = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR,
    )
    existing.delete_collection()

    return Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=CHROMA_DIR,
    )
