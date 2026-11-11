from dotenv import load_dotenv
load_dotenv()
import json
import sys
from contextlib import redirect_stdout

from core.rag_engine import load_meeting_rag_chain, ask_question


def main():
    try:
        job = json.load(sys.stdin)

        meeting_id = job["meetingId"]
        transcript_version = job.get("transcriptVersion", 1)
        question = job["question"].strip()

        if not question:
            raise ValueError("Question cannot be empty")

        # Keep logs out of stdout because Express expects JSON there.
        with redirect_stdout(sys.stderr):
            rag_chain = load_meeting_rag_chain(
                meeting_id=meeting_id,
                transcript_version=transcript_version
            )

            answer = ask_question(rag_chain, question)

        print(json.dumps({
            "success": True,
            "meetingId": meeting_id,
            "question": question,
            "answer": answer
        }))

    except Exception as error:
        print(json.dumps({
            "success": False,
            "error": str(error)
        }))
        raise


if __name__ == "__main__":
    main()
