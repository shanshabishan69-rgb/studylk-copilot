# StudyLK Copilot

A study assistant for Sri Lankan students. It answers questions from education documents and cites the document and page.

**Live demo:** YOUR-APP-LINK

## Features
- Answers about university admission, scholarships, student handbooks and school subjects (Grades 1 to 13, from NIE teachers' guides)
- Grade-aware search: asking about "Grade 7" prefers Grade 7 documents
- Page-level citations
- Questions in English, Tamil or Sinhala
- Spelling correction before search
- Instructed to say when the documents don't have the answer

## How it works
PDF download → text extraction → cleaning → chunking → multilingual embeddings → vector search → Gemini answer with citations

## Tech stack
Python, sentence-transformers (multilingual-e5-small), NumPy, Gemini API, Streamlit

## Evaluation
Retrieval Hit@8: **28/31 (90%)**

This measures whether an expected page is in the top 8 results, not whether the final answer is correct. The set includes one Tamil and one Sinhala question.

The score stayed at 89% after the index grew to 19,244 chunks with the school guides added. The test set has 31 questions: university admission and handbooks, 4 Grade 7 science questions, and one Tamil and one Sinhala question. The score stayed high after the index grew to 19,244 chunks with school guides for many grades.

I also tried BM25 hybrid search. It scored 17/21 against 18/21 for vector search on the earlier question set, so I kept vector search.

## Run it locally
```bash
pip install -r requirements.txt
echo "GEMINI_API_KEY=your-key" > .env
python ingest/download.py
python ingest/extract_text.py
python ingest/clean_text.py
python ingest/chunker.py
python ingest/embed.py
PYTHONPATH=retrieval streamlit run ui/app.py
```

## Limitations
- Covers the NIE teachers' guides I could download; some subjects and older editions are missing
- School guides are written for teachers, so answers list topics rather than teach the full lesson
- Sinhala and Tamil medium guides are not included yet (they need OCR)
- Most documents are in English
- Scanned and garbled PDFs are skipped
- Answers can be wrong, so check important dates in the official document