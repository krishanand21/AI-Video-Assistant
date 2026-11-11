
import json
import sys
from contextlib import redirect_stdout

from integrations.s3_storage import download_from_presigned_url
from main import run_pipeline


def main():
    try:
        # Receive the job details from the Express backend
        job = json.load(sys.stdin)

        meeting_id = job["meetingId"]
        download_url = job["downloadUrl"]
        original_filename = job["originalFileName"]
        language = job.get("language", "english")

        with redirect_stdout(sys.stderr):
            local_video_path = download_from_presigned_url(
                presigned_url=download_url,
                meeting_id=meeting_id,
                original_filename=original_filename
            )

            result = run_pipeline(
                source=local_video_path,
                language=language,
                build_rag=True,
                meeting_id=meeting_id,
                transcript_version=job.get("transcriptVersion", 1)
            )
        # Send only JSON-serializable results to Express
        output = {
            "success": True,
            "meetingId": meeting_id,
            "title": result["title"],
            "transcript": result["transcript"],
            "summary": result["summary"],
            "actionItems": result["action_items"],
            "keyDecisions": result["key_decisions"],
            "openQuestions": result["open_questions"],
            "vectorCollection": result["vector_collection"]
        }

        print(json.dumps(output))

    except Exception as error:
        print(
            json.dumps({
                "success": False,
                "error": str(error)
            })
        )
        raise


if __name__ == "__main__":
    main()
