import { S3Client, HeadBucketCommand } from "@aws-sdk/client-s3";
const region = process.env.AWS_REGION;
const bucketName = process.env.AWS_S3_BUCKET;
if (!region) {
    throw new Error("AWS_REGION is missing from .env");
}
if (!bucketName) {
    throw new Error("AWS_S3_BUCKET is missing from .env");
}
const s3Client = new S3Client({
    region,
    credentials: {
        accessKeyId: process.env.AWS_ACCESS_KEY_ID,
        secretAccessKey: process.env.AWS_SECRET_ACCESS_KEY
    }
});
export const checkS3Connection = async () => {
    try {
        await s3Client.send(new HeadBucketCommand({
            Bucket: bucketName
        }));
        console.log(`Successfully connected to S3 bucket: ${bucketName}`);
    }
    catch (error) {
        console.error("S3 connection failed:", error);
        throw error;
    }
};
export { s3Client, bucketName };
//# sourceMappingURL=s3.js.map