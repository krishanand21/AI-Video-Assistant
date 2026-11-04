from dotenv import load_dotenv

load_dotenv()  # Load API keys before importing modules that read environment variables.

from utils.audio_processor import process_input
from core.transcriber import transcribe_all_with_timestamps
from core.vector_store import build_vector_store_with_timestamps
from core.rag_engine import build_rag_chain_with_citations, ask_question
from core.summarise import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions


def main():
    source = input("YouTube URL or local audio/video path: ").strip()
    if not source:
        raise SystemExit("A YouTube URL or local file path is required.")

    language = input("Language (english/hinglish) [english]: ").strip() or "english"
    if language.lower() not in {"english", "hinglish"}:
        raise SystemExit("Language must be 'english' or 'hinglish'.")

    audio_chunks = process_input(source)
    segments = transcribe_all_with_timestamps(audio_chunks, language=language)
    if not segments:
        raise SystemExit("Transcription returned no timestamped segments.")
    transcript = " ".join(segment["text"] for segment in segments)

    # Keep the transcript analysis that this script previously produced.
    title = generate_title(transcript)
    summary = summarize(transcript)
    action_items = extract_action_items(transcript)
    decisions = extract_key_decisions(transcript)
    questions = extract_questions(transcript)

    print(f"\nTitle: {title}\n\nSummary:\n{summary}")
    print(f"\nAction items:\n{action_items}")
    print(f"\nKey decisions:\n{decisions}")
    print(f"\nOpen questions:\n{questions}")

    video_url = source if source.startswith(("http://", "https://")) else None
    vector_db = build_vector_store_with_timestamps(segments, source_url=video_url)
    rag_chain = build_rag_chain_with_citations(vector_db)

    print("\nTranscript is indexed with timestamp citations. Ask a question or type 'exit'.\n")
    while True:
        question = input("You: ").strip()
        if question.lower() in {"exit", "quit", "q"}:
            break
        if question:
            print(f"\nAssistant: {ask_question(rag_chain, question)}\n")


if __name__ == "__main__":
    main()
