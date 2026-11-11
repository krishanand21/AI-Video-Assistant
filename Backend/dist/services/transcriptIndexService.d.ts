type IndexTranscriptJob = {
    meetingId: string;
    transcriptVersion: number;
    transcript: string;
};
type IndexTranscriptResult = {
    success: boolean;
    meetingId: string;
    transcriptVersion: number;
    vectorCollection: string;
    error?: string;
};
export declare const indexMeetingTranscript: (job: IndexTranscriptJob) => Promise<IndexTranscriptResult>;
export {};
//# sourceMappingURL=transcriptIndexService.d.ts.map