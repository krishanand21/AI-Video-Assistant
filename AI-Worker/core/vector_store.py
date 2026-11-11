import os 
from langchain_chroma import Chroma 
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from core.transcriber import format_timestamp

import re

CHROMA_DIR = "vector_db"
COLLECTION_NAME = "meeting_transcript"
EMBEDDING_MODEL  = "all-MiniLM-L6-v2"

def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name = EMBEDDING_MODEL,
        model_kwargs = {"device" : 'cpu'}
    )

def get_meeting_collection_name(
    meeting_id: str,
    transcript_version: int = 1
) -> str:
    """
    Generate a unique ChromaDB collection name for a meeting version.
    """
    safe_meeting_id = re.sub(r"[^a-zA-Z0-9_-]", "_", meeting_id)

    return f"meeting_{safe_meeting_id}_v{transcript_version}"


def build_vector_store_for_meeting(
    segments: list,
    meeting_id: str,
    transcript_version: int = 1,
    source_url: str | None = None
) -> Chroma:
    """
    Build or reuse a persistent vector collection for one meeting version.
    """

    collection_name = get_meeting_collection_name(
        meeting_id,
        transcript_version
    )

    print(f"Building vector store: {collection_name}")

    docs = build_timestamped_documents(
        segments,
        source_url=source_url
    )

    if not docs:
        raise ValueError("No timestamped transcript segments were produced.")

    embeddings = get_embeddings()

    vector_store = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR
    )

    existing_count = vector_store._collection.count()

    if existing_count == len(docs):
        print("Existing vector collection found. Reusing it.")
        return vector_store

    # Stable IDs make retries update the same chunks instead of
    # creating duplicate entries.
    document_ids = [
        f"{collection_name}_chunk_{index}"
        for index in range(len(docs))
    ]

    vector_store.add_documents(
        documents=docs,
        ids=document_ids
    )

    print(f"Stored {len(docs)} transcript chunks.")

    return vector_store


def load_vector_store_for_meeting(
    meeting_id: str,
    transcript_version: int = 1
) -> Chroma:
    """
    Load an already-existing meeting-specific vector collection.
    """

    collection_name = get_meeting_collection_name(
        meeting_id,
        transcript_version
    )

    embeddings = get_embeddings()

    vector_store = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR
    )

    if vector_store._collection.count() == 0:
        raise ValueError(
            f"No indexed transcript found for {collection_name}"
        )

    return vector_store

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
        
    segments: list,
    source_url: str | None = None,
    meeting_id: str = "legacy",
    transcript_version: int = 1
) -> Chroma:
    """
    Compatibility wrapper for timestamp-aware meeting indexing.
    """
    return build_vector_store_for_meeting(
        segments=segments,
        meeting_id=meeting_id,
        transcript_version=transcript_version,
        source_url=source_url
    )
def build_vector_store_from_transcript(
    transcript: str,
    meeting_id: str,
    transcript_version: int = 1
):
    if not transcript or not transcript.strip():
        raise ValueError("Transcript is empty. Cannot create vector index.")

    collection_name = get_meeting_collection_name(
        meeting_id,
        transcript_version
    )

    # Split the saved transcript into smaller searchable chunks.
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150
    )

    chunks = splitter.split_text(transcript)

    if not chunks:
        raise ValueError("No text chunks were generated.")

    documents = [
        Document(
            page_content=chunk,
            metadata={
                "meeting_id": meeting_id,
                "transcript_version": transcript_version,
                "chunk_index": index
            }
        )
        for index, chunk in enumerate(chunks)
    ]

    embeddings = get_embeddings()

    # Delete only this meeting's old collection, never other meetings.
    existing_store = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR
    )
    existing_store.delete_collection()

    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        collection_name=collection_name,
        persist_directory=CHROMA_DIR,
        ids=[
            f"{collection_name}_chunk_{index}"
            for index in range(len(documents))
        ]
    )

    print(
        f"Indexed {len(documents)} chunks in collection: {collection_name}"
    )

    return vector_store
