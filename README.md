# ParseFlow AI 🚀
### Production-Ready Offline Document Intelligence System

ParseFlow AI is an enterprise-level offline AI system that processes business documents (PDF, Images, Excel, Word, Text) and converts them into structured JSON and Excel using a local LLM (Ollama Llama 3.1 8B).

---

## 🌟 Core Features

### 1. Hardware Adaptive System
At startup, the system automatically detects your hardware and adjusts its performance profile:
- **High Performance (GPU + 16GB+ RAM):** Parallel processing, large context, large chunks.
- **Medium Performance (CPU + 12GB+ RAM):** Moderate processing speed, medium chunks.
- **Low Performance (Weak Machine):** Sequential processing, optimized lightweight prompts, small chunks.

### 2. Smart Chunking Engine
Intelligent document splitting that preserves structure:
- Maintains **Tables, Paragraphs, and Headers**.
- Attaches metadata (chunk_id, type, sequence, context_link).
- Not a fixed-size split; uses structural heuristics.

### 3. AI Thinking Pipeline (3-Prompt System)
The system uses a sophisticated 3-step reasoning process:
1.  **ANALYSIS:** Identifies document type, detects structure, and suggests a schema.
2.  **PLANNING:** Defines the final schema, extraction rules, and normalization strategy.
3.  **EXECUTION:** Processes chunks independently (MAP) and merges them (REDUCE) with confidence scores per field.

### 4. Confidence & Validation
- Every extracted field includes a **Confidence Score (0-1)**.
- Fields with confidence **< 0.8** are flagged as `needs_review`.
- Produces structured JSON and production-ready Excel files.

---

## 📂 Project Structure

```text
ParseFlow AI/
├── app/                # Backend FastAPI application
│   ├── main.py         # Entry point & API routes
│   ├── pipeline.py     # AI extraction pipeline logic
│   ├── llm.py          # Ollama client & prompt management
│   ├── hardware.py     # Hardware detection & profiling
│   ├── chunking.py     # Smart document chunking
│   ├── ingestion.py    # Document parsing (PDF, Word, OCR)
│   ├── db.py           # SQLite database management
│   └── export.py       # Excel generation logic
├── data/               # Persistent storage
│   ├── parseflow.sqlite3 # Main database
│   └── exports/        # Generated Excel files
├── frontend/           # React + Vite frontend
│   ├── src/            # Frontend source code
│   └── dist/           # Production build
├── logs/               # Application logs
├── venv/               # Python virtual environment
├── requirements.txt    # Python dependencies
└── README.md           # Project documentation
```

---

## 🛠 Tech Stack

### Backend
- **Python 3.11**
- **FastAPI** (Async API Layer)
- **Ollama** (Llama 3.1 8B)
- **SQLite** (History & License storage)
- **Pandas** (Excel generation)
- **pdfplumber & python-docx** (Document parsing)
- **pytesseract** (OCR)
- **PyTorch** (Hardware detection)

### Frontend
- **React (Vite)**
- **Tailwind CSS** (Modern SaaS UI)
- **Lucide React** (Icons)
- **Axios** (API requests)

---

## 🚀 Installation & Setup

### Prerequisites
1.  **Python 3.11+**
2.  **Node.js & npm**
3.  **Ollama:** [Download Ollama](https://ollama.com/)
    - After installing, run: `ollama pull llama3.1:8b`
4.  **Tesseract OCR:** [Install Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) (Ensure it's in your system PATH)

### 1. Backend Setup
```bash
# Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the FastAPI server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

---

## 📡 API Endpoints

- `GET /health`: Check system status, hardware mode, and Ollama connection.
- `GET /history`: Retrieve processing history and previous extractions.
- `POST /process`: Upload and process documents (PDF, Images, etc.).
- `POST /license-check`: Validate and activate product licenses.
- `POST /save-edited-data`: Update extracted data after manual review.
- `POST /export-edited-data`: Generate an Excel file from edited results.

---

## 📖 Usage
1.  Open the frontend at `http://localhost:5173`.
2.  Check the **System Status** in the navbar to ensure Ollama is connected.
3.  Upload a document (PDF, Invoice image, Word, or Excel).
4.  Watch the **AI Thinking Pipeline** visualize the analysis, planning, and execution phases.
5.  Review the extracted data and download the results as an **Excel** file.
6.  View your processing history in the **History** tab.

---

## ⚠️ Troubleshooting

- **Ollama Connection Error:** Ensure Ollama is running in the background and `llama3.1:8b` is pulled.
- **Tesseract Not Found:** Verify Tesseract OCR is installed and added to your system environment variables.
- **Database Locked:** If the SQLite database is locked, ensure no other process is accessing `data/parseflow.sqlite3`.
- **Low Performance:** If extraction is slow, the system may have defaulted to "Low Performance" mode due to limited RAM/GPU.

---

## 📄 License
This project is licensed under the terms found in the `licenses.py` file.
