import mongoose from "mongoose";
const connectDB = async () => {
    try {
        const mongoURI = process.env.MONGO_URI;
        if (!mongoURI) {
            throw new Error("MONGO_URI is missing from environment variables");
        }
        const connection = await mongoose.connect(mongoURI);
        console.log(`MongoDB connected: ${connection.connection.host}`);
    }
    catch (error) {
        console.error("MongoDB connection failed:", error);
        throw error;
    }
};
export default connectDB;
//# sourceMappingURL=db.js.map