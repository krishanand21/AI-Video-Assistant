type WorkerJob = {
    meetingId: string;
    downloadUrl: string;
    originalFileName: string;
    language: string;
    transcriptVersion: number;
};
type WorkerResult = {
    success: boolean;
    meetingId: string;
    title: string;
    transcript: string;
    summary: string;
    actionItems: string;
    keyDecisions: string;
    openQuestions: string;
    vectorCollection: string;
};
type WorkerCallbacks = {
    onSuccess: (result: WorkerResult) => Promise<void>;
    onFailure: (error: string) => Promise<void>;
};
export declare const startAIWorker: (job: WorkerJob, callbacks: WorkerCallbacks) => void;
export {};
//# sourceMappingURL=aiWorkerService.d.ts.map