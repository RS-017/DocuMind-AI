# DocuMind AI 🧠📄

DocuMind AI is a full-stack, production-grade AI-powered PDF Chat Workspace using Retrieval-Augmented Generation (RAG). It enables users to upload PDF documents, extract text, split it into semantic chunks, generate embeddings using the Gemini Embedding API, persist vectors locally using a FAISS vector index, and chat with documents via a modern dark-theme user interface.

## 🚀 Key Features
- **PDF Extraction**: Extracts text dynamically from uploaded documents using `pypdf`.
- **Intelligent Chunking**: Employs LangChain's `RecursiveCharacterTextSplitter` to maintain context.
- **Gemini Embeddings**: Generates state-of-the-art vector representations for semantic search.
- **Local FAISS Index**: Uses `faiss-cpu` flat index logic for instant cosine similarity searches.
- **Gemini 1.5 Flash**: Builds factual RAG responses restricted only to the context.
- **Full Chat History**: Persists all questions and answers in PostgreSQL.
- **Premium UI**: Responsive grid workspace, upload drag-and-drop dropzone, typing indicators, and smooth micro-animations.

---

## 🛠️ Step-by-Step Installation

### Prerequisites
1. **Python 3.9 - 3.12** installed on your system.
2. **PostgreSQL Database** server installed and running.
3. **Google Gemini API Key** (Get one from [Google AI Studio](https://aistudio.google.com/)).

### 1. Database Configuration
Log in to your PostgreSQL database server and create a new database:
```sql
CREATE DATABASE documind_db;
```

### 2. Set Up Environment Variables
Create a file named `.env` in the root directory (parent of `backend/` and `frontend/`) and configure the database link and Gemini key:
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/documind_db
GEMINI_API_KEY=AIzaSy...your_gemini_api_key_here
```

### 3. Initialize Python Virtual Environment & Install Dependencies
From the project root (`documind-ai/`), execute the following commands in your shell:
```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate

# Install required dependencies
pip install -r backend/requirements.txt
```

### 4. Run the Server
With your virtual environment active, run the FastAPI application:
```powershell
uvicorn backend.main:app --reload
```
The server will automatically boot and initialize the database tables on startup.
- **Frontend App**: [http://localhost:8000](http://localhost:8000)
- **API Docs (Swagger UI)**: [http://localhost:8000/api/docs](http://localhost:8000/api/docs)

---

## 📬 API Specifications and Test Payloads

You can use **Postman**, **cURL**, or the interactive Swagger UI at `/api/docs` to test the API endpoints.

### 1. Upload PDF
- **Endpoint**: `POST /api/pdf/upload`
- **Body**: `multipart/form-data` with key `file` containing a PDF file.
- **Sample Response**:
```json
{
  "filename": "sample_handbook.pdf",
  "file_size": 245891,
  "page_count": null,
  "id": 1,
  "filepath": "d:\\DocuMind AI\\backend\\uploads\\doc_1_sample_handbook.pdf",
  "upload_date": "2026-05-21T16:15:30.291039",
  "is_processed": "pending"
}
```

### 2. Document Library Grid
- **Endpoint**: `GET /api/pdf/documents`
- **Sample Response**:
```json
{
  "total": 1,
  "documents": [
    {
      "filename": "sample_handbook.pdf",
      "file_size": 245891,
      "page_count": 8,
      "id": 1,
      "filepath": "d:\\DocuMind AI\\backend\\uploads\\doc_1_sample_handbook.pdf",
      "upload_date": "2026-05-21T16:15:30.291039",
      "is_processed": "done"
    }
  ]
}
```

### 3. Ask a Question (RAG Q&A)
- **Endpoint**: `POST /api/chat/ask`
- **Headers**: `Content-Type: application/json`
- **Request Body**:
```json
{
  "document_id": 1,
  "question": "What is the policy for annual vacation leave?"
}
```
- **Sample Response**:
```json
{
  "id": 1,
  "document_id": 1,
  "question": "What is the policy for annual vacation leave?",
  "answer": "According to the handbook, employees receive 15 days of paid annual vacation leave, which accrues monthly and must be requested at least two weeks in advance.",
  "timestamp": "2026-05-21T16:18:29.412080"
}
```

### 4. Fetch Q&A History
- **Endpoint**: `GET /api/chat/history/1`
- **Sample Response**:
```json
{
  "document_id": 1,
  "total": 1,
  "chats": [
    {
      "id": 1,
      "document_id": 1,
      "question": "What is the policy for annual vacation leave?",
      "answer": "According to the handbook, employees receive 15 days of paid annual vacation leave, which accrues monthly and must be requested at least two weeks in advance.",
      "timestamp": "2026-05-21T16:18:29.412080"
    }
  ]
}
```
