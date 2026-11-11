import MeetingModel from "../models/Meeting.js";
import { createHash } from "node:crypto";
import { createReadStream } from "node:fs";
import { unlink } from "node:fs/promises";
import mongoose from "mongoose";
import { GetObjectCommand, DeleteObjectCommand, PutObjectCommand } from "@aws-sdk/client-s3";
import path from "node:path";
import { s3Client, bucketName } from "../config/s3.js";
import { uploadVideoToS3 } from "../services/storageService.js";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";
import { startAIWorker } from "../services/aiWorkerService.js";
import { askPythonRAG } from "../services/meetingQuestionService.js";
import { indexMeetingTranscript as indexMeetingTranscriptService } from "../services/transcriptIndexService.js";
export const createMeeting = async (req, res) => {
    try {
        const { title, originalFileName, videoKey, videoHash, language } = req.body;
        // Validate required fields
        if (!title || !originalFileName || !videoKey || !videoHash) {
            res.status(400).json({
                success: false,
                message: "Please provide all required meeting fields"
            });
            return;
        }
        // Create meeting in MongoDB
        const meeting = await MeetingModel.create({
            title,
            originalFileName,
            videoKey,
            videoHash,
            language: language || "english"
        });
        res.status(201).json({
            success: true,
            message: "Meeting created successfully",
            meeting
        });
    }
    catch (error) {
        console.error("Create meeting error:", error);
        res.status(500).json({
            success: false,
            message: "Failed to create meeting"
        });
    }
};
const calculateFileHash = async (filePath) => {
    const hash = createHash("sha256");
    const stream = createReadStream(filePath);
    for await (const chunk of stream) {
        hash.update(chunk);
    }
    return hash.digest("hex");
};
export const uploadMeetingVideo = async (req, res) => {
    const file = req.file;
    if (!file) {
        res.status(400).json({
            success: false,
            message: "Please upload a video file"
        });
        return;
    }
    let uploadedKey;
    try {
        const { title, language = "english" } = req.body;
        const videoHash = await calculateFileHash(file.path);
        // Check whether this exact file has already been uploaded
        const existingMeeting = await MeetingModel.findOne({ videoHash });
        if (existingMeeting) {
            res.status(200).json({
                success: true,
                duplicate: true,
                message: "This video has already been uploaded",
                meeting: existingMeeting
            });
            return;
        }
        const meetingId = new mongoose.Types.ObjectId();
        const extension = path.extname(file.originalname) || ".mp4";
        const videoKey = `meetings/${meetingId.toString()}/original${extension}`;
        uploadedKey = await uploadVideoToS3({
            filePath: file.path,
            key: videoKey,
            contentType: file.mimetype
        });
        const meeting = await MeetingModel.create({
            _id: meetingId,
            title: title?.trim() || file.originalname,
            originalFileName: file.originalname,
            videoKey: uploadedKey,
            videoHash,
            language
        });
        res.status(201).json({
            success: true,
            message: "Video uploaded and meeting created successfully",
            meeting
        });
    }
    catch (error) {
        console.error("Video upload error:", error);
        // Remove the S3 object if MongoDB creation failed
        if (uploadedKey) {
            try {
                await s3Client.send(new DeleteObjectCommand({
                    Bucket: bucketName,
                    Key: uploadedKey
                }));
            }
            catch (cleanupError) {
                console.error("S3 cleanup failed:", cleanupError);
            }
        }
        res.status(500).json({
            success: false,
            message: "Failed to upload meeting video"
        });
    }
    finally {
        try {
            await unlink(file.path);
        }
        catch (cleanupError) {
            console.error("Temporary file cleanup failed:", cleanupError);
        }
    }
};
export const getMeetingDownloadUrl = async (req, res) => {
    try {
        const meetingId = req.params["meetingId"];
        if (typeof meetingId !== "string" ||
            !mongoose.Types.ObjectId.isValid(meetingId)) {
            res.status(400).json({
                success: false,
                message: "Invalid meeting ID",
            });
            return;
        }
        // Find the meeting in MongoDB
        const meeting = await MeetingModel.findById(meetingId);
        if (!meeting) {
            res.status(404).json({
                success: false,
                message: "Meeting not found",
            });
            return;
        }
        // Generate a temporary URL to download the S3 object
        const command = new GetObjectCommand({
            Bucket: bucketName,
            Key: meeting.videoKey,
        });
        const downloadUrl = await getSignedUrl(s3Client, command, {
            expiresIn: 15 * 60, // 15 minutes
        });
        res.status(200).json({
            success: true,
            meetingId: meeting._id,
            downloadUrl,
            originalFileName: meeting.originalFileName,
            language: meeting.language,
        });
    }
    catch (error) {
        console.error("Download URL generation error:", error);
        res.status(500).json({
            success: false,
            message: "Failed to generate download URL",
        });
    }
};
export const processMeeting = async (req, res) => {
    try {
        const meetingId = req.params["meetingId"];
        if (typeof meetingId !== "string" ||
            !mongoose.Types.ObjectId.isValid(meetingId)) {
            res.status(400).json({
                success: false,
                message: "Invalid meeting ID",
            });
            return;
        }
        const meeting = await MeetingModel.findById(meetingId);
        if (!meeting) {
            res.status(404).json({
                success: false,
                message: "Meeting not found",
            });
            return;
        }
        if (meeting.status === "processing") {
            res.status(409).json({
                success: false,
                message: "This meeting is already being processed",
            });
            return;
        }
        if (meeting.status === "completed") {
            res.status(200).json({
                success: true,
                message: "Meeting has already been processed",
                meeting,
            });
            return;
        }
        const downloadUrl = await getSignedUrl(s3Client, new GetObjectCommand({
            Bucket: bucketName,
            Key: meeting.videoKey,
        }), { expiresIn: 15 * 60 });
        await MeetingModel.findByIdAndUpdate(meetingId, {
            status: "processing",
            errorMessage: "",
        });
        startAIWorker({
            meetingId,
            downloadUrl,
            originalFileName: meeting.originalFileName,
            language: meeting.language,
            transcriptVersion: meeting.transcriptVersion,
        }, {
            onSuccess: async (result) => {
                try {
                    const transcriptKey = `meetings/${meetingId}/transcripts/v${meeting.transcriptVersion}.json`;
                    // Store the full transcript in S3, not in MongoDB.
                    await s3Client.send(new PutObjectCommand({
                        Bucket: bucketName,
                        Key: transcriptKey,
                        Body: JSON.stringify({
                            meetingId,
                            transcriptVersion: meeting.transcriptVersion,
                            transcript: result.transcript,
                        }),
                        ContentType: "application/json",
                    }));
                    await MeetingModel.findByIdAndUpdate(meetingId, {
                        title: result.title,
                        transcriptKey,
                        summary: result.summary,
                        actionItems: result.actionItems,
                        keyDecisions: result.keyDecisions,
                        openQuestions: result.openQuestions,
                        vectorCollection: result.vectorCollection,
                        status: "completed",
                        errorMessage: "",
                    });
                    console.log(`Meeting ${meetingId} processed successfully`);
                }
                catch (error) {
                    console.error("Saving AI results failed:", error);
                    await MeetingModel.findByIdAndUpdate(meetingId, {
                        status: "failed",
                        errorMessage: "Failed to save AI processing results",
                    });
                }
            },
            onFailure: async (error) => {
                console.error(`Meeting ${meetingId} worker failed:`, error);
                await MeetingModel.findByIdAndUpdate(meetingId, {
                    status: "failed",
                    errorMessage: error.slice(0, 1000),
                });
            },
        });
        res.status(202).json({
            success: true,
            message: "Meeting processing started",
            meetingId,
            status: "processing",
        });
    }
    catch (error) {
        console.error("Process meeting error:", error);
        res.status(500).json({
            success: false,
            message: "Failed to start meeting processing",
        });
    }
};
export const askMeetingQuestion = async (req, res) => {
    try {
        const meetingId = req.params["meetingId"];
        const { question } = req.body;
        if (typeof meetingId !== "string" ||
            !mongoose.Types.ObjectId.isValid(meetingId)) {
            res.status(400).json({
                success: false,
                message: "Invalid meeting ID",
            });
            return;
        }
        if (typeof question !== "string" || !question.trim()) {
            res.status(400).json({
                success: false,
                message: "Please provide a question",
            });
            return;
        }
        const meeting = await MeetingModel.findById(meetingId);
        if (!meeting) {
            res.status(404).json({
                success: false,
                message: "Meeting not found",
            });
            return;
        }
        if (meeting.status !== "completed" || !meeting.vectorCollection) {
            res.status(409).json({
                success: false,
                message: "Meeting has not been indexed for RAG yet",
            });
            return;
        }
        const result = await askPythonRAG({
            meetingId,
            transcriptVersion: meeting.transcriptVersion,
            question: question.trim(),
        });
        res.status(200).json({
            success: true,
            meetingId,
            question: result.question,
            answer: result.answer,
        });
    }
    catch (error) {
        console.error("Meeting question error:", error);
        res.status(500).json({
            success: false,
            message: "Failed to answer meeting question",
        });
    }
};
export const indexMeetingTranscript = async (req, res) => {
    try {
        const meetingId = req.params["meetingId"];
        // Validate meeting ID.
        if (typeof meetingId !== "string" ||
            !mongoose.Types.ObjectId.isValid(meetingId)) {
            res.status(400).json({
                success: false,
                message: "Invalid meeting ID"
            });
            return;
        }
        // Find meeting in MongoDB.
        const meeting = await MeetingModel.findById(meetingId);
        if (!meeting) {
            res.status(404).json({
                success: false,
                message: "Meeting not found"
            });
            return;
        }
        if (!meeting.transcriptKey) {
            res.status(409).json({
                success: false,
                message: "Transcript is not available in S3"
            });
            return;
        }
        // Retrieve the saved transcript JSON from S3.
        const s3Response = await s3Client.send(new GetObjectCommand({
            Bucket: bucketName,
            Key: meeting.transcriptKey
        }));
        if (!s3Response.Body) {
            res.status(404).json({
                success: false,
                message: "Transcript file is empty or missing in S3"
            });
            return;
        }
        const transcriptJson = await s3Response.Body.transformToString();
        const transcriptData = JSON.parse(transcriptJson);
        if (typeof transcriptData.transcript !== "string" ||
            !transcriptData.transcript.trim()) {
            res.status(422).json({
                success: false,
                message: "Saved transcript contains no text"
            });
            return;
        }
        // Ask Python to create the ChromaDB index.
        const result = await indexMeetingTranscriptService({
            meetingId,
            transcriptVersion: meeting.transcriptVersion,
            transcript: transcriptData.transcript
        });
        // Save the collection name in MongoDB.
        await MeetingModel.findByIdAndUpdate(meetingId, {
            vectorCollection: result.vectorCollection
        });
        res.status(200).json({
            success: true,
            message: "Meeting transcript indexed successfully",
            meetingId,
            vectorCollection: result.vectorCollection,
            transcriptVersion: meeting.transcriptVersion
        });
    }
    catch (error) {
        console.error("Meeting indexing failed:", error);
        res.status(500).json({
            success: false,
            message: "Failed to index meeting transcript",
            error: error instanceof Error ? error.message : "Unknown error"
        });
    }
};
//# sourceMappingURL=meetingController.js.map