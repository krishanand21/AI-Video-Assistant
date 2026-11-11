from dotenv import load_dotenv

# Load configuration before importing modules that read environment variables
# at import time (for example, core.transcriber caches SARVAM_API_KEY).
load_dotenv()

from utils.audio_processor import process_input
from core.transcriber import transcribe_all_with_timestamps
from core.summarise import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain_with_citations, ask_question
from core.vector_store import build_vector_store_for_meeting

def run_pipeline(
    source: str,
    language: str = "english",
    build_rag: bool = True,
    meeting_id: str | None = None,
    transcript_version: int = 1
) -> dict:
    print("starting AI Video Assistant")

    chunks = process_input(source)

    segments = transcribe_all_with_timestamps(chunks, language=language)
    transcript = " ".join(segment["text"] for segment in segments)
    print(f"raw transcription (first 300 characters ) {transcript[:300]}")

    title = generate_title(transcript)

    summary = summarize(transcript)

    action_item = extract_action_items(transcript)

    decisions = extract_key_decisions(transcript)
    questions = extract_questions(transcript)
    
    vector_store = None
    rag_chain = None

    if build_rag:
        if not meeting_id:
            raise ValueError(
                "meeting_id is required when building a meeting vector store"
        )

        video_url = source if source.startswith(("http://", "https://")) else None

        vector_store = build_vector_store_for_meeting(
            segments=segments,
            meeting_id=meeting_id,
            transcript_version=transcript_version,
            source_url=video_url
    )

        rag_chain = build_rag_chain_with_citations(vector_store)

    return {
        "title": title,
        "transcript": transcript,
        "summary": summary,
        "action_items": action_item,
        "key_decisions": decisions,
        "open_questions": questions,
         # New field: ChromaDB collection name
        "vector_collection": (
            vector_store._collection.name if vector_store else None
        ),
        "rag_chain": rag_chain,
    }

if __name__ == "__main__":
    # CLI entry point
    source = input("Enter YouTube URL or local file path: ").strip()
    language = input("Language (english/hinglish): ").strip() or "english"
    result = run_pipeline(source, language)

    print("\n" + "=" * 60)
    print(f"📌 Title: {result['title']}")
    print(f"\n📋 Summary:\n{result['summary']}")
    print(f"\n✅ Action Items:\n{result['action_items']}")
    print(f"\n🔑 Key Decisions:\n{result['key_decisions']}")
    print(f"\n❓ Open Questions:\n{result['open_questions']}")
    print("=" * 60)

    # Phase 2 — Chat with your meeting via RAG
    print("\n💬 Chat with your meeting (type 'exit' to quit)\n")
    rag_chain = result["rag_chain"]
    while True:
        question = input("You: ").strip()
        if question.lower() in ["exit", "quit", "q"]:
            print("👋 Goodbye!")
            break
        if not question:
            continue
        answer = ask_question(rag_chain, question)
        print(f"\n🤖 Assistant: {answer}\n")
