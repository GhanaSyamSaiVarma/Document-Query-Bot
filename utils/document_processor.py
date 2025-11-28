from PyPDF2 import PdfReader
import pandas as pd
import re
from typing import List
import io

class DocumentProcessor:
    """Handles document extraction and chunking"""
    
    @staticmethod
    def extract_pdf(file) -> str:
        """Extract text from PDF"""
        try:
            pdf_reader = PdfReader(file)
            text = ""
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n\n--- Page {page_num + 1} ---\n{page_text}"
            
            if len(text.strip()) < 50:
                return "⚠️ PDF appears to be image-based or has no extractable text."
            
            return text.strip()
        except Exception as e:
            return f"❌ Error reading PDF: {str(e)}"
    
    @staticmethod
    def extract_excel(file) -> str:
        """Extract text from Excel"""
        try:
            df_dict = pd.read_excel(file, sheet_name=None, engine='openpyxl')
            text = ""
            
            for sheet_idx, (sheet_name, df) in enumerate(df_dict.items()):
                text += f"\n\n=== Sheet {sheet_idx + 1}: {sheet_name} ===\n"
                
                # Get column headers
                headers = df.columns.tolist()
                text += f"Columns: {', '.join(map(str, headers))}\n\n"
                
                # Convert dataframe to readable text
                for idx, row in df.iterrows():
                    row_text = " | ".join([
                        f"{col}: {val}" 
                        for col, val in row.items() 
                        if pd.notna(val)
                    ])
                    if row_text.strip():
                        text += f"Row {idx + 1}: {row_text}\n"
            
            return text.strip()
        except Exception as e:
            return f"❌ Error reading Excel: {str(e)}"
    
    @staticmethod
    def extract_csv(file) -> str:
        """Extract text from CSV"""
        try:
            df = pd.read_csv(file)
            text = f"CSV Data with {len(df)} rows\n\n"
            text += f"Columns: {', '.join(df.columns.tolist())}\n\n"
            text += df.to_string(index=False)
            return text
        except Exception as e:
            return f"❌ Error reading CSV: {str(e)}"
    
    @staticmethod
    def extract_text(file) -> str:
        """Extract text from TXT file"""
        try:
            return file.read().decode('utf-8')
        except Exception as e:
            return f"❌ Error reading text file: {str(e)}"
    
    @staticmethod
    def create_chunks(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks"""
        sentences = re.split(r'[.!?\n]+', text)
        sentences = [s.strip() + '.' for s in sentences if len(s.strip()) > 20]
        
        chunks = []
        current_chunk = ""
        sentence_buffer = []
        
        for sentence in sentences:
            sentence_buffer.append(sentence)
            current_chunk += ' ' + sentence
            
            if len(current_chunk) >= chunk_size:
                chunks.append(current_chunk.strip())
                # Keep last 2 sentences for overlap
                overlap_sentences = sentence_buffer[-2:]
                current_chunk = ' '.join(overlap_sentences)
                sentence_buffer = overlap_sentences
        
        if current_chunk.strip() and len(current_chunk.strip()) > 100:
            chunks.append(current_chunk.strip())
        
        return chunks