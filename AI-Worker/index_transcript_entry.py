from dotenv import load_dotenv
load_dotenv()

import json
import sys
from contextlib import redirect_stdout

from core.vector_store import build_vector_store_from_transcript


def main():
    try:
        job = json.load(sys.stdin)

        meeting_id = job["meetingId"]
        transcript_version = job.get("transcriptVersion", 1)
        transcript = job["transcript"]

        with redirect_stdout(sys.stderr):
            vector_store = build_vector_store_from_transcript(
                transcript=transcript,
                meeting_id=meeting_id,
                transcript_version=transcript_version
            )

            collection_name = vector_store._collection.name

        print(json.dumps({
            "success": True,
            "meetingId": meeting_id,
            "transcriptVersion": transcript_version,
            "vectorCollection": collection_name
        }))

    except Exception as error:
        print(json.dumps({
            "success": False,
            "error": str(error)
        }))
        raise


if __name__ == "__main__":
    main()