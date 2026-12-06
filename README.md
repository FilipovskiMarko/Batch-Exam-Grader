# Automated Exam Grader

A Python-based pipeline for automatically organizing scanned exam images and grading handwritten English tests using Large Language Models (LLMs) via the Google GenAI SDK.

## Project Overview

The project consists of two primary scripts:
1. **`sort.py`**: Automatically parses EXIF timestamps from raw exam scans, sorts them chronologically, and groups them by pairs (assuming each student has a front and back page taken consecutively) into structured subdirectories (`inputs/Student_X/`).
2. **`main.py`**: Iterates through each student's exam images, sends them to the Gemini API with an answer key and rubric using structured Pydantic outputs, and outputs the detailed grades, scores, and specific error feedback into a clean CSV file.

---

## Project Structure

```text
├── sort.py            # Sorts and groups test scan images chronologically
├── main.py            # Grades test images via LLM API and saves results to CSV
├── requirements.txt   # Python dependencies
├── test_scans/        # Directory containing raw scanned test images
├── inputs/            # Generated student subdirectories containing grouped image pairs
└── outputs/           # Output directory for final grades (CSV format)
```

---

## Prerequisites

- Python 3.10+
- A Google Gemini API Key

---

## Installation

1. Clone the repository and navigate to the project directory.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up your environment credentials (e.g., `env.py` containing your `GEMINI_API_KEY`, `GLOBAL_ANSWER_KEY`, and `GLOBAL_RUBRIC`).

---

## Usage

### Step 1: Organize Scans (`sort.py`)
Place your raw test scan images (front and back pages taken sequentially) into the `test_scans/` directory.

Run the sorting script to group images per student into the `inputs/` folder based on EXIF timestamp metadata:
```bash
python sort.py
```

### Step 2: Grade Exams (`main.py`)
Run the grading script to process the sorted exam image folders through the Gemini API and generate the grading summary CSV:
```bash
python main.py
```
Results will be exported to `outputs/final_grades_1.csv`.

---

## Requirements

- `langchain`
- `langchain-ollama`
- `langchain-chroma`
- `google-genai`
- `pydantic`
- `Pillow`
