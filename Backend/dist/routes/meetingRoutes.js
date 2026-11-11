import { Router } from "express";
import { createMeeting, uploadMeetingVideo, getMeetingDownloadUrl, processMeeting, askMeetingQuestion, indexMeetingTranscript, } from "../controllers/meetingController.js";
import upload from "../middleware/uploadMiddleware.js";
const router = Router();
router.post("/", createMeeting);
router.post("/upload", upload.single("video"), uploadMeetingVideo);
router.get("/:meetingId/download-url", getMeetingDownloadUrl);
router.post("/:meetingId/process", processMeeting);
router.post("/:meetingId/questions", askMeetingQuestion);
router.post("/:meetingId/index", indexMeetingTranscript);
export default router;
//# sourceMappingURL=meetingRoutes.js.map