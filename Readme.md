# 🎙️ AI Video Assistant 

## 📌 Project Overview
The **AI Video Assistant** is an end-to-end intelligent pipeline designed to extract, transcribe, analyze, and query information from long YouTube videos or local audio files. 

Instead of manually watching a 2-hour meeting or podcast, this system automatically:
1. Downloads and formats the audio.
2. Transcribes the speech to text (supporting both English via Whisper and Hinglish via Sarvam AI).
3. Analyzes the text to extract Action Items, Key Decisions, and Open Questions.
4. Stores the transcript in a Vector Database (ChromaDB) to power a strictly contextual Q&A chatbot (RAG).

---

## 🏗️ System Architecture & Data Flow

Here is how data moves through the system from start to finish:

**Input (URL/File) ➡️ Audio Processing ➡️ Transcription ➡️ NLP Analysis ➡️ Vector Storage ➡️ RAG Q&A**

1. **Input:** The user provides a YouTube URL or a local file path.
2. **Audio Processing:** The system downloads the best audio, converts it to Mono 16kHz WAV, and chunks it into 10-minute segments to prevent memory crashes.
3. **Transcription (The Router):** 
   - If the language is *English*, the chunks go to the local **OpenAI Whisper** model.
   - If the language is *Hinglish*, chunks are further sliced into 25-second pieces and sent to **Sarvam AI** for cloud-based translation and transcription.
4. **Meeting Analysis:** LangChain and GPT-4o-mini read the full transcript and generate clean summaries (To-Do lists, Decisions).
5. **Memory (Vector DB):** The transcript is split into 500-character blocks, converted into numbers (embeddings), and saved in ChromaDB.
6. **Chat (RAG):** When you ask a question, the system searches ChromaDB for the top 4 most relevant text blocks, feeds them to GPT-4o-mini, and gives you a precise, hallucination-free answer.

---

## 📂 File-by-File Breakdown

### 1. `audio_processor.py` (The Audio Engine)
**What it does:** Handles all audio acquisition and formatting.
**Why we did it:** Raw video files are too heavy, and AI models require specific audio formats (WAV, Mono, 16kHz) to function accurately. Furthermore, processing a 2-hour audio file all at once will crash your computer's RAM.
* **`process_input(source)`:** The traffic cop. It detects if the input is a YouTube link or a local file.
* **`download_youtube_audio(url)`:** Uses `yt-dlp` and `FFmpeg` to extract only the highest quality audio from a YouTube video and save it as a WAV file.
* **`convert_to_wav(input_path)`:** Takes local files and standardizes them to Mono 16kHz using `pydub`.
* **`chunk_audio(wav_path)`:** Slices the large audio file into manageable 10-minute chunks.

### 2. `transcriber.py` (The Speech-to-Text Engine)
**What it does:** Converts the audio chunks into a written English transcript.
**Why we did it:** We needed a flexible system that could handle offline English processing (to save API costs) and complex Hinglish processing (using specialized cloud APIs).
* **`load_model()`:** Implements a "Singleton" pattern to ensure the heavy Whisper model is only loaded into memory once, saving significant time.
* **`transcribe_chunk_whisper()`:** Processes English audio locally using OpenAI's Whisper.
* **`transcribe_chunk_sarvam()` & `_send_to_sarvam()`:** Sarvam AI API rejects files longer than 30 seconds. This function takes a 10-minute chunk, cuts it into 25-second micro-pieces, uploads them to the cloud, stitches the resulting text back together, and safely deletes the temporary files.
* **`transcribe_all()`:** Loops through all chunks, routes them to the correct AI engine based on language, and returns one massive string of the final transcript.

### 3. `analyzer.py` (The Brain / Summarizer)
**What it does:** Uses LangChain and GPT-4o-mini to extract structured data from the transcript.
**Why we did it:** We separated extraction into three distinct functions rather than asking for everything in one giant prompt. LLMs are highly accurate when given narrow, specific tasks, but hallucinate when given too many instructions at once.
* **`build_chain(system_prompt)`:** A reusable LangChain pipeline factory. It keeps our code DRY (Don't Repeat Yourself).
* **`extract_action_items()`:** Pulls out tasks, owners, and deadlines.
* **`extract_key_decisions()`:** Isolates the final conclusions made in the meeting.
* **`extract_questions()`:** Finds topics that require follow-up.

### 4. `vector_store.py` (The Memory / Database)
**What it does:** Chunks the transcript text and stores it in a searchable Vector Database.
**Why we did it:** You cannot pass a 30,000-word transcript into an LLM every time you ask a single question (it would be too slow and expensive). We need a database that understands the *meaning* of your questions.
* **`get_embeddings()`:** Uses `HuggingFaceEmbeddings` (all-MiniLM-L6-v2) to convert human words into mathematical vectors.
* **`build_vector_store()`:** Splits the long transcript into 500-character chunks (with 50 characters of overlap so sentences don't lose context), and saves them permanently in a local ChromaDB folder.
* **`load_vector_store()` & `get_retriever()`:** Loads the previously saved database and sets up a search engine that returns the top 4 (`k=4`) most relevant chunks for any given question.

### 5. `rag_pipeline.py` (The Chat Interface)
**What it does:** Connects the Vector DB to GPT-4o-mini to answer your specific questions.
**Why we did it:** This uses RAG (Retrieval-Augmented Generation). By forcing the AI to read *only* the 4 relevant chunks from the database before answering, we completely eliminate "AI hallucinations" (making things up).
* **`build_rag_chain()` / `load_rag_chain()`:** Sets up the LangChain Expression Language (LCEL) pipeline. It takes your question, grabs context from ChromaDB, formats it using `format_docs`, and applies a strict system prompt ("Answer the user's question based ONLY on the meeting transcript context...").
* **`ask_question(rag_chain, question)`:** The final execution function where you input your query and receive a precise, context-aware answer.

### 6. `test.py` (The Entry Point)
**What it does:** The orchestrator script that imports functions from all the files above and runs them in sequence. 
**Workflow here:** Input URL ➡️ Get Chunks ➡️ Transcribe ➡️ Build DB ➡️ Ask Questions.

---

## 🚀 Key Design Decisions Explained

1. **Why Chunk Audio?** Audio processing is highly RAM-intensive. Slicing files into 10-minute blocks guarantees the app will run smoothly on standard laptops without crashing.
2. **Why 25-Second Micro-Chunks for Sarvam?** The cloud API has a strict 30-second limit. We chose 25 seconds to leave a 5-second safety buffer so API requests never fail.
3. **Why LangChain LCEL?** `RunnablePassthrough` and `StrOutputParser` allow us to build modular pipelines. We can swap out prompts or models instantly without rewriting the core logic.
4. **Why ChromaDB locally?** We store the vectors locally in the `vector_db` folder so that if you want to query a meeting transcript 3 days later, you don't have to re-transcribe or re-embed the video. You just load the DB instantly.