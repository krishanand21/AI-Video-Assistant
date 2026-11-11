import mongoose, { Schema, type InferSchemaType } from "mongoose";

const meetingSchema = new Schema(
  {
    // Meeting information
    title: {
      type: String,
      required: true,
      trim: true
    },

    originalFileName: {
      type: String,
      required: true
    },

    // File storage information
    videoKey: {
      type: String,
      required: true
    },

    transcriptKey: {
      type: String
    },

    videoHash: {
      type: String,
      required: true,
      index: true
    },

    // Meeting details
    durationSeconds: {
      type: Number,
      default: 0
    },

    language: {
      type: String,
      default: "english"
    },

    // AI-generated results
    summary: {
      type: String,
      default: ""
    },

    actionItems: {
      type: String,
      default: ""
    },

    keyDecisions: {
      type: String,
      default: ""
    },

    openQuestions: {
      type: String,
      default: ""
    },

    // Processing information
    status: {
      type: String,
      enum: [
        "uploaded",
        "processing",
        "completed",
        "failed"
      ],
      default: "uploaded"
    },

    errorMessage: {
      type: String,
      default: ""
    },

    // ChromaDB information
    vectorCollection: {
      type: String
    },

    transcriptVersion: {
      type: Number,
      default: 1
    },

    // Ownership (we'll connect this to authentication later)
    ownerId: {
      type: Schema.Types.ObjectId,
      ref: "User"
    }
  },
  {
    timestamps: true
  }
);

// Export the TypeScript type inferred from our schema
export type Meeting = InferSchemaType<typeof meetingSchema>;

// Reuse an existing model if already registered
const MeetingModel: mongoose.Model<Meeting> =
  mongoose.models.Meeting
    ? (mongoose.models.Meeting as mongoose.Model<Meeting>)
    : mongoose.model<Meeting>("Meeting", meetingSchema);

export default MeetingModel;

