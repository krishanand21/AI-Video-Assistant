import { S3Client } from "@aws-sdk/client-s3";
declare const bucketName: string | undefined;
declare const s3Client: S3Client;
export declare const checkS3Connection: () => Promise<void>;
export { s3Client, bucketName };
//# sourceMappingURL=s3.d.ts.map