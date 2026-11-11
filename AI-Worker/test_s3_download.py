
from integrations.s3_storage import download_from_presigned_url

presigned_url = input("Paste the temporary S3 download URL: ").strip()
meeting_id = input("Enter meeting ID: ").strip()
original_filename = input("Enter original filename: ").strip()

try:
    local_path = download_from_presigned_url(
        presigned_url=presigned_url,
        meeting_id=meeting_id,
        original_filename=original_filename
    )

    print("\nDownload test successful!")
    print("Local file:", local_path)

except Exception as error:
    print("\nDownload failed:", error)
