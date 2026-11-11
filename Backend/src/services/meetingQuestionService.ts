import { spawn } from "node:child_process";
import path from "node:path";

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

export const askPythonRAG = (
  job: QuestionJob
): Promise<QuestionResult> => {
  return new Promise((resolve, reject) => {
    const workerDirectory = process.env.AI_WORKER_DIR;
    const pythonExecutable = process.env.PYTHON_EXECUTABLE;

    if (!workerDirectory || !pythonExecutable) {
      reject(new Error("AI worker environment variables are missing"));
      return;
    }

    const child = spawn(
      pythonExecutable,
      ["rag_query_entry.py"],
      {
        cwd: path.resolve(workerDirectory),
        stdio: ["pipe", "pipe", "pipe"],
        windowsHide: true,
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
      process.stderr.write(`[RAG Worker] ${chunk}`);
    });

    child.on("error", (error) => {
      reject(error);
    });

    child.on("close", (code) => {
      if (code !== 0) {
        reject(new Error(stderr || `RAG worker exited with code ${code}`));
        return;
      }

      try {
        const result = JSON.parse(stdout.trim()) as QuestionResult;

        if (!result.success) {
          reject(new Error(result.error || "RAG query failed"));
          return;
        }

        resolve(result);
      } catch {
        reject(new Error("Could not parse RAG worker response"));
      }
    });

    child.stdin.end(JSON.stringify(job));
  });
};