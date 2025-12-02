# bot/pdf_processor.py

from pypdf import PdfReader
import os
from .rag_setup import llm_model # Use the imported LLM client

def extract_text_from_pdf(pdf_path: str) -> str:
    """Extracts text content from a local PDF file."""
    try:
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or "" 
        return text
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
        return ""

def summarize_legal_text(text: str) -> str:
    """Uses the Gemini LLM to summarize and simplify legal text."""
    
    if llm_model is None:
        return "Legal assistant is unavailable: Gemini client not initialized. Check API key."
        
    if not text.strip():
        return "The PDF contained no readable text."

    prompt = (
        "You are an expert legal summarizer. Review the following legal text "
        "and provide a concise, easy-to-understand summary. "
        "Use simple, non-technical language that an average person can grasp. "
        "Structure the summary with clear headings/bullet points if necessary. "
        "\n\n--- ORIGINAL LEGAL TEXT ---\n"
        f"{text}"
    )

    try:
        response = llm_model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"Gemini API Error during summarization: {e}")
        return f"An error occurred during summarization: {e}"