import { spawn } from "node:child_process";
import path from "node:path";
export const askPythonRAG = (job) => {
    return new Promise((resolve, reject) => {
        const workerDirectory = process.env.AI_WORKER_DIR;
        const pythonExecutable = process.env.PYTHON_EXECUTABLE;
        if (!workerDirectory || !pythonExecutable) {
            reject(new Error("AI worker environment variables are missing"));
            return;
        }
        const child = spawn(pythonExecutable, ["rag_query_entry.py"], {
            cwd: path.resolve(workerDirectory),
            stdio: ["pipe", "pipe", "pipe"],
            windowsHide: true,
        });
        let stdout = "";
        let stderr = "";
        child.stdout.setEncoding("utf8");
        child.stderr.setEncoding("utf8");
        child.stdout.on("data", (chunk) => {
            stdout += chunk;
        });
        child.stderr.on("data", (chunk) => {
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
                const result = JSON.parse(stdout.trim());
                if (!result.success) {
                    reject(new Error(result.error || "RAG query failed"));
                    return;
                }
                resolve(result);
            }
            catch {
                reject(new Error("Could not parse RAG worker response"));
            }
        });
        child.stdin.end(JSON.stringify(job));
    });
};
//# sourceMappingURL=meetingQuestionService.js.map