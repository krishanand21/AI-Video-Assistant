import mongoose, { Schema, type InferSchemaType } from "mongoose";
declare const meetingSchema: Schema<any, mongoose.Model<any, any, any, any, any, any, any>, {}, {}, {}, {}, {
    timestamps: true;
}, {
    title: string;
    originalFileName: string;
    videoKey: string;
    transcriptKey?: string | null;
    videoHash: string;
    durationSeconds: number;
    language: string;
    summary: string;
    actionItems: string;
    keyDecisions: string;
    openQuestions: string;
    status: "completed" | "failed" | "processing" | "uploaded";
    errorMessage: string;
    vectorCollection?: string | null;
    transcriptVersion: number;
    ownerId?: mongoose.Types.ObjectId | null;
} & mongoose.DefaultTimestampProps, mongoose.Document<unknown, {}, {
    title: string;
    originalFileName: string;
    videoKey: string;
    transcriptKey?: string | null;
    videoHash: string;
    durationSeconds: number;
    language: string;
    summary: string;
    actionItems: string;
    keyDecisions: string;
    openQuestions: string;
    status: "completed" | "failed" | "processing" | "uploaded";
    errorMessage: string;
    vectorCollection?: string | null;
    transcriptVersion: number;
    ownerId?: mongoose.Types.ObjectId | null;
} & mongoose.DefaultTimestampProps, {
    id: string;
}, Omit<mongoose.DefaultSchemaOptions, "timestamps"> & {
    timestamps: true;
}> & Omit<{
    title: string;
    originalFileName: string;
    videoKey: string;
    transcriptKey?: string | null;
    videoHash: string;
    durationSeconds: number;
    language: string;
    summary: string;
    actionItems: string;
    keyDecisions: string;
    openQuestions: string;
    status: "completed" | "failed" | "processing" | "uploaded";
    errorMessage: string;
    vectorCollection?: string | null;
    transcriptVersion: number;
    ownerId?: mongoose.Types.ObjectId | null;
} & mongoose.DefaultTimestampProps & {
    _id: mongoose.Types.ObjectId;
} & {
    __v: number;
}, "id"> & mongoose.HydratedDocumentOverrides<{
    id: string;
}>, unknown, {
    createdAt: NativeDate;
    updatedAt: NativeDate;
    title: string;
    originalFileName: string;
    videoKey: string;
    transcriptKey?: string | null;
    videoHash: string;
    durationSeconds: number;
    language: string;
    summary: string;
    actionItems: string;
    keyDecisions: string;
    openQuestions: string;
    status: "completed" | "failed" | "processing" | "uploaded";
    errorMessage: string;
    vectorCollection?: string | null;
    transcriptVersion: number;
    ownerId?: mongoose.Types.ObjectId | null;
} & {
    _id: mongoose.Types.ObjectId;
} & {
    __v: number;
}>;
export type Meeting = InferSchemaType<typeof meetingSchema>;
declare const MeetingModel: mongoose.Model<Meeting>;
export default MeetingModel;
//# sourceMappingURL=Meeting.d.ts.map