type UploadVideoParams = {
    filePath: string;
    key: string;
    contentType: string;
};
export declare const uploadVideoToS3: ({ filePath, key, contentType }: UploadVideoParams) => Promise<string>;
export {};
//# sourceMappingURL=storageService.d.ts.map