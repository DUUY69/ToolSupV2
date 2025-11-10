"""
ToolSub_V2 - Phiên bản độc lập chỉ xử lý MD
Tối ưu token bằng cách chỉ gửi phần quan trọng vào LLM
"""
# Fix encoding for Windows
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import os
import json
import pandas as pd
import time
import re
import requests
from difflib import SequenceMatcher
from pathlib import Path
from typing import Dict, Optional, Tuple
from datetime import datetime

# Thêm lib vào sys.path để import các module độc lập
current_dir = Path(__file__).parent.absolute()
lib_dir = current_dir / "lib"
if str(lib_dir) not in sys.path:
    sys.path.insert(0, str(lib_dir))

# Import từ lib (các module độc lập)
from config import ModelConfig
from reference_analyzer import ReferenceAnalyzer
from rag_simple import SimpleRAGPipeline
from text_preprocessor import TextPreprocessor
from caching import cache_manager
from external_metadata import MetadataEnricher

# ==================== CẤU HÌNH ====================
BASE_DIR = Path(__file__).parent.absolute()
MD_DIR = BASE_DIR / "Folder_MD"
CSV_OUTPUT = BASE_DIR / "Folder_CSV" / "AI_Metadata.csv"
EXCEL_OUTPUT = BASE_DIR / "Folder_Excel" / "AI_Metadata.xlsx"
LOG_PATH = BASE_DIR / "Folder_CSV" / "response_log.txt"
CONFIG_FILE = BASE_DIR / "config.json"

# Tạo thư mục nếu chưa có
for folder in [MD_DIR, CSV_OUTPUT.parent, EXCEL_OUTPUT.parent]:
    folder.mkdir(parents=True, exist_ok=True)

# ==================== UTILITY FUNCTIONS ====================

def load_api_key(provider: str = "openai") -> str:
    """Load API key từ environment, .env file hoặc config.json cho provider cụ thể
    Lưu ý: Ollama không cần API key
    """
    # Ollama không cần API key
    if provider.lower() == "ollama":
        return "ollama_no_key_needed"  # Placeholder để pass check
    
    env_var_map = {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "google": "GOOGLE_API_KEY"
    }
    
    env_var = env_var_map.get(provider.lower(), "OPENAI_API_KEY")
    
    # 1. Kiểm tra environment variable
    api_key = os.environ.get(env_var, "")
    if api_key:
        return api_key
    
    # 2. Kiểm tra file .env
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith(f"{env_var}="):
                    api_key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if api_key:
                        return api_key
    
    # 3. Kiểm tra config.json
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config_data = json.load(f)
                key_map = {
                    "openai": "openai_api_key",
                    "anthropic": "anthropic_api_key",
                    "google": "google_api_key"
                }
                key_name = key_map.get(provider.lower(), "openai_api_key")
                api_key = config_data.get(key_name, "")
                if api_key:
                    return api_key
        except Exception as e:
            print(f"⚠️ Warning: Could not read config.json: {e}")
    
    return ""

def load_config() -> dict:
    """Load cấu hình từ config.json"""
    default_config = {
        "model_provider": "openai",  # "openai", "anthropic", "google", "ollama"
        "llm_model": "gpt-4o-mini",
        "temperature": 0.3,
        "max_tokens": 2048,
        "delay_between_files": 15,
        "max_summary_length": 20000,  # Gửi nhiều nội dung hơn cho mô tả bao quát
        "description_use_full_text": True,
        "extract_references": True,
        "extract_sections": True,
        # Preprocessing options (từ ScholarLens)
        "remove_images": True,
        "remove_tables": True,
        "remove_urls": True,
        "remove_headers_footers": True,
        "normalize_utf8": True,
        "split_by_markdown_headers": False,
        # Caching options
        "use_cache": True,
        "cache_expiration": 3600,  # 1 hour
        # Advanced analysis options
        "analyze_novelty": False,
        "identify_research_gaps": False,
        "enrich_with_crossref": False,
        "enrich_with_semantic_scholar": False,
        "enrich_with_scimago": False,
        "crossref_contact_email": "",
        "semantic_scholar_api_key": ""
    }
    
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                user_config = json.load(f)
                default_config.update(user_config)
        except Exception as e:
            print(f"⚠️ Warning: Could not read config.json: {e}")
    
    return default_config

def extract_year_from_text(text: str) -> str:
    """Extract year từ text"""
    year_patterns = [
        r'\b(19|20)\d{2}\b',
        r'\((\d{4})\)',
        r'\[(\d{4})\]',
    ]
    
    for pattern in year_patterns:
        matches = re.findall(pattern, text[:2000])
        if matches:
            years = []
            for match in matches:
                if isinstance(match, tuple):
                    year_str = ''.join(match)
                else:
                    year_str = match
                try:
                    year = int(year_str)
                    if 1900 <= year <= 2099:
                        years.append(year)
                except:
                    pass
            if years:
                return str(max(years))
    
    return ""

def extract_json_from_response(raw_output: str) -> dict:
    """
    Extract JSON từ LLM response với nhiều phương pháp fallback
    
    Args:
        raw_output: Raw response từ LLM
        
    Returns:
        Dictionary chứa metadata hoặc {} nếu không parse được
    """
    import re
    
    # Method 1: Tìm JSON trong markdown code block
    if "```" in raw_output:
        # Tìm code block với json
        json_block_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
        matches = re.findall(json_block_pattern, raw_output, re.DOTALL)
        if matches:
            for match in matches:
                try:
                    return json.loads(match)
                except:
                    continue
    
    # Method 2: Tìm JSON object đầu tiên
    # Tìm { ... } với balanced braces
    start = raw_output.find("{")
    if start != -1:
        brace_count = 0
        end = start
        for i in range(start, len(raw_output)):
            if raw_output[i] == '{':
                brace_count += 1
            elif raw_output[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    end = i
                    break
        
        if end > start:
            json_str = raw_output[start:end + 1]
            try:
                return json.loads(json_str)
            except:
                pass
    
    # Method 3: Tìm JSON với regex pattern
    json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
    matches = re.findall(json_pattern, raw_output, re.DOTALL)
    for match in matches:
        try:
            return json.loads(match)
        except:
            continue
    
    # Method 4: Clean và thử lại
    # Loại bỏ các ký tự không cần thiết ở đầu/cuối
    cleaned = raw_output.strip()
    # Loại bỏ markdown formatting
    cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'\s*```$', '', cleaned, flags=re.MULTILINE)
    
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        json_str = cleaned[start:end + 1]
        try:
            return json.loads(json_str)
        except:
            pass
    
    # Method 5: Extract từ format "content='{...}'" (Ollama response format khi convert sang string)
    # Pattern: content='{...}' hoặc content="{...}"
    # Cần match cả single và double quotes, và handle escaped quotes
    content_patterns = [
        r"content=['\"](.*?)['\"]",  # Simple pattern
        r"content=([{].*?[}])",  # Direct JSON object
    ]
    
    for pattern in content_patterns:
        content_match = re.search(pattern, raw_output, re.DOTALL)
        if content_match:
            content_str = content_match.group(1)
            # Unescape common escape sequences
            content_str = content_str.replace("\\n", "\n").replace("\\'", "'").replace('\\"', '"').replace("\\t", "\t")
            # Nếu content_str bắt đầu với { thì đó là JSON
            if content_str.strip().startswith("{"):
                try:
                    return json.loads(content_str)
                except:
                    # Thử parse với balanced braces
                    start = content_str.find("{")
                    if start != -1:
                        brace_count = 0
                        end = start
                        for i in range(start, len(content_str)):
                            if content_str[i] == '{':
                                brace_count += 1
                            elif content_str[i] == '}':
                                brace_count -= 1
                                if brace_count == 0:
                                    end = i
                                    break
                        if end > start:
                            try:
                                return json.loads(content_str[start:end + 1])
                            except:
                                pass
            continue
    
    # Method 6: Fix common JSON errors
    # Thử fix single quotes thành double quotes
    try:
        fixed = re.sub(r"'([^']*)':", r'"\1":', raw_output)
        fixed = re.sub(r":\s*'([^']*)'", r': "\1"', fixed)
        start = fixed.find("{")
        end = fixed.rfind("}")
        if start != -1 and end != -1:
            json_str = fixed[start:end + 1]
            return json.loads(json_str)
    except:
        pass
    
    return {}

INVALID_NAME_MARKERS = [
    "citation",
    "sciencedirect",
    "see discussions",
    "received",
    "issn",
    "open access",
    "arxiv",
    "copyright",
    "publisher",
    "journal",
]


def sanitize_metadata(
    ai_info: dict,
    paper_title: str,
    extracted_references: str,
    extracted_year: str,
    extracted_source: str
) -> Dict[str, str]:
    """Làm sạch và chuẩn hóa metadata trả về từ LLM"""

    info = ai_info.copy() if ai_info else {}

    # Name
    name = str(info.get("Name", "")).strip()
    if not name or any(marker in name.lower() for marker in INVALID_NAME_MARKERS):
        name = (paper_title or "Unknown Title").strip()
    else:
        if paper_title:
            similarity = SequenceMatcher(None, name.lower(), paper_title.lower()).ratio()
            if similarity < 0.5 or name.strip().lower() == paper_title.strip().lower():
                name = paper_title.strip()
    if not name:
        name = "Unknown Title"

    # Tag
    tag = info.get("Tag", "")
    if isinstance(tag, list):
        tag = ", ".join(str(t).strip() for t in tag if str(t).strip())
    tag = str(tag).strip()
    if not tag:
        tag = "Not specified"

    # Keywords
    keywords = info.get("KeyWord", "")
    if isinstance(keywords, list):
        keywords = ", ".join(str(k).strip() for k in keywords if str(k).strip())
    keywords = str(keywords).strip()
    if not keywords:
        keywords = "Not specified"

    # Description
    description = str(info.get("Description", "")).strip()
    if not description or "[insert" in description.lower() or len(description.split()) < 6:
        description = (
            f"Bài báo '{paper_title}' trình bày mục tiêu nghiên cứu, phương pháp triển khai và các "
            "đóng góp chính đối với lĩnh vực liên quan."
        )

    # Year
    year_raw = str(info.get("Year", "")).strip()
    match_year = re.search(r'(19|20)\d{2}', year_raw) if year_raw else None
    if match_year:
        year = match_year.group(0)
    elif extracted_year and re.fullmatch(r'(19|20)\d{2}', extracted_year):
        year = extracted_year
    else:
        year = "Unknown"

    # Source Type
    source = str(info.get("Source Type", "")).strip()
    if not source or "not found" in source.lower():
        source = extracted_source.strip() if extracted_source else "Not specified"

    # References
    references_field = info.get("References", "")
    references_list = []

    if isinstance(references_field, list):
        references_list.extend(references_field)
    elif references_field:
        references_list.extend(re.split(r';|\n|,', str(references_field)))

    if extracted_references:
        references_list.extend(re.split(r';|\n|,', extracted_references))

    cleaned_references = []
    seen_refs = set()
    for ref in references_list:
        ref = str(ref).strip()
        if not ref:
            continue
        if re.fullmatch(r'\[\d+\]', ref) or re.fullmatch(r'\d+\.?', ref):
            continue
        if len(ref) < 6:
            continue
        ref_lower = ref.lower()
        if any(marker in ref_lower for marker in ["equation", "figure", "table"]):
            continue
        if ref_lower in seen_refs:
            continue
        seen_refs.add(ref_lower)
        cleaned_references.append(ref)

    references = "; ".join(cleaned_references[:8]) if cleaned_references else "Not available"

    return {
        "Name": name,
        "Tag": tag,
        "KeyWord": keywords,
        "Description": description,
        "Year": year,
        "Source Type": source,
        "References": references,
    }

def extract_source_type_from_text(text: str) -> str:
    """Extract source type từ text"""
    source_patterns = [
        r'(IEEE\s+[^,\n]+)',
        r'(arXiv:\s*\d+\.\d+)',
        r'(ACM\s+[^,\n]+)',
        r'(arXiv\s+\d+\.\d+)',
        r'(doi:\s*[^\s]+)',
    ]
    
    for pattern in source_patterns:
        match = re.search(pattern, text[:3000], re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    return ""

def extract_title_from_filename(filename: str) -> Tuple[str, str]:
    """Extract Type và Name từ filename"""
    filename_no_ext = filename.rsplit('.', 1)[0]
    
    if " - " in filename_no_ext:
        parts = filename_no_ext.split(" - ", 1)
        ai_name = parts[0].strip()
        paper_title = parts[1].strip()
        doc_type = "P" if ai_name.startswith("P") else ai_name.split()[0] if ai_name.split() else "P"
    else:
        doc_type = "P"
        paper_title = filename_no_ext
    
    return doc_type, paper_title

def extract_sections_from_md(content: str) -> Dict[str, str]:
    """Extract sections từ Markdown content"""
    sections = {
        'abstract': '',
        'introduction': '',
        'conclusion': ''
    }
    
    # Tìm Abstract
    abstract_match = re.search(
        r'(?i)(?:abstract|summary)[:\s]*\n(.*?)(?=\n(?:introduction|1\.|background)|$)',
        content, re.DOTALL
    )
    if abstract_match:
        sections['abstract'] = abstract_match.group(1).strip()[:1000]
    
    # Tìm Introduction
    intro_match = re.search(
        r'(?i)(?:introduction|background)[:\s]*\n(.*?)(?=\n(?:method|2\.|related work)|$)',
        content, re.DOTALL
    )
    if intro_match:
        sections['introduction'] = intro_match.group(1).strip()[:1500]
    
    # Tìm Conclusion
    conclusion_match = re.search(
        r'(?i)(?:conclusion|concluding remarks|summary)[:\s]*\n(.*?)(?=\n(?:references|acknowledgment|$)|$)',
        content, re.DOTALL
    )
    if conclusion_match:
        sections['conclusion'] = conclusion_match.group(1).strip()[:1000]
    
    return sections

def extract_title_from_md(content: str) -> str:
    """Extract title từ đầu file MD"""
    lines = content.split('\n')
    invalid_markers = [
        'issn', 'isbn', 'doi', 'arxiv', 'copyright', '©',
        'xxx-x-xxxx', 'journal', 'conference', 'symposium',
        'proceedings', 'volume', 'issue', 'open access',
    ]
    def is_valid_title(candidate: str) -> bool:
        cand_lower = candidate.lower()
        if len(cand_lower) < 10:
            return False
        if any(marker in cand_lower for marker in invalid_markers):
            return False
        # bỏ dòng toàn chữ hoa + ký tự đặc biệt
        letters = re.sub(r'[^a-zA-Z]', '', candidate)
        if letters.isupper() and len(letters) > 8:
            return False
        return True

    for line in lines[:15]:
        line_stripped = line.strip()
        # Bỏ qua các dòng rỗng, markdown headers, và dòng quá ngắn
        if line_stripped and len(line_stripped) > 10:
            # Bỏ markdown header markers
            title = re.sub(r'^#+\s*', '', line_stripped)
            title = re.sub(r'\s+', ' ', title).strip()
            if is_valid_title(title):
                return title
    return ""

def filename_to_title(stem: str) -> str:
    """Chuyển tên file (không đuôi) thành tiêu đề đẹp, bỏ prefix như 'P -', 'A_xxx -'."""
    name = stem.replace('_', ' ').strip()
    # Bỏ mẫu 'X - Title' hoặc 'X_something - Title' ở đầu
    m = re.match(r'^[A-Za-z](?:\s*|_[^\-\s]+)\s*-\s*(.+)$', name)
    if m:
        name = m.group(1).strip()
    # Trường hợp còn sót: 'P-Title' hoặc 'P  -  Title'
    name = re.sub(r'^[A-Za-z]\s*-\s*', '', name)
    # Chuẩn hoá khoảng trắng
    name = re.sub(r'\s+', ' ', name).strip()
    return name

# ==================== MAIN PROCESSING ====================

def extract_metadata_from_md(
    md_path: Path,
    config: ModelConfig,
    rag_pipeline: SimpleRAGPipeline,
    reference_analyzer: ReferenceAnalyzer,
    app_config: dict,
    canonical_name: str,
    metadata_enricher: Optional[MetadataEnricher] = None
) -> Optional[Dict]:
    """
    Trích xuất metadata từ file MD - chỉ gửi phần quan trọng vào LLM
    """
    print(f"\n{'='*60}")
    print(f"📘 Processing: {md_path.name}")
    print(f"{'='*60}")
    
    try:
        # Đọc file MD
        print("📄 Reading Markdown file...")
        with open(md_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        original_length = len(content)
        print(f"📊 Original file size: {original_length} characters")
        
        # Preprocessing với TextPreprocessor (từ ScholarLens)
        print("🧹 Cleaning text (removing images, tables, URLs, headers/footers)...")
        preprocessor = TextPreprocessor()
        
        if app_config.get("normalize_utf8", True):
            content = preprocessor.normalize_utf8(content)
        
        if app_config.get("remove_images", True) or app_config.get("remove_tables", True):
            content = preprocessor.clean_text(
                content,
                remove_images=app_config.get("remove_images", True),
                remove_tables=app_config.get("remove_tables", True),
                remove_urls=app_config.get("remove_urls", True),
                remove_headers_footers=app_config.get("remove_headers_footers", True)
            )
        elif app_config.get("remove_urls", True):
            content = preprocessor.remove_urls_and_dois(content)
        
        cleaned_length = len(content)
        reduction = original_length - cleaned_length
        reduction_pct = (reduction / original_length * 100) if original_length > 0 else 0
        print(f"✅ Cleaned: {cleaned_length} characters (reduced {reduction} chars, {reduction_pct:.1f}%)")
        
        # Extract sections
        print("📑 Extracting sections...")
        sections = extract_sections_from_md(content)
        
        # Extract title
        paper_title = extract_title_from_md(content)
        if not paper_title:
            _, paper_title = extract_title_from_filename(md_path.name)
        
        print(f"📝 Title: {paper_title[:80]}...")
        
        # Extract references
        references_str = ""
        if app_config.get("extract_references", True):
            print("🔗 Extracting references...")
            try:
                top_references = reference_analyzer.get_most_cited_references(content, limit=5)
                if top_references:
                    ref_list = []
                    for ref in top_references:
                        if 'title' in ref:
                            ref_list.append(ref['title'])
                        elif 'raw_citation' in ref:
                            ref_list.append(ref['raw_citation'])
                    references_str = ", ".join(ref_list[:5])
                    print(f"✅ Found {len(top_references)} references")
            except Exception as e:
                print(f"⚠️ Warning: Could not extract references: {e}")
        
        # Extract year và source từ text
        print("📅 Extracting metadata...")
        year = extract_year_from_text(content)
        source_type = extract_source_type_from_text(content)
        
        # Extract Type từ filename
        doc_type, _ = extract_title_from_filename(md_path.name)
        
        # Nội dung gửi vào LLM: ưu tiên full text để mô tả bao quát nếu bật cấu hình
        max_length = app_config.get("max_summary_length", 6000)
        use_full_for_description = app_config.get("description_use_full_text", False)

        if use_full_for_description:
            # Gửi nội dung đầy đủ đã làm sạch với ngưỡng an toàn
            full_limit = max_length if max_length > 0 else 20000
            key_content = content[:full_limit]
        else:
            # Gửi phần quan trọng để tiết kiệm token
            if app_config.get("split_by_markdown_headers", True):
                # Sử dụng phương pháp chia theo Markdown headers
                key_content = preprocessor.get_important_sections(content, max_length=max_length)
            else:
                # Phương pháp cũ: lấy từ sections đã extract
                abstract_text = sections.get('abstract', '')[:800]
                intro_text = sections.get('introduction', '')[:1000]
                conclusion_text = sections.get('conclusion', '')[:800]
                key_content = f"{abstract_text}\n\n{intro_text}\n\n{conclusion_text}".strip()
                
                if len(key_content) > max_length:
                    key_content = key_content[:max_length]
        
        total_length = len(content)
        final_length = len(key_content)
        print(f"📊 Sending {final_length} chars to LLM (vs {total_length} chars total)")
        print(f"💰 Token savings: ~{total_length - final_length} chars ({100*(total_length-final_length)//total_length if total_length > 0 else 0}%)")
        
        # Tạo prompt (yêu cầu mô tả chi tiết, phân biệt từng bài)
        prompt = f"""You are a professional research analyst.
Extract and summarize detailed metadata from the following academic markdown document.

IMPORTANT: 
- Return ONLY valid JSON, no additional text, no markdown code blocks, no explanations.
- ALL fields MUST be filled. Do NOT leave any field empty (use reasonable values if information is not available).
- "Name" MUST đúng với tiêu đề bài báo thực tế. Nếu không chắc chắn, sử dụng giá trị trong `Paper Title`. Tuyệt đối không trả về tên publisher (ví dụ: ScienceDirect, Citation, Received...).
- "Tag" và "KeyWord" phải chứa ít nhất 2 mục, mô tả đúng chủ đề kỹ thuật.
- "References" phải liệt kê tên bài báo hoặc tác giả chính, bỏ các ký hiệu như [1], (a), hoặc số nguyên đơn lẻ.
- Description MUST be 5–7 sentences in English, specific and distinctive, clearly stating: (1) Problem/issue addressed; (2) Method/technical approach (model/algorithm/procedure, name the model/algorithm if available); (3) Data/experimental setup or evaluation environment; (4) Main quantitative results with at least 1 number/metric (e.g., accuracy, F1, BLEU, latency, throughput, energy, parameter count), or write "Not specified" if unavailable; (5) Novel contributions/differences compared to related work (name baseline/method group if available); (6) Limitations/assumptions; (7) Practical applications/impact if any. Avoid generic descriptions and clichéd phrases.
  - REQUIRED: Avoid clichéd phrases like "this paper presents", "we propose" without specific details; instead name specific entities (model/algorithm/dataset/metric).
- Không trả về placeholder như "[insert ...]", "Not found - please extract...".

Required JSON format:
{{
  "No": 1,
  "Type": "P",
  "Name": "Full paper title here",
  "Tag": "Domain1, Domain2",
  "KeyWord": "keyword1, keyword2, keyword3, keyword4, keyword5",
  "Description": "Summary in 5–7 sentences in English, clearly stating: problem, method (name model/algorithm if available), data/experiments, 1–2 quantitative results (e.g., accuracy/F1/BLEU/latency), distinctive contributions (compared to related baselines), limitations/assumptions, and applications if any",
  "Year": "2024",
  "Source Type": "IEEE Transactions on Mobile Computing",
  "References": "Reference1, Reference2",
  "Note": "Ghi chú nổi bật hoặc để trống"
}}

Field descriptions (ALL FIELDS REQUIRED):
- **No**: STT của paper (bắt đầu từ 1)
- **Type**: Loại tài liệu - "P" cho bài báo, "A_ABC" cho AI + tên AI
- **Name**: Tên đầy đủ của paper (title) - REQUIRED (phải khớp với tiêu đề thật, không dùng tên nhà xuất bản)
- **Tag**: Các domain nghiên cứu chính, phân cách bằng dấu phẩy (ví dụ: "Edge Computing, Federated Learning") - REQUIRED
- **KeyWord**: 5–7 từ khóa kỹ thuật cụ thể, phân cách bằng dấu phẩy - REQUIRED
- **Description**: Write 5–7 sentences, detailed and coherent, in English; MUST NOT contain URLs/citations like [1], (2017) - REQUIRED, MUST NOT BE EMPTY. Prioritize naming specific entities (model, dataset, metric) and at least 1 number if available.

For the Description field, follow this exact instruction (write in English):
You are a research summarization expert. Create a 5–7 sentence description, readable yet rich in technical details, in this order:
1) Problem and context/motivation; 2) Approach or algorithm/model/key technique (name if available); 3) Data/experimental setup or evaluation environment; 4) Quantitative results/key metrics and improvement levels (at least one specific number); 5) Novel contributions/differences compared to related work (name baseline/method group if available); 6) Limitations or assumptions; 7) Practical applications/impact (if any). If information is missing, write "Not specified" for that item.
Absolutely avoid generic opening phrases. Prioritize naming specific entities (model, dataset, metric) and concrete numbers.
- **Year**: Năm xuất bản hoặc năm nghiên cứu (string, ví dụ: "2024"). If not found, use "Unknown" or estimate from context - REQUIRED
- **Source Type**: Nguồn chi tiết (ví dụ: "IEEE Transactions on Mobile Computing", "ACM CCS 2024", "arXiv:2312.12345") - REQUIRED
- **References**: Danh sách các paper được trích dẫn hoặc link DOI/arXiv, phân cách bằng dấu phẩy. Nếu chỉ có numbering/thứ tự, hãy chuyển thành tiêu đề/tác giả tương ứng. If not found, use "Not available" - REQUIRED
- **Note**: Ghi chú nổi bật: insight đặc biệt, limitation, hoặc lý do relevance cao/thấp. Can be empty string "" if nothing notable

Paper Title: {paper_title}

TEXT (Abstract/Introduction/Conclusion đã làm sạch):
{key_content}

Extracted References: {references_str}
Extracted Year: {year if year else 'Not found - please extract from content'}
Extracted Source: {source_type if source_type else 'Not found - please extract from content'}

CRITICAL: Fill ALL fields. Description must be 5–7 sentences in English following the required structure and contain at least 1 named entity or specific number if available. Year must be extracted or estimated. If uncertain about information, make reasonable inferences (do not leave empty).

Return ONLY the JSON object, nothing else.
"""
        
        # Gọi LLM để trích xuất metadata
        print("🤖 Calling AI to extract metadata...")
        try:
            # Include file path in cache key to prevent cache reuse when file is deleted
            response = rag_pipeline.call_llm(prompt, file_path=str(md_path))
            raw_output = str(response)
            
            # Log response (full response, không cắt)
            with open(LOG_PATH, "a", encoding="utf-8") as log:
                log.write(f"\n\n{'='*60}\n")
                log.write(f"File: {md_path.name}\n")
                log.write(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                log.write(f"Content length sent: {len(key_content)} chars\n")
                log.write(f"Response length: {len(raw_output)} chars\n")
                log.write(f"{'='*60}\n")
                log.write(f"Full Response:\n{raw_output}\n")
                log.write(f"{'='*60}\n")
            
            # Extract JSON từ response với parsing tốt hơn
            ai_info = extract_json_from_response(raw_output)
            
            # Debug: Log parsed JSON để kiểm tra
            if ai_info:
                print(f"   Parsed fields: Tag='{ai_info.get('Tag', '')[:50]}', KeyWord='{ai_info.get('KeyWord', '')[:50]}', Description='{ai_info.get('Description', '')[:50]}'")
            
            if not ai_info:
                print("⚠️ Warning: Could not parse JSON from LLM response")
                print(f"   Response length: {len(raw_output)} chars")
                print(f"   Raw response preview (first 300 chars): {raw_output[:300]}...")
                if len(raw_output) > 300:
                    print(f"   ... (truncated, see full response in {LOG_PATH})")
                # Thử parse lại với các phương pháp khác
                print("   Attempting alternative parsing methods...")
                # Method: Tìm JSON object đơn giản
                if raw_output.strip().startswith("{"):
                    try:
                        # Thử parse trực tiếp
                        ai_info = json.loads(raw_output.strip())
                        print("   ✅ Successfully parsed with direct JSON.loads()")
                    except:
                        pass
                ai_info = ai_info if ai_info else {}
            else:
                print("✅ Metadata extracted successfully")
            
        except Exception as e:
            print(f"⚠️ Error extracting metadata with LLM: {e}")
            import traceback
            traceback.print_exc()
            ai_info = {}
        
        sanitized = sanitize_metadata(ai_info, paper_title, references_str, year, source_type)

        # Debug: Log ai_info để kiểm tra
        if ai_info:
            print(f"   AI Info keys: {list(ai_info.keys())}")
            print(f"   Raw Name from AI: '{ai_info.get('Name', '')}'")
            print(f"   Raw Tag from AI: '{ai_info.get('Tag', '')}'")
            print(f"   Raw KeyWord from AI: '{ai_info.get('KeyWord', '')}'")
        print(f"   ✅ Final Name: '{sanitized['Name']}'")
        print(f"   ✅ Final Tag: '{sanitized['Tag']}'")
        print(f"   ✅ Final KeyWord: '{sanitized['KeyWord']}'")

        final_name = filename_to_title(canonical_name) or sanitized["Name"]
        final_tag = sanitized["Tag"]
        final_keywords = sanitized["KeyWord"]
        final_year = sanitized["Year"]
        final_source = sanitized["Source Type"]
        description = sanitized["Description"]
        final_references = sanitized["References"]

        if description:
            # Làm sạch citation/URL và khoảng trắng thừa, tránh lẫn nội dung thô
            description = re.sub(r"https?://\S+", "", description)
            description = re.sub(r"\[(?:\d+[ ,;-]*)+\]", "", description)  # [1], [1-7]
            description = re.sub(r"\((?:\d{4}|[A-Za-z]\w?)\)", "", description)  # (2017), (a)
            description = re.sub(r"\s+", " ", description).strip()
            # Giới hạn độ dài để gọn gàng (dài nhưng không tràn)
            if len(description) > 900:
                description = description[:900].rsplit(".", 1)[0] + "."

        # Heuristic: nếu mô tả còn chung chung → gọi LLM refine để thêm chi tiết cụ thể
        def _looks_generic(text: str) -> bool:
            if not text:
                return True
            generic_phrases = [
                "bài báo này trình bày",
                "chúng tôi đề xuất",
                "một phương pháp mới",
                "được áp dụng rộng rãi",
                "mang lại hiệu quả",
                "nâng cao hiệu suất",
            ]
            if any(p in text.lower() for p in generic_phrases):
                return True
            has_number = bool(re.search(r"\d", text))
            metric_markers = ["accuracy", "f1", "bleu", "rouge", "latency", "throughput", "energy", "params", "auroc", "map"]
            has_metric = any(m in text.lower() for m in metric_markers)
            # Nếu không có số cũng không có metric, khả năng chung chung cao
            return not (has_number or has_metric)

        def _refine_description(current_desc: str, context_text: str, title_text: str) -> str:
            try:
                refine_prompt = f"""
You are a technical editor. Rewrite the research description in English (5–7 sentences), specific, distinctive and rich in technical details, based on the following content. REQUIRED:
- Clearly state: (1) problem/context; (2) method/key technique (name if available); (3) data/experimental setup; (4) 1–2 quantitative results with numbers/metrics; (5) distinctive contributions compared to baseline/related work; (6) limitations/assumptions; (7) applications if any.
- Avoid clichéd phrases (e.g., "this paper presents", "we propose") without specific details following.
- Prioritize naming specific entities (model, dataset, metric) if found.

Title: {title_text}
Original content (cleaned):
{context_text[:3000]}

Current description (needs sharpening, replace entirely):
{current_desc}

Return ONLY a 5–7 sentence paragraph in English, no additional explanations.
"""
                refined = rag_pipeline.call_llm(refine_prompt, file_path=str(md_path))
                refined_str = str(refined).strip()
                # Làm sạch tương tự
                refined_str = re.sub(r"https?://\S+", "", refined_str)
                refined_str = re.sub(r"\[(?:\d+[ ,;-]*)+\]", "", refined_str)
                refined_str = re.sub(r"\((?:\d{4}|[A-Za-z]\w?)\)", "", refined_str)
                refined_str = re.sub(r"\s+", " ", refined_str).strip()
                return refined_str if len(refined_str.split()) > 12 else current_desc
            except Exception:
                return current_desc

        if _looks_generic(description):
            improved = _refine_description(description, key_content, paper_title)
            if improved and improved != description:
                description = improved
        
        # Advanced analysis: Novelty & Research Gaps (nếu enabled)
        novelty_analysis = ""
        research_gaps = ""
        if app_config.get("analyze_novelty", False):
            try:
                print("🔍 Analyzing novelty...")
                novelty_analysis = rag_pipeline.analyze_novelty(key_content)
            except Exception as e:
                print(f"⚠️ Warning: Could not analyze novelty: {e}")
        
        if app_config.get("identify_research_gaps", False):
            try:
                print("🔍 Identifying research gaps...")
                research_gaps = rag_pipeline.identify_research_gaps(key_content)
            except Exception as e:
                print(f"⚠️ Warning: Could not identify research gaps: {e}")
        
        # Combine Note với novelty và gaps
        note_parts = []
        if ai_info.get("Note", ""):
            note_parts.append(ai_info.get("Note", ""))
        if novelty_analysis:
            note_parts.append(f"Novelty: {novelty_analysis}")
        if research_gaps:
            note_parts.append(f"Research Gaps: {research_gaps}")
        
        combined_note = "\n\n".join(note_parts) if note_parts else ""
        
        metadata = {
            "No": 0,
            "Type": doc_type,
            "Name": final_name,
            "Tag": final_tag,
            "KeyWord": final_keywords,
            "Description": description,
            "Year": final_year,
            "Source Type": final_source,
            "References": final_references,
            "Note": combined_note
        }

        if metadata_enricher:
            enriched = metadata_enricher.enrich(metadata)
            if enriched:
                for key in metadata.keys():
                    metadata[key] = enriched.get(key, metadata[key])

        return metadata
        
    except Exception as e:
        print(f"❌ Error processing {md_path.name}: {e}")
        import traceback
        traceback.print_exc()
        return None

def process_md_files_batch():
    """Xử lý batch các file MD"""
    
    print("=" * 60)
    print("ToolSub_V2 - Optimized MD Metadata Extraction")
    print("=" * 60)
    
    # Load cấu hình trước
    app_config = load_config()
    
    # Load API key cho provider đã chọn
    model_provider = app_config.get("model_provider", "openai")
    
    # Kiểm tra Ollama server nếu dùng Ollama
    if model_provider.lower() == "ollama":
        print("🔍 Checking Ollama server...")
        try:
            import requests
            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            if response.status_code == 200:
                print("✅ Ollama server is running")
            else:
                print("⚠️ Warning: Ollama server returned unexpected status")
        except requests.exceptions.ConnectionError:
            print("\n❌ ERROR: Ollama server is not running!")
            print("\nVui lòng:")
            print("  1. Khởi động Ollama server:")
            print("     - Windows: Mở Ollama app hoặc chạy 'ollama serve' trong terminal")
            print("     - Linux/Mac: Chạy 'ollama serve' trong terminal")
            print("  2. Kiểm tra Ollama đang chạy:")
            print("     - Mở browser: http://localhost:11434")
            print("     - Hoặc chạy: python check_ollama.py")
            print("\nSau khi Ollama đã chạy, hãy chạy lại script này.")
            return
        except Exception as e:
            print(f"⚠️ Warning: Could not check Ollama server: {e}")
            print("   Continuing anyway, but may fail if Ollama is not running...")
        print("✅ Using Ollama (local) - No API key needed")
    else:
        # Ollama không cần API key, các provider khác cần
        api_key = load_api_key(model_provider)
        if not api_key or api_key == "ollama_no_key_needed":
            print(f"\n❌ Không tìm thấy API key cho {model_provider}!")
            print("Vui lòng:")
            print(f"  1. Set environment variable: {model_provider.upper()}_API_KEY=your_key")
            print(f"  2. Hoặc tạo file .env với: {model_provider.upper()}_API_KEY=your_key")
            print(f"  3. Hoặc tạo file config.json với: {{\"{model_provider}_api_key\": \"your_key\"}}")
            print("\nCác providers hỗ trợ:")
            print("  - openai: GPT-4o, GPT-4o-mini, GPT-3.5-turbo")
            print("  - anthropic: Claude 3 Opus, Sonnet, Haiku")
            print("  - google: Gemini Pro, Gemini 1.5 Pro")
            print("  - ollama: Local models (Llama, Mistral, etc.) - KHÔNG CẦN API KEY")
            return
    
    # Khởi tạo config
    config = ModelConfig()
    config.model_provider = app_config.get("model_provider", "openai")
    config.llm_model = app_config.get("llm_model", "gpt-4o-mini")
    config.temperature = app_config.get("temperature", 0.2)
    config.max_tokens = app_config.get("max_tokens", 2048)
    
    # Ollama settings
    if config.model_provider.lower() == "ollama":
        config.ollama_base_url = app_config.get("ollama_base_url", "http://localhost:11434")
    
    # Load API keys cho tất cả providers (để có thể switch)
    config.openai_api_key = load_api_key("openai")
    config.anthropic_api_key = load_api_key("anthropic")
    config.google_api_key = load_api_key("google")
    
    # Khởi tạo components
    print("\n🔧 Initializing components...")
    try:
        reference_analyzer = ReferenceAnalyzer()
        use_cache = app_config.get("use_cache", True)
        rag_pipeline = SimpleRAGPipeline(config, use_cache=use_cache)
        enrich_enabled = any([
            app_config.get("enrich_with_crossref", False),
            app_config.get("enrich_with_semantic_scholar", False),
            app_config.get("enrich_with_scimago", False)
        ])
        metadata_enricher = MetadataEnricher(app_config) if enrich_enabled else None
        print("✅ Components initialized successfully")
        if use_cache:
            print("💾 Caching enabled (cache directory: .cache/toolsub_v2)")
    except Exception as e:
        print(f"❌ Error initializing components: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Đọc CSV hiện có
    data = []
    if CSV_OUTPUT.exists():
        try:
            df_existing = pd.read_csv(CSV_OUTPUT)
            data = df_existing.to_dict("records")
            print(f"📊 Loaded {len(data)} existing records from CSV")
        except Exception as e:
            print(f"⚠️ Warning: Could not read existing CSV: {e}")
    
    # Lấy danh sách MD files
    md_files = list(MD_DIR.glob("*.md"))
    
    if not md_files:
        print(f"\n❌ Không tìm thấy file MD nào trong {MD_DIR}")
        return
    
    print(f"\n📚 Found {len(md_files)} MD files")
    
    # Xử lý từng file
    desired_columns = ["No", "Type", "Name", "Tag", "KeyWord", "Description", "Year", "Source Type", "References", "Note"]
    start_no = len(data) + 1
    existing_names = set()
    for row in data:
        name_val = str(row.get("Name", "")).strip().lower()
        if name_val:
            existing_names.add(name_val)
    processed_count = 0
    error_count = 0
    
    for idx, md_path in enumerate(md_files, start=start_no):
        print(f"\n[{idx - start_no + 1}/{len(md_files)}]")
        
        canonical_name = filename_to_title(md_path.stem)
        canonical_key = canonical_name.lower()
        if canonical_key in existing_names:
            print(f"⏭️  Bỏ qua {md_path.name} (đã có trong CSV)")
            continue

        metadata = extract_metadata_from_md(
            md_path, config, rag_pipeline, reference_analyzer, app_config, canonical_name, metadata_enricher
        )
        
        if metadata:
            metadata["No"] = idx
            data.append(metadata)
            existing_names.add(canonical_key)
            processed_count += 1
            
            # Lưu CSV sau mỗi file
            try:
                df = pd.DataFrame(data)
                for col in desired_columns:
                    if col not in df.columns:
                        df[col] = ""
                df = df.drop_duplicates(subset=["Name"], keep="last")
                df = df[desired_columns]
                df.to_csv(CSV_OUTPUT, index=False, encoding="utf-8-sig")
                print(f"✅ Saved → CSV updated ({processed_count} files processed)")
            except Exception as e:
                print(f"⚠️ Warning: Could not save CSV: {e}")
        else:
            error_count += 1
            print(f"⚠️ Skipped due to error")
        
        # Delay để tránh rate limit
        if idx < len(md_files) + start_no - 1:
            delay = app_config.get("delay_between_files", 15)
            print(f"⏳ Waiting {delay} seconds before next file...")
            time.sleep(delay)
    
    # Tổng kết
    print("\n" + "=" * 60)
    print("🎯 Hoàn tất!")
    print("=" * 60)
    print(f"✅ Đã xử lý thành công: {processed_count} files")
    if error_count > 0:
        print(f"⚠️ Lỗi: {error_count} files")
    print(f"\n📄 CSV output: {CSV_OUTPUT}")
    print(f"📝 Log file: {LOG_PATH}")

if __name__ == "__main__":
    process_md_files_batch()
