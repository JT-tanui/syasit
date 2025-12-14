"""
Document Processor - Multimodal RAG Document Processing
Inspired by RAG-Anything: https://github.com/IAAR-Shanghai/RAG-Anything

This module provides advanced document processing capabilities:
- PDF parsing with layout understanding
- Image extraction and captioning
- Table extraction and structuring
- Code block extraction
- Multimodal chunking for RAG
"""
import os
import io
import re
import json
import base64
import hashlib
import mimetypes
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class DocumentChunk:
    """A chunk of document content"""
    id: str
    content: str
    chunk_type: str  # 'text', 'code', 'table', 'image', 'heading'
    metadata: Dict[str, Any]
    page_number: Optional[int] = None
    position: Optional[int] = None
    embedding: Optional[List[float]] = None


@dataclass
class ProcessedDocument:
    """A fully processed document"""
    id: str
    filename: str
    file_type: str
    chunks: List[DocumentChunk]
    metadata: Dict[str, Any]
    total_pages: int = 0
    total_tokens: int = 0


class DocumentProcessor:
    """
    Multimodal document processor for RAG systems.
    Handles PDFs, images, code files, and structured data.
    """
    
    SUPPORTED_TYPES = {
        # Documents
        '.pdf': 'pdf',
        '.docx': 'docx',
        '.doc': 'doc',
        '.txt': 'text',
        '.md': 'markdown',
        '.rtf': 'rtf',
        # Code
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.java': 'java',
        '.cpp': 'cpp',
        '.c': 'c',
        '.go': 'go',
        '.rs': 'rust',
        '.rb': 'ruby',
        '.php': 'php',
        '.sql': 'sql',
        '.html': 'html',
        '.css': 'css',
        '.json': 'json',
        '.yaml': 'yaml',
        '.yml': 'yaml',
        '.xml': 'xml',
        # Data
        '.csv': 'csv',
        '.xlsx': 'excel',
        '.xls': 'excel',
        # Images
        '.png': 'image',
        '.jpg': 'image',
        '.jpeg': 'image',
        '.gif': 'image',
        '.webp': 'image',
    }
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        ollama_host: str = None,
        vision_model: str = "llava"
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.ollama_host = ollama_host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.vision_model = vision_model
    
    def _generate_id(self, content: str) -> str:
        """Generate a unique ID for content"""
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    def _detect_file_type(self, filepath: str) -> str:
        """Detect file type from extension"""
        ext = Path(filepath).suffix.lower()
        return self.SUPPORTED_TYPES.get(ext, 'unknown')
    
    def _split_text(self, text: str, source: str = "") -> List[DocumentChunk]:
        """Split text into overlapping chunks"""
        chunks = []
        words = text.split()
        
        if len(words) <= self.chunk_size:
            chunk = DocumentChunk(
                id=self._generate_id(text),
                content=text,
                chunk_type='text',
                metadata={'source': source},
                position=0
            )
            return [chunk]
        
        # Create overlapping chunks
        start = 0
        position = 0
        while start < len(words):
            end = start + self.chunk_size
            chunk_words = words[start:end]
            chunk_text = ' '.join(chunk_words)
            
            chunk = DocumentChunk(
                id=self._generate_id(chunk_text + str(position)),
                content=chunk_text,
                chunk_type='text',
                metadata={'source': source, 'word_start': start, 'word_end': end},
                position=position
            )
            chunks.append(chunk)
            
            start = end - self.chunk_overlap
            position += 1
        
        return chunks
    
    def _extract_code_blocks(self, text: str) -> List[Tuple[str, str, int]]:
        """Extract code blocks from markdown text"""
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.findall(pattern, text, re.DOTALL)
        blocks = []
        for lang, code in matches:
            blocks.append((lang or 'unknown', code.strip(), text.find(code)))
        return blocks
    
    def _extract_tables(self, text: str) -> List[Tuple[str, int]]:
        """Extract markdown tables"""
        pattern = r'(\|[^\n]+\|\n\|[-:\| ]+\|\n(?:\|[^\n]+\|\n)*)'
        matches = re.findall(pattern, text)
        tables = []
        for table in matches:
            tables.append((table.strip(), text.find(table)))
        return tables
    
    def _extract_headings(self, text: str) -> List[Tuple[int, str, int]]:
        """Extract markdown headings with levels"""
        pattern = r'^(#{1,6})\s+(.+)$'
        headings = []
        for match in re.finditer(pattern, text, re.MULTILINE):
            level = len(match.group(1))
            title = match.group(2)
            headings.append((level, title, match.start()))
        return headings
    
    def _process_text(self, text: str, filename: str) -> List[DocumentChunk]:
        """Process plain text file"""
        return self._split_text(text, filename)
    
    def _process_markdown(self, text: str, filename: str) -> List[DocumentChunk]:
        """Process markdown with structure awareness"""
        chunks = []
        
        # Extract special elements
        code_blocks = self._extract_code_blocks(text)
        tables = self._extract_tables(text)
        headings = self._extract_headings(text)
        
        # Add code blocks as separate chunks
        for lang, code, pos in code_blocks:
            chunk = DocumentChunk(
                id=self._generate_id(code),
                content=code,
                chunk_type='code',
                metadata={'language': lang, 'source': filename},
                position=pos
            )
            chunks.append(chunk)
        
        # Add tables as separate chunks
        for table, pos in tables:
            chunk = DocumentChunk(
                id=self._generate_id(table),
                content=table,
                chunk_type='table',
                metadata={'source': filename},
                position=pos
            )
            chunks.append(chunk)
        
        # Add headings as navigation chunks
        for level, title, pos in headings:
            chunk = DocumentChunk(
                id=self._generate_id(title + str(pos)),
                content=title,
                chunk_type='heading',
                metadata={'level': level, 'source': filename},
                position=pos
            )
            chunks.append(chunk)
        
        # Process remaining text
        clean_text = text
        for lang, code, _ in code_blocks:
            clean_text = clean_text.replace(f"```{lang}\n{code}```", "")
            clean_text = clean_text.replace(f"```\n{code}```", "")
        for table, _ in tables:
            clean_text = clean_text.replace(table, "")
        
        text_chunks = self._split_text(clean_text.strip(), filename)
        chunks.extend(text_chunks)
        
        return chunks
    
    def _process_code(self, content: str, filename: str, language: str) -> List[DocumentChunk]:
        """Process code file with function/class extraction"""
        chunks = []
        
        # Add full file as one chunk (for small files)
        if len(content.split('\n')) <= 100:
            chunk = DocumentChunk(
                id=self._generate_id(content),
                content=content,
                chunk_type='code',
                metadata={'language': language, 'source': filename, 'full_file': True},
                position=0
            )
            return [chunk]
        
        # Split by functions/classes for larger files
        lines = content.split('\n')
        current_block = []
        block_start = 0
        position = 0
        
        for i, line in enumerate(lines):
            # Detect function/class definitions
            is_definition = any([
                line.strip().startswith('def '),
                line.strip().startswith('class '),
                line.strip().startswith('function '),
                line.strip().startswith('const ') and '=' in line and '=>' in line,
                line.strip().startswith('async '),
            ])
            
            if is_definition and current_block:
                # Save previous block
                block_content = '\n'.join(current_block)
                chunk = DocumentChunk(
                    id=self._generate_id(block_content + str(position)),
                    content=block_content,
                    chunk_type='code',
                    metadata={
                        'language': language,
                        'source': filename,
                        'line_start': block_start,
                        'line_end': i
                    },
                    position=position
                )
                chunks.append(chunk)
                current_block = []
                block_start = i
                position += 1
            
            current_block.append(line)
        
        # Add final block
        if current_block:
            block_content = '\n'.join(current_block)
            chunk = DocumentChunk(
                id=self._generate_id(block_content + str(position)),
                content=block_content,
                chunk_type='code',
                metadata={
                    'language': language,
                    'source': filename,
                    'line_start': block_start,
                    'line_end': len(lines)
                },
                position=position
            )
            chunks.append(chunk)
        
        return chunks
    
    def _process_image(self, image_path: str, filename: str) -> List[DocumentChunk]:
        """Process image with vision model captioning"""
        chunks = []
        
        try:
            # Read and encode image
            with open(image_path, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')
            
            # Get image caption using vision model
            caption = self._generate_image_caption(image_data)
            
            chunk = DocumentChunk(
                id=self._generate_id(image_path),
                content=caption,
                chunk_type='image',
                metadata={
                    'source': filename,
                    'image_path': image_path,
                    'has_thumbnail': True
                },
                position=0
            )
            chunks.append(chunk)
            
        except Exception as e:
            logger.error(f"Failed to process image {filename}: {e}")
            chunk = DocumentChunk(
                id=self._generate_id(image_path),
                content=f"[Image: {filename}]",
                chunk_type='image',
                metadata={'source': filename, 'error': str(e)},
                position=0
            )
            chunks.append(chunk)
        
        return chunks
    
    def _generate_image_caption(self, image_base64: str) -> str:
        """Generate caption for image using vision model"""
        try:
            import urllib.request
            
            payload = json.dumps({
                "model": self.vision_model,
                "prompt": "Describe this image in detail. Include any text, diagrams, charts, or important visual elements.",
                "images": [image_base64],
                "stream": False
            }).encode('utf-8')
            
            request = urllib.request.Request(
                f"{self.ollama_host}/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=60) as response:
                result = json.loads(response.read().decode('utf-8'))
                return result.get("response", "[Image description unavailable]")
                
        except Exception as e:
            logger.error(f"Vision model error: {e}")
            return "[Image description unavailable]"
    
    def _process_csv(self, content: str, filename: str) -> List[DocumentChunk]:
        """Process CSV data"""
        chunks = []
        lines = content.strip().split('\n')
        
        if not lines:
            return chunks
        
        # Get headers
        headers = lines[0].split(',')
        
        # Process in row batches
        batch_size = 50
        for i in range(1, len(lines), batch_size):
            batch = lines[i:i + batch_size]
            batch_content = '\n'.join([lines[0]] + batch)
            
            chunk = DocumentChunk(
                id=self._generate_id(batch_content + str(i)),
                content=batch_content,
                chunk_type='table',
                metadata={
                    'source': filename,
                    'headers': headers,
                    'row_start': i,
                    'row_end': i + len(batch)
                },
                position=i
            )
            chunks.append(chunk)
        
        return chunks
    
    def process_file(self, filepath: str) -> ProcessedDocument:
        """
        Process a file and return structured chunks.
        
        Args:
            filepath: Path to the file to process
            
        Returns:
            ProcessedDocument with chunks and metadata
        """
        filepath = Path(filepath)
        filename = filepath.name
        file_type = self._detect_file_type(str(filepath))
        
        chunks = []
        metadata = {
            'original_path': str(filepath),
            'file_size': filepath.stat().st_size if filepath.exists() else 0,
        }
        
        try:
            if file_type == 'image':
                chunks = self._process_image(str(filepath), filename)
            elif file_type in ['python', 'javascript', 'typescript', 'java', 
                              'cpp', 'c', 'go', 'rust', 'ruby', 'php', 'sql']:
                content = filepath.read_text(encoding='utf-8', errors='ignore')
                chunks = self._process_code(content, filename, file_type)
            elif file_type == 'markdown':
                content = filepath.read_text(encoding='utf-8', errors='ignore')
                chunks = self._process_markdown(content, filename)
            elif file_type == 'csv':
                content = filepath.read_text(encoding='utf-8', errors='ignore')
                chunks = self._process_csv(content, filename)
            elif file_type == 'json':
                content = filepath.read_text(encoding='utf-8', errors='ignore')
                # Pretty print JSON for better chunking
                try:
                    data = json.loads(content)
                    content = json.dumps(data, indent=2)
                except:
                    pass
                chunks = self._split_text(content, filename)
            elif file_type == 'pdf':
                # PDF processing requires additional libraries
                chunks = self._process_pdf(str(filepath), filename)
            else:
                # Default text processing
                content = filepath.read_text(encoding='utf-8', errors='ignore')
                chunks = self._process_text(content, filename)
                
        except Exception as e:
            logger.error(f"Error processing {filename}: {e}")
            chunks = [DocumentChunk(
                id=self._generate_id(filename),
                content=f"[Error processing file: {str(e)}]",
                chunk_type='error',
                metadata={'source': filename, 'error': str(e)},
                position=0
            )]
        
        return ProcessedDocument(
            id=self._generate_id(str(filepath)),
            filename=filename,
            file_type=file_type,
            chunks=chunks,
            metadata=metadata,
            total_tokens=sum(len(c.content.split()) for c in chunks)
        )
    
    def _process_pdf(self, filepath: str, filename: str) -> List[DocumentChunk]:
        """Process PDF file (requires pypdf or pdfplumber)"""
        chunks = []
        
        try:
            # Try pypdf first
            try:
                from pypdf import PdfReader
                reader = PdfReader(filepath)
                
                for i, page in enumerate(reader.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        page_chunks = self._split_text(text, filename)
                        for chunk in page_chunks:
                            chunk.page_number = i + 1
                            chunk.metadata['page'] = i + 1
                        chunks.extend(page_chunks)
                        
            except ImportError:
                # Fallback message
                chunks.append(DocumentChunk(
                    id=self._generate_id(filepath),
                    content=f"[PDF file: {filename}. Install pypdf for text extraction.]",
                    chunk_type='text',
                    metadata={'source': filename, 'needs_library': 'pypdf'},
                    position=0
                ))
                
        except Exception as e:
            logger.error(f"PDF processing error: {e}")
            chunks.append(DocumentChunk(
                id=self._generate_id(filepath),
                content=f"[Error extracting PDF: {str(e)}]",
                chunk_type='error',
                metadata={'source': filename, 'error': str(e)},
                position=0
            ))
        
        return chunks
    
    def to_dict(self, doc: ProcessedDocument) -> Dict[str, Any]:
        """Convert ProcessedDocument to dictionary"""
        return {
            'id': doc.id,
            'filename': doc.filename,
            'file_type': doc.file_type,
            'chunks': [asdict(c) for c in doc.chunks],
            'metadata': doc.metadata,
            'total_pages': doc.total_pages,
            'total_tokens': doc.total_tokens,
            'chunk_count': len(doc.chunks)
        }


# Flask routes for document processor
def create_document_processor_routes(app, upload_folder: str):
    """Add document processing routes to Flask app"""
    from flask import request, jsonify
    from werkzeug.utils import secure_filename
    
    processor = DocumentProcessor()
    
    @app.route('/api/documents/process', methods=['POST'])
    def process_document():
        """Process an uploaded document"""
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if not file.filename:
            return jsonify({'error': 'No filename'}), 400
        
        # Save file
        filename = secure_filename(file.filename)
        filepath = Path(upload_folder) / filename
        file.save(filepath)
        
        # Process
        try:
            doc = processor.process_file(str(filepath))
            return jsonify({
                'success': True,
                'document': processor.to_dict(doc)
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/documents/analyze', methods=['POST'])
    def analyze_document():
        """Analyze document structure without full processing"""
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        filename = secure_filename(file.filename)
        filepath = Path(upload_folder) / filename
        file.save(filepath)
        
        file_type = processor._detect_file_type(str(filepath))
        
        return jsonify({
            'filename': filename,
            'file_type': file_type,
            'supported': file_type != 'unknown',
            'file_size': filepath.stat().st_size
        })
    
    return app
