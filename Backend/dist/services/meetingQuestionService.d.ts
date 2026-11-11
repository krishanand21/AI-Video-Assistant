type QuestionJob = {
    meetingId: string;
    transcriptVersion: number;
    question: string;
};
type QuestionResult = {
    success: boolean;
    meetingId: string;
    question: string;
    answer: string;
    error?: string;
};
export declare const askPythonRAG: (job: QuestionJob) => Promise<QuestionResult>;
export {};
//# sourceMappingURL=meetingQuestionService.d.ts.map