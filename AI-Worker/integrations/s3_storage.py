from pathlib import Path
import requests

DOWNLOAD_DIR = Path("storage/downloades")


def download_from_presigned_url(
    presigned_url: str,
    meeting_id: str,
    original_filename: str
) -> str:

    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # Preserve the original video extension, such as .mp4 or .mov
    extension = Path(original_filename).suffix or ".mp4"

    # Use meeting ID to give every meeting a separate filename
    output_path = DOWNLOAD_DIR / f"{meeting_id}{extension}"
    temp_path = DOWNLOAD_DIR / f"{meeting_id}.part"

    try:
        with requests.get(
            presigned_url,
            stream=True,
            timeout=(15, 300)
        ) as response:

            response.raise_for_status()

            with open(temp_path, "wb") as video_file:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        video_file.write(chunk)

        # Rename only after the download finishes successfully
        temp_path.replace(output_path)

        print(f"Video downloaded successfully: {output_path}")

        return str(output_path)

    except Exception:
        # Remove incomplete downloads if something goes wrong
        temp_path.unlink(missing_ok=True)
        raise