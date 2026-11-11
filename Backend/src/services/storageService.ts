import { createReadStream } from "node:fs";
import { Upload } from "@aws-sdk/lib-storage";
import { s3Client, bucketName } from "../config/s3.js";

type UploadVideoParams = {
  filePath: string;
  key: string;
  contentType: string;
};

export const uploadVideoToS3 = async ({
  filePath,
  key,
  contentType
}: UploadVideoParams): Promise<string> => {
  const upload = new Upload({
    client: s3Client,
    params: {
      Bucket: bucketName,
      Key: key,
      Body: createReadStream(filePath),
      ContentType: contentType
    },
    partSize: 10 * 1024 * 1024,
    queueSize: 4
  });

  await upload.done();

  return key;
};
