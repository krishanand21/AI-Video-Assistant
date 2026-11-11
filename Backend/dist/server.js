import "dotenv/config";
import express from "express";
import cors from "cors";
import connectDB from "./config/db.js";
import meetingRoutes from "./routes/meetingRoutes.js";
import { checkS3Connection } from "./config/s3.js";
const app = express();
app.use(cors());
app.use(express.json());
app.use("/api/meetings", meetingRoutes);
app.get("/", (req, res) => {
    res.send("AI Meeting Assistant Backend is running!");
});
app.get("/health", (req, res) => {
    res.json({
        success: true,
        message: "Server is healthy"
    });
});
const PORT = process.env.PORT || 5000;
const startServer = async () => {
    try {
        await connectDB();
        await checkS3Connection();
        app.listen(PORT, () => {
            console.log(`Server running on port ${PORT}`);
        });
    }
    catch (error) {
        console.error("Failed to start server:", error);
        process.exit(1);
    }
};
startServer();
//# sourceMappingURL=server.js.map