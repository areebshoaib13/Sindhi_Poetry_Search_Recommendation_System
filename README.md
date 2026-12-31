# Sindhi Poetry Search and Recommendation System (Shah Jo Risalo)

A full-stack university Data Structures project built with **Python**, **Jupyter Notebook**, **FastAPI**, and **React (Vite)** for analyzing, searching, and recommending classical Sindhi poetry from *Shah Jo Risalo*.

## Dataset Source

- **Dataset:** Shah Jo Risalo Labeled Dataset (`Sindhi_Poetry_Dataset.csv`)
- **Hugging Face URL:** https://huggingface.co/datasets/ambile-official/Shah_Jo_Risalo_labeld
- **Shape:** 43,858 rows × 8 columns (`melody`, `peotry_type`, `chapter`, `chapter_verse`, `poetry_text`, `explanation`, `compiler`, `keywords`)
  - *Note:* The poetry category column is spelled `peotry_type` in the original CSV (`بيت` = 41,298; `وائي` = 2,559; `1` missing row).

## Project Structure

```text
Sindhi_Poetry_Project/
├── Sindhi_Poetry_Dataset.csv              # Original dataset (43,858 rows, preserved)
├── Sindhi_Poetry_Analysis.ipynb           # Jupyter Notebook: EDA, TF-IDF, SMOTE & plots
├── Figure_1_Before_SMOTE.png              # Category distribution bar chart before SMOTE
├── Figure_2_After_SMOTE.png               # Training category distribution bar chart after SMOTE
├── Sindhi_Poetry_Project_Report.docx      # Complete university project report
├── README.md                              # Setup and execution guide
├── backend/
│   ├── main.py                            # FastAPI application & REST API endpoints
│   ├── poetry_engine.py                   # Manual Binary Search, keyword search & TF-IDF recommender
│   ├── demo_part2.py                      # Standalone CLI demo of Binary Search & recommendations
│   ├── test_poetry_system.py              # Pytest suite (dataset, Binary Search, recommender, API)
│   └── requirements.txt                   # Backend Python dependencies
└── frontend/
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── vite.config.js
    └── src/
        ├── App.jsx                        # Home, Search, Details & Recommendations UI
        ├── api.js                         # FastAPI HTTP client
        ├── index.css                      # Ajrak-inspired theme & RTL Sindhi styles
        └── main.jsx
```

## Key Features

1. **Jupyter Notebook Data Analysis (`Sindhi_Poetry_Analysis.ipynb`)**
   - Inspects schema, sample records, missing values, and 6 duplicate rows.
   - Identifies severe class imbalance (`بيت`: 94.17% vs. `وائي`: 5.83%; ratio 16.14:1).
   - Vectorizes Sindhi poetry text using `TfidfVectorizer(max_features=5000)`, applies an 80/20 stratified split (`35,085` train / `8,772` test), and applies SMOTE only to numeric training features (`66,076` balanced training samples).
2. **Manual Binary Search (`backend/poetry_engine.py`)**
   - Implements `manual_binary_search_left`, `manual_binary_search_right`, and `manual_binary_search_all` without using `bisect` or built-in binary search helpers.
   - Searches sorted poetry records by category (`peotry_type`) and melody (`melody`), returning all matching records in a contiguous slice and handling unsuccessful lookups cleanly.
3. **Sindhi Keyword Search & TF-IDF Recommendations**
   - Normalizes Arabic/Sindhi character variants and diacritics for resilient keyword search.
   - Recommends related verses using TF-IDF cosine similarity combined with shared Sur (`melody`), category (`poetry_type`), and chapter metadata while excluding the selected verse itself.
4. **FastAPI Backend & React (Vite) Frontend**
   - Endpoints: `/api/health`, `/api/statistics`, `/api/categories`, `/api/poetry`, `/api/poetry/{id}`, `/api/search`, `/api/recommendations/{id}`.
   - Ajrak-inspired responsive interface supporting RTL Sindhi script (`Noto Naskh Arabic`), pagination, error/loading states, and recommendation explanations.

## Installation & Execution Instructions (Windows PowerShell)

### 1. Backend Setup (FastAPI)

> If your default `python` does not have the required packages, use your Python environment (e.g., Anaconda Python) or create a virtual environment and install `backend\requirements.txt`.

```powershell
cd "C:\Users\areeb\Documents\Sindhi_Poetry_Project\backend"
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

If using Anaconda on Windows:

```powershell
cd "C:\Users\areeb\Documents\Sindhi_Poetry_Project\backend"
& "$env:USERPROFILE\anaconda3\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Verify backend health in a browser or PowerShell: `http://127.0.0.1:8000/api/health`

### 2. Frontend Setup (React + Vite)

Open a second PowerShell terminal:

```powershell
cd "C:\Users\areeb\Documents\Sindhi_Poetry_Project\frontend"
npm install
npm run dev
```

Open the application in your browser at: `http://127.0.0.1:5173/`

### 3. Running Tests & CLI Demo

```powershell
cd "C:\Users\areeb\Documents\Sindhi_Poetry_Project\backend"
pytest test_poetry_system.py -v
python demo_part2.py
```

*(With Anaconda Python, replace `pytest`/`python` with `& "$env:USERPROFILE\anaconda3\python.exe" -m pytest` and `& "$env:USERPROFILE\anaconda3\python.exe"`.)*
