import multer from "multer";
import path from "node:path";
import { mkdirSync } from "node:fs";
import { randomUUID } from "node:crypto";
const uploadDirectory = path.resolve("tmp/uploads");
mkdirSync(uploadDirectory, { recursive: true });
const storage = multer.diskStorage({
    destination: (_req, _file, callback) => {
        callback(null, uploadDirectory);
    },
    filename: (_req, file, callback) => {
        const extension = path.extname(file.originalname);
        callback(null, `${randomUUID()}${extension}`);
    }
});
const fileFilter = (_req, file, callback) => {
    if (!file.mimetype.startsWith("video/")) {
        callback(new Error("Only video files are allowed"));
        return;
    }
    callback(null, true);
};
const upload = multer({
    storage,
    fileFilter,
    limits: {
        fileSize: 2 * 1024 * 1024 * 1024
    }
});
export default upload;
//# sourceMappingURL=uploadMiddleware.js.map