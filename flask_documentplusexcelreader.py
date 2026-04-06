from flask import Flask, request, jsonify
from flask_cors import CORS
import faiss
import subprocess
from sentence_transformers import SentenceTransformer
from pypdf import PdfReader
import docx
import pandas as pd
import re
from uuid import uuid4
import time
import threading
from ask_menu import ask_menu
from ask_image import ask_image

from helper_func import (
    save_document_to_db,
    load_document_from_db
)

app = Flask(__name__)
CORS(app)

embedder = SentenceTransformer("all-MiniLM-L6-v2")

# Store documents per doc_id
DOCUMENTS = {}  # {doc_id: {"index": ..., "chunks": ..., "created_at": ...}}

# Auto-expiry config
EXPIRY_SECONDS = 1800  # 30 minutes

OLLAMA_PATH = "/usr/local/bin/ollama"


# ------------------------------
# Text extraction
# ------------------------------
def extract_text(file):
    """Extract text from PDF, DOCX, TXT, or Excel files."""
    if file.filename.endswith(".pdf"):
        reader = PdfReader(file)
        return " ".join([page.extract_text() or "" for page in reader.pages])
    elif file.filename.endswith(".docx"):
        doc = docx.Document(file)
        return " ".join([para.text for para in doc.paragraphs])
    elif file.filename.endswith(".txt"):
        return file.read().decode("utf-8")
    elif file.filename.endswith((".xls", ".xlsx")):
        df = pd.read_excel(file, engine="openpyxl")
        text = " ".join(df.astype(str).apply(lambda row: " ".join(row), axis=1))
        return text
    else:
        raise ValueError("Unsupported file type")


# ------------------------------
# Chunking
# ------------------------------
def chunk_text(text, chunk_size=500, overlap=50):
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size - overlap):
        chunks.append(" ".join(words[i:i+chunk_size]))
    return chunks


# ------------------------------
# Build FAISS index
# ------------------------------
def build_index(chunks):
    embeddings = embedder.encode(chunks)
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)
    return index, embeddings


# ------------------------------
# Query DeepSeek with Hybrid RAG
# ------------------------------
def clean_output(output: str) -> str:
    """Remove DeepSeek thinking traces and extra text."""
    # Remove <think>...</think>
    output = re.sub(r"<think>.*?</think>", "", output, flags=re.DOTALL)
    # Remove '...done thinking.'
    output = re.sub(r".*?\.{3}done thinking\.\s*", "", output, flags=re.DOTALL)
    # Strip extra whitespace
    return output.strip()


def query_deepseek(context, question, model="deepseek-r1:1.5b"):
    """Ask DeepSeek, preferring context but allowing outside knowledge."""
    if context.strip():

        prompt = (
            f"You are a strict assistant. Only use the provided context to answer. "
            f"If the answer is not in the context, reply exactly: "
            f"'The information is not available in the provided document.'\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            f"Answer:"
        )


    else:
        prompt = (
            f"You are a helpful assistant. Answer the question using your own knowledge.\n\n"
            f"Question: {question}\n\n"
            f"Answer:"
        )

    result = subprocess.run(
        [OLLAMA_PATH, "run", model],
        input=prompt.encode("utf-8"),
        capture_output=True
    )
    raw_output = result.stdout.decode("utf-8")
    return clean_output(raw_output)


@app.route("/upload", methods=["POST"])
def upload_document():
    try:
        if "file" not in request.files or "username" not in request.form:
            return jsonify({"error": "File and username are required"}), 400

        uploaded_file = request.files["file"]
        username = request.form["username"]

        # Extract text and chunk
        text = extract_text(uploaded_file)
        chunks = chunk_text(text)

        # Get embeddings
        embeddings = embedder.encode(chunks)

        # Save document + embeddings to DB
        doc_id = save_document_to_db(username, uploaded_file.filename, chunks, embeddings)

        return jsonify({
            "doc_id": doc_id,
            "message": f"Document '{uploaded_file.filename}' loaded successfully."
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500



@app.route("/ask", methods=["POST"])
def ask_question():
    try:
        data = request.get_json()
        question = data.get("question")
        doc_id = data.get("doc_id")

        if not question:
            return jsonify({"error": "Question is required"}), 400

        context = ""
        if doc_id:
            try:
                chunks, index = load_document_from_db(doc_id)
                q_embed = embedder.encode([question])
                D, I = index.search(q_embed, k=3)
                context = " ".join([chunks[i] for i in I[0]])
            except Exception as e:
                print(e)
                return jsonify({"error": "Document not found or failed to load"}), 404

        # Hybrid: pass context if available, else fallback
        answer = query_deepseek(context, question)

        return jsonify({
            "question": question,
            "doc_id": doc_id,
            "answer": answer
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "ok", "message": "Flask Document + Excel Q&A API is running!"})


@app.route("/ask-menu", methods=["POST"])
def ask_menu_endpoint():
    data = request.get_json()
    question = data.get("question")
    if not question:
        return jsonify({"error": "Question is required"}), 400

    response = ask_menu(question)
    return jsonify(response)

from helper_func import save_image_text, load_image_text

@app.route("/ask-image-upload", methods=["POST"])
def ask_image_upload():
    if "file" not in request.files or "username" not in request.form:
        return jsonify({"error": "File and username are required"}), 400

    image_file = request.files["file"]
    username = request.form["username"]
    image_path = f"/tmp/{image_file.filename}"
    image_file.save(image_path)

    response = ask_image(image_path)  # call existing ask_image.py function
    if "error" in response:
        return jsonify(response), 400

    # Save detected text in DB
    image_id = save_image_text(username, image_file.filename, response["detected_text"])

    return jsonify({
        "image_id": image_id,
        "detected_text": response["detected_text"],
        "explanation": response["explanation"],
        "message": "Image processed and stored successfully"
    })


@app.route("/ask-image-question", methods=["POST"])
def ask_image_question():
    data = request.get_json()
    image_id = data.get("image_id")
    question = data.get("question")

    if not image_id or not question:
        return jsonify({"error": "image_id and question are required"}), 400

    detected_text = load_image_text(image_id)
    if not detected_text:
        return jsonify({"error": "Image not found"}), 404

    # Send detected_text as context to DeepSeek
    answer = query_deepseek(detected_text, question)
    return jsonify({
        "image_id": image_id,
        "question": question,
        "answer": answer
    })

# ------------------------------
# Background cleanup job
# ------------------------------
def cleanup_job():
    while True:
        now = time.time()
        expired = [doc_id for doc_id, doc in DOCUMENTS.items()
                   if now - doc["created_at"] > EXPIRY_SECONDS]
        for doc_id in expired:
            del DOCUMENTS[doc_id]
            print(f"[CLEANUP] Removed expired doc {doc_id}")
        time.sleep(60)  # check every 1 minute


if __name__ == "__main__":
    threading.Thread(target=cleanup_job, daemon=True).start()
    app.run(host="0.0.0.0", port=8012, debug=True)