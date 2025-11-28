from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import anthropic
import os
from dotenv import load_dotenv
import secrets
from utils.document_processor import DocumentProcessor
from utils.vector_store import VectorStore

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
CORS(app)

# In-memory storage (use Redis/Database for production)
vector_stores = {}
documents_store = {}

@app.route('/')
def index():
    """Render main page"""
    return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
def upload_files():
    """Handle file uploads and process documents"""
    try:
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        
        if not files:
            return jsonify({'error': 'No files selected'}), 400
        
        # Create session ID for this user
        if 'session_id' not in session:
            session['session_id'] = secrets.token_hex(8)
        
        session_id = session['session_id']
        
        # Initialize storage for this session
        vector_stores[session_id] = []
        documents_store[session_id] = []
        
        processor = DocumentProcessor()
        total_chunks = 0
        
        for file in files:
            # Extract text based on file type
            filename = file.filename
            
            if filename.endswith('.pdf'):
                text = processor.extract_pdf(file)
            elif filename.endswith(('.xlsx', '.xls')):
                text = processor.extract_excel(file)
            elif filename.endswith('.csv'):
                text = processor.extract_csv(file)
            elif filename.endswith('.txt'):
                text = processor.extract_text(file)
            else:
                continue
            
            if text and not text.startswith('❌'):
                # Create chunks
                chunks = processor.create_chunks(text)
                
                # Generate embeddings
                for idx, chunk in enumerate(chunks):
                    keywords = VectorStore.generate_keywords(chunk)
                    
                    vector_stores[session_id].append({
                        'doc_name': filename,
                        'chunk_index': idx,
                        'text': chunk,
                        'keywords': keywords,
                        'total_chunks': len(chunks)
                    })
                    total_chunks += 1
                
                # Store document metadata
                documents_store[session_id].append({
                    'name': filename,
                    'size': len(text),
                    'chunks': len(chunks),
                    'words': len(text.split())
                })
        
        return jsonify({
            'success': True,
            'documents': documents_store[session_id],
            'total_chunks': total_chunks,
            'session_id': session_id
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/query', methods=['POST'])
def query():
    """Handle user queries and generate answers"""
    try:
        data = request.json
        query_text = data.get('query')
        api_key = data.get('api_key') or os.getenv('ANTHROPIC_API_KEY')
        
        if not query_text:
            return jsonify({'error': 'No query provided'}), 400
        
        if not api_key:
            return jsonify({'error': 'API key not provided'}), 400
        
        session_id = session.get('session_id')
        
        if not session_id or session_id not in vector_stores:
            return jsonify({'error': 'No documents loaded. Please upload documents first.'}), 400
        
        vector_store = vector_stores[session_id]
        
        if not vector_store:
            return jsonify({'error': 'No documents in vector store'}), 400
        
        # Perform hybrid search
        relevant_chunks = VectorStore.hybrid_search(query_text, vector_store, top_k=10)
        
        if not relevant_chunks or relevant_chunks[0]['score'] < 0.1:
            return jsonify({
                'answer': "I couldn't find relevant information in the uploaded documents to answer your question. Try rephrasing or asking about different topics.",
                'sources': []
            })
        
        # Build context from relevant chunks
        context = "\n\n---\n\n".join([
            f"[Source {idx + 1}: {chunk['doc_name']}]\n{chunk['text']}"
            for idx, chunk in enumerate(relevant_chunks)
        ])
        
        system_prompt = f"""You are an AI assistant using Retrieval Augmented Generation (RAG).

INSTRUCTIONS:
1. Answer using ONLY the information in the provided excerpts
2. Synthesize information from multiple sources when relevant
3. Cite specific sources (e.g., "According to Source 1...")
4. Be comprehensive and detailed
5. If information is insufficient, clearly state what's missing

RETRIEVED CONTEXT:
{context}

Answer the user's question based on this context."""
        
        # Call Claude API
        client = anthropic.Anthropic(api_key=api_key)
        
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2500,
            system=system_prompt,
            messages=[
                {"role": "user", "content": query_text}
            ]
        )
        
        answer = message.content[0].text
        sources = list(set([chunk['doc_name'] for chunk in relevant_chunks[:5]]))
        relevance_scores = [
            f"{chunk['doc_name']}: {chunk['score']*100:.1f}%"
            for chunk in relevant_chunks[:3]
        ]
        
        return jsonify({
            'answer': answer,
            'sources': sources,
            'relevance_scores': relevance_scores
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/documents', methods=['GET'])
def get_documents():
    """Get list of uploaded documents"""
    session_id = session.get('session_id')
    
    if not session_id or session_id not in documents_store:
        return jsonify({'documents': [], 'chunks': 0})
    
    return jsonify({
        'documents': documents_store[session_id],
        'chunks': len(vector_stores.get(session_id, []))
    })

@app.route('/api/clear', methods=['POST'])
def clear_documents():
    """Clear all documents for current session"""
    session_id = session.get('session_id')
    
    if session_id:
        vector_stores.pop(session_id, None)
        documents_store.pop(session_id, None)
    
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)