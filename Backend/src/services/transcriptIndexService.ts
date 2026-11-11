import { spawn } from "node:child_process";
import path from "node:path";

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

export const indexMeetingTranscript = (
  job: IndexTranscriptJob
): Promise<IndexTranscriptResult> => {
  return new Promise((resolve, reject) => {
    const workerDirectory = process.env.AI_WORKER_DIR;
    const pythonExecutable = process.env.PYTHON_EXECUTABLE;

    if (!workerDirectory || !pythonExecutable) {
      reject(new Error("AI worker environment variables are missing"));
      return;
    }

    const child = spawn(
      pythonExecutable,
      ["index_transcript_entry.py"],
      {
        cwd: path.resolve(workerDirectory),
        stdio: ["pipe", "pipe", "pipe"],
        windowsHide: true
      }
    );

    let stdout = "";
    let stderr = "";

    child.stdout.setEncoding("utf8");
    child.stderr.setEncoding("utf8");

    child.stdout.on("data", (chunk: string) => {
      stdout += chunk;
    });

    child.stderr.on("data", (chunk: string) => {
      stderr += chunk;
      process.stderr.write(`[Index Worker] ${chunk}`);
    });

    child.on("error", reject);

    child.on("close", (code) => {
      if (code !== 0) {
        reject(
          new Error(stderr || `Index worker exited with code ${code}`)
        );
        return;
      }

      try {
        const result = JSON.parse(stdout.trim()) as IndexTranscriptResult;

        if (!result.success) {
          reject(new Error(result.error || "Transcript indexing failed"));
          return;
        }

        resolve(result);
      } catch {
        reject(new Error("Could not parse index worker response"));
      }
    });

    child.stdin.end(JSON.stringify(job));
  });
};