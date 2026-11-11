import whisper
import os
import requests
from pydub import AudioSegment

# Sarvam's sync STT-translate API rejects audio longer than 30s.
# We slice each chunk into 25s pieces (with a 5s safety margin) before sending.
SARVAM_PIECE_SECONDS = 25


WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")


SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
SARVAM_STT_TRANSLATE_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_MODEL = os.getenv("SARVAM_STT_MODEL", "saaras:v4")

_model = None


def load_model():

    global _model  

    if _model is None: 
        print(f"Loading Whisper model: {WHISPER_MODEL} ...")
        _model = whisper.load_model(WHISPER_MODEL) 
        print("Whisper model loaded.")
    return _model 

def format_timestamp(seconds: float) -> str:
    """Converts seconds into MM:SS or HH:MM:SS format."""
    mins, secs = divmod(int(seconds), 60)
    hours, mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"

def transcribe_chunk_whisper(chunk_path: str, time_offset_sec: float = 0.0) -> list:
    """Extracts timestamped text segments from a single audio chunk."""
    model = load_model()
    result = model.transcribe(chunk_path, task="transcribe")
    
    timestamped_segments = []
    for segment in result.get("segments", []):
        timestamped_segments.append({
            "start": round(time_offset_sec + segment["start"], 2),
            "end": round(time_offset_sec + segment["end"], 2),
            "text": segment["text"].strip()
        })
    return timestamped_segments

def _send_to_sarvam(piece_path: str) -> str:
    """Send one ≤30s WAV file to Sarvam and return the English transcript."""
    headers = {"api-subscription-key": SARVAM_API_KEY}

    with open(piece_path, "rb") as f:
        files = {"file": (os.path.basename(piece_path), f, "audio/wav")}
        data = {
    "model": "saaras:v4",
    "mode": "translate"
}
        response = requests.post(
            SARVAM_STT_TRANSLATE_URL,
            headers=headers,
            files=files,
            data=data,
            timeout=120,
        )

    if not response.ok:
        print(f"\n❌ Sarvam returned {response.status_code}")
        print(f"Response body: {response.text}\n")
        response.raise_for_status()

    return response.json().get("transcript", "")


def transcribe_chunk_sarvam(chunk_path: str) -> str:
    """
    Sarvam sync API only accepts ≤30s audio. We split this chunk into
    25-second pieces, send each separately, and join the transcripts.
    """
    if not SARVAM_API_KEY:
        raise RuntimeError("SARVAM_API_KEY is not set in environment / .env")

    audio = AudioSegment.from_wav(chunk_path)
    piece_ms = SARVAM_PIECE_SECONDS * 1000

    full_text = ""
    total_pieces = (len(audio) + piece_ms - 1) // piece_ms

    for i, start in enumerate(range(0, len(audio), piece_ms)):
        piece = audio[start: start + piece_ms]
        piece_path = f"{chunk_path}_sv_{i}.wav"
        piece.export(piece_path, format="wav")

        try:
            print(f"  → Sarvam piece {i + 1}/{total_pieces} ...")
            full_text += _send_to_sarvam(piece_path) + " "
        finally:
            if os.path.exists(piece_path):
                os.remove(piece_path)

    return full_text.strip()


def transcribe_chunk_sarvam_with_timestamps(
    chunk_path: str, time_offset_sec: float = 0.0
) -> list:
    """Transcribe Sarvam's short pieces and retain each piece's time range.

    Sarvam's synchronous endpoint returns text without word/segment times, so
    citations for this route identify the 25-second audio piece that produced it.
    """
    if not SARVAM_API_KEY:
        raise RuntimeError("SARVAM_API_KEY is not set in environment / .env")

    audio = AudioSegment.from_wav(chunk_path)
    piece_ms = SARVAM_PIECE_SECONDS * 1000
    timestamped_segments = []

    for i, local_start_ms in enumerate(range(0, len(audio), piece_ms)):
        piece = audio[local_start_ms:local_start_ms + piece_ms]
        piece_path = f"{chunk_path}_sv_{i}.wav"
        piece.export(piece_path, format="wav")
        try:
            text = _send_to_sarvam(piece_path).strip()
            if text:
                timestamped_segments.append({
                    "start": round(time_offset_sec + local_start_ms / 1000, 2),
                    "end": round(time_offset_sec + (local_start_ms + len(piece)) / 1000, 2),
                    "text": text,
                })
        finally:
            if os.path.exists(piece_path):
                os.remove(piece_path)

    return timestamped_segments

   



def transcribe_chunk(chunk_path: str, language: str = "english") -> str:
    """
    Route one chunk to Whisper or Sarvam depending on language choice.
    - english  → Whisper (local model)
    - hinglish → Sarvam (translates to English while transcribing)
    """
    if language.lower() == "hinglish":
        return transcribe_chunk_sarvam(chunk_path)
    # Keep the legacy plain-text pipeline compatible with the timestamped
    # Whisper helper, which returns a list of segment dictionaries.
    segments = transcribe_chunk_whisper(chunk_path)
    return " ".join(segment["text"] for segment in segments)


def transcribe_all(chunks: list, language: str = "english") -> str:

    full_transcript = "" 

    engine = "Sarvam AI" if language.lower() == "hinglish" else "Whisper"
    print(f"Using {engine} for transcription.")

    for i, chunk in enumerate(chunks):  

        print(f"Transcribing chunk {i + 1}/{len(chunks)}...")

        text = transcribe_chunk(chunk, language=language)  

        full_transcript += text + " "  

    print("Transcription complete.")

    return full_transcript.strip()  


def transcribe_all_with_timestamps(chunks: list, language: str = "english") -> list:
    """Transcribe chunks to timestamped segments on the original audio timeline."""
    all_segments = []
    offset = 0.0

    for i, chunk in enumerate(chunks):
        print(f"Transcribing chunk {i + 1}/{len(chunks)}...")
        if language.lower() == "hinglish":
            segments = transcribe_chunk_sarvam_with_timestamps(chunk, time_offset_sec=offset)
        else:
            segments = transcribe_chunk_whisper(chunk, time_offset_sec=offset)
        all_segments.extend(segments)
        # Use the actual duration so the offset remains correct if chunk sizing changes.
        offset += len(AudioSegment.from_wav(chunk)) / 1000

    print("Timestamped transcription complete.")
    return all_segments
