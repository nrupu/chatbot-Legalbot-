# bot/views.py

import os
import json
from django.shortcuts import render 
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from werkzeug.utils import secure_filename

# Import RAG and LLM components from setup files
from .rag_setup import llm_model, search_faiss, df 
from .pdf_processor import extract_text_from_pdf, summarize_legal_text

# Define the temporary upload location for PDF summarization
UPLOAD_DIR = 'temp_uploads'
# NOTE: Ensure 'temp_uploads' exists in your project base directory
fs = FileSystemStorage(location=os.path.join(settings.BASE_DIR, UPLOAD_DIR))


# --- 1. INDEX VIEW ---
def index(request):
    """Render the home page."""
    return render(request, "index.html")


# --- 2. CHATBOT VIEW (RAG Q&A) ---
@csrf_exempt
def ask_chatbot_view(request):
    """Handle user query and return JSON answer."""
    
    # Handle POST (from modern JS) or GET (from original URL)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            query = data.get("query", "").strip()
        except json.JSONDecodeError:
            return JsonResponse({"answer": "Invalid JSON format."}, status=400)
    elif request.method == 'GET':
        query = request.GET.get("q", "").strip()
    else:
        return JsonResponse({"answer": "Method not allowed. Use POST or GET."}, status=405)
    
    if not query:
        return JsonResponse({"answer": "Please enter a query."})

    # Check LLM availability
    if llm_model is None:
        return JsonResponse({"answer": "Legal assistant is currently offline. Check API key and RAG setup."}, status=503)

    try:
        # 1. Search FAISS
        matches = search_faiss(query)
        
        # 2. Simple text search fallback
        # Check for known failure strings returned by search_faiss
        if not matches or "No relevant vector matches found" in matches[0] or "RAG System is offline" in matches[0] or "FAISS search execution failed" in matches[0]:
            # Simple text search on the loaded DataFrame (df)
            results = df[df['text'].str.contains(query, case=False, na=False)]
            if not results.empty:
                matches = results['text'].tolist()[:3]
            else:
                matches = ["No relevant documents found in the legal corpus via RAG or simple search."]

        context = "\n".join(matches)

        # 3. Construct prompt for Gemini
        prompt = f"""
You are a legal assistant for Indian law.
Use the following context to answer the user's question.

Context:
{context}

Question: {query}
Answer in clear, concise terms:
"""

        # 4. Generate with Gemini
        response = llm_model.generate_content(prompt)
        answer_text = getattr(response, "text", str(response))

        return JsonResponse({"answer": answer_text})

    except Exception as e:
        # Catch all other exceptions and return a 500 error response
        return JsonResponse({"answer": f"Backend Error: {str(e)}"}, status=500)


# --- 3. PDF SUMMARIZER VIEW ---
@csrf_exempt
def summarize_pdf_view(request):
    """
    Handles file upload, calls the summarizer logic, and cleans up the file.
    """
    if request.method != 'POST':
        return JsonResponse({"error": "Method not allowed"}, status=405)

    if 'file' not in request.FILES:
        return JsonResponse({"error": "No file included in the request."}, status=400)

    uploaded_file = request.FILES['file']
    
    if not uploaded_file.name.lower().endswith('.pdf'):
         return JsonResponse({"error": "Invalid file type. Only PDF is allowed."}, status=400)

    # Securely save the file to the temporary location
    filename = secure_filename(uploaded_file.name)
    temp_path = fs.path(filename)
    
    with open(temp_path, 'wb+') as destination:
        for chunk in uploaded_file.chunks():
            destination.write(chunk)
            
    summary = ""

    try:
        legal_text = extract_text_from_pdf(temp_path)
        summary = summarize_legal_text(legal_text)
        
        if "API Key" in summary or "Error during summarization" in summary:
            return JsonResponse({"error": summary}, status=500)

    except Exception as e:
        print(f"Summarization processing error: {e}")
        return JsonResponse({"error": f"Internal server error: Failed to process document. {e}"}, status=500)
    
    finally:
        # Cleanup: Ensure the file is deleted
        if os.path.exists(temp_path):
            fs.delete(filename)

    return JsonResponse({"summary": summary})