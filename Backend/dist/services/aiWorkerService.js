//how Node.js runs your Python AI code and gets the result back
import { spawn } from "node:child_process";
import path from "node:path";
export const startAIWorker = (job, callbacks) => {
    const workerDirectory = process.env.AI_WORKER_DIR;
    const pythonExecutable = process.env.PYTHON_EXECUTABLE;
    if (!workerDirectory || !pythonExecutable) {
        throw new Error("AI worker environment variables are missing");
    }
    const child = spawn(pythonExecutable, ["worker_entry.py"], {
        cwd: path.resolve(workerDirectory),
        stdio: ["pipe", "pipe", "pipe"],
        windowsHide: true,
    });
    let stdout = "";
    let stderr = "";
    let finished = false;
    child.stdout.setEncoding("utf8");
    child.stderr.setEncoding("utf8");
    child.stdout.on("data", (chunk) => {
        stdout += chunk;
    });
    child.stderr.on("data", (chunk) => {
        stderr += chunk;
        process.stderr.write(`[AI Worker] ${chunk}`);
    });
    const fail = async (message) => {
        if (finished)
            return;
        finished = true;
        await callbacks.onFailure(message);
    };
    child.on("error", (error) => {
        void fail(error.message);
    });
    child.on("close", (code) => {
        void (async () => {
            if (finished)
                return;
            if (code !== 0) {
                await fail(stderr || `Python worker exited with code ${code}`);
                return;
            }
            try {
                const result = JSON.parse(stdout.trim());
                if (!result.success) {
                    await fail("Python worker reported an unsuccessful result");
                    return;
                }
                finished = true;
                await callbacks.onSuccess(result);
            }
            catch (error) {
                await fail(error instanceof Error
                    ? error.message
                    : "Could not parse Python worker output");
            }
        })();
    });
    // Send job information to Python through stdin.
    // The temporary S3 URL is not exposed as a command-line argument.
    child.stdin.end(JSON.stringify(job));
};
//# sourceMappingURL=aiWorkerService.js.map