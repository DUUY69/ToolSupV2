# 📚 ToolSub_V2 - Hệ Thống Xử Lý Papers Tự Động

> **💡 Lưu ý quan trọng**: ToolSub_V2 **mặc định sử dụng Ollama (miễn phí, local)** - không cần API key! Chỉ cần cài Ollama và download model.

## 📋 Tổng Quan

**ToolSub_V2** là hệ thống tự động xử lý papers học thuật, trích xuất metadata và xuất ra CSV/Excel. Tích hợp các tính năng từ **Tool_suppost** và **ScholarLens** với tối ưu token và hỗ trợ nhiều AI providers.

### Tính năng chính:
- ✅ **Xử lý PDF/MD**: Tự động convert PDF → MD và xử lý
- ✅ **Trích xuất metadata**: Title, Tags, Keywords, Description, Year, Source, References, Notes
- ✅ **Multi-AI Support**: Ollama (miễn phí), OpenAI, Anthropic, Google
- ✅ **Caching System**: Giảm chi phí API, tăng tốc độ
- ✅ **Advanced Analysis**: Novelty, Research Gaps (optional)
- ✅ **Academic APIs**: Tìm kiếm và download papers từ arXiv/Semantic Scholar
- ✅ **Token Optimization**: Chỉ gửi phần quan trọng vào LLM (tiết kiệm ~94%)

---

## 🚀 Quick Start

### 1️⃣ Cài đặt Dependencies

```bash
# Cài đặt Python packages
pip install -r requirements.txt
```

### 2️⃣ Cài đặt Ollama (Miễn phí - Mặc định)

```bash
# Download Ollama từ: https://ollama.ai
# Sau đó download model
ollama pull llama3

# Kiểm tra model đã download
ollama list
```

**Không cần API key!** Ollama chạy local trên máy của bạn.

### 3️⃣ Đặt Files

**Cách 1: Sử dụng Folder_Download (Khuyến nghị)**
- Đặt file **PDF** hoặc **MD** vào `Folder_Download/`
- Chạy `process_downloads.bat` hoặc `python process_downloads.py`
- PDF sẽ tự động convert sang MD và chuyển vào `Folder_MD/`
- MD sẽ chuyển trực tiếp vào `Folder_MD/`

**Cách 2: Đặt trực tiếp vào Folder_MD**
- Đặt các file `.md` trực tiếp vào `Folder_MD/`

### 4️⃣ Chạy Workflow

```bash
# Chạy toàn bộ workflow
python run_workflow.py
# Hoặc double-click: run_workflow.bat
```

**Workflow tự động:**
1. Xử lý downloads (nếu có file trong `Folder_Download/`)
2. Xử lý MD files từ `Folder_MD/` → CSV
3. Chuyển CSV → Excel

### 5️⃣ Kết quả

- **CSV**: `Folder_CSV/AI_Metadata.csv`
- **Excel**: `Folder_Excel/AI_Metadata.xlsx`

---

## 📁 Cấu Trúc Thư Mục

```
ToolSub_V2/
├── Folder_Download/          # Đặt PDF/MD files ở đây (download papers)
├── Folder_MD/                # MD files đã sẵn sàng xử lý
├── Folder_CSV/               # CSV output
├── Folder_Excel/             # Excel output
├── lib/                      # Thư viện độc lập
│   ├── config.py            # ModelConfig
│   ├── reference_analyzer.py # Trích xuất references
│   ├── rag_simple.py        # Simple LLM pipeline
│   ├── text_preprocessor.py # Text cleaning
│   ├── caching.py           # Caching system
│   ├── academic_apis.py     # arXiv/Semantic Scholar APIs
│   └── pdf_to_md.py         # PDF → MD converter
├── main.py                   # Script chính xử lý MD
├── process_downloads.py      # Xử lý downloads (PDF → MD)
├── convert_to_excel.py       # Chuyển CSV → Excel
├── run_workflow.py           # Workflow tự động
├── config.json               # File cấu hình
└── requirements.txt          # Dependencies
```

---

## ⚙️ Cấu Hình

### File `config.json`

```json
{
  "model_provider": "ollama",        // "ollama", "openai", "anthropic", "google"
  "llm_model": "llama3",             // Model name
  "ollama_base_url": "http://localhost:11434",
  "temperature": 0.2,
  "max_tokens": 2048,
  "delay_between_files": 15,
  "max_summary_length": 3000,        // Chỉ gửi 3000 chars vào LLM
  "use_cache": true,                 // Cache LLM responses
  "cache_expiration": 3600,          // 1 hour
  "analyze_novelty": false,          // Phân tích tính mới (optional)
  "identify_research_gaps": false,   // Tìm research gaps (optional)
  "extract_references": true,
  "extract_sections": true,
  "remove_images": true,
  "remove_tables": true,
  "remove_urls": true,
  "remove_headers_footers": true,
  "normalize_utf8": true,
  "split_by_markdown_headers": true
}
```

---

## 🔄 Chuyển Đổi AI Provider

### Mặc định: Ollama (Miễn phí)

```json
{
  "model_provider": "ollama",
  "llm_model": "llama3"
}
```

**Yêu cầu:**
- Cài Ollama: https://ollama.ai
- Download model: `ollama pull llama3`
- Không cần API key

### Khi có kinh phí: Chuyển sang AI tính phí

**OpenAI:**
```json
{
  "model_provider": "openai",
  "llm_model": "gpt-4o-mini",
  "openai_api_key": "sk-..."
}
```
- Chi phí: ~$0.15-0.60 / 1M tokens
- Lấy API key: https://platform.openai.com/api-keys

**Anthropic:**
```json
{
  "model_provider": "anthropic",
  "llm_model": "claude-3-haiku-20240307",
  "anthropic_api_key": "sk-ant-..."
}
```
- Chi phí: ~$3-15 / 1M tokens
- Lấy API key: https://console.anthropic.com/

**Google:**
```json
{
  "model_provider": "google",
  "llm_model": "gemini-pro",
  "google_api_key": "..."
}
```
- Chi phí: ~$0.35-7 / 1M tokens
- Lấy API key: https://makersuite.google.com/app/apikey

### So sánh chi phí (100 papers):

| Provider | Model | Chi phí ước tính | Tốc độ | Chất lượng |
|----------|-------|------------------|--------|------------|
| **Ollama** | llama3 | **$0** | Chậm (local) | ⭐⭐⭐ |
| OpenAI | gpt-4o-mini | ~$1-3 | Nhanh | ⭐⭐⭐⭐ |
| OpenAI | gpt-4o | ~$5-15 | Nhanh | ⭐⭐⭐⭐⭐ |
| Anthropic | claude-3-haiku | ~$3-10 | Nhanh | ⭐⭐⭐⭐ |
| Anthropic | claude-3-opus | ~$15-50 | Nhanh | ⭐⭐⭐⭐⭐ |

**Lưu ý**: Chi phí phụ thuộc vào số tokens. Caching giúp giảm chi phí đáng kể!

---

## 🔧 Các Lệnh Nhanh

| Lệnh | Mô tả |
|------|-------|
| `run_workflow.bat` | Chạy toàn bộ workflow (Downloads → MD → CSV → Excel) |
| `process_downloads.bat` | Xử lý downloads (PDF → MD, chuyển vào Folder_MD) |
| `process_pdfs.bat` | Chỉ xử lý MD → CSV |
| `convert_excel.bat` | Chỉ chuyển CSV → Excel |

---

## 📊 Flow Phân Tích Một Bài Báo

### 10 Bước Chính:

1. **Đọc file MD** → Đọc toàn bộ nội dung
2. **Preprocessing** → Làm sạch text (xóa images, tables, URLs, headers/footers, chuẩn hóa UTF-8)
3. **Extract sections** → Lấy Abstract, Introduction, Conclusion
4. **Extract references** → Lấy top 5 references được trích dẫn
5. **Build key content** → Chỉ lấy ~3,000 ký tự quan trọng (thay vì 50,000+)
6. **Tạo prompt** → Prompt có cấu trúc cho LLM
7. **Gọi LLM** → Gửi key content vào AI (với caching)
8. **Parse JSON** → Trích xuất metadata từ response
9. **Chuẩn hóa dữ liệu** → Merge với metadata đã extract
10. **Lưu CSV** → Append vào `AI_Metadata.csv`

### Token Optimization:

- **Trước**: 50,000+ ký tự (toàn bộ bài báo) → ~12,500 tokens
- **Sau**: ~3,000 ký tự (chỉ phần quan trọng) → ~750 tokens
- **Tiết kiệm**: ~94% token! 💰

---

## 🚀 Tính Năng Nâng Cao

### 1. Caching System 💾

**Mục đích**: Cache LLM responses để tránh gọi lại cùng prompt

**Cấu hình**:
```json
{
  "use_cache": true,
  "cache_expiration": 3600  // 1 hour
}
```

**Lợi ích**:
- ✅ Giảm chi phí API (không gọi lại cùng prompt)
- ✅ Tăng tốc độ (đọc từ cache nhanh hơn)
- ✅ Cache directory: `.cache/toolsub_v2/`

### 2. Novelty Analysis 🔍

**Mục đích**: Phân tích tính mới của paper

**Cấu hình**:
```json
{
  "analyze_novelty": true
}
```

**Output**: Thêm vào field `Note` trong metadata

### 3. Research Gaps Identification 🔍

**Mục đích**: Xác định research gaps và future work

**Cấu hình**:
```json
{
  "identify_research_gaps": true
}
```

**Output**: Thêm vào field `Note` trong metadata

### 4. Academic APIs 📚

**Module**: `lib/academic_apis.py`

**Tính năng**:
- Tìm kiếm arXiv
- Tìm kiếm Semantic Scholar
- Download PDF từ arXiv
- Lấy paper details

**Sử dụng**:
```python
from lib.academic_apis import AcademicAPIs

api = AcademicAPIs()
papers = api.search_arxiv("federated learning", max_results=10)
pdf = api.download_arxiv_paper("2312.12345")
```

---

## 📝 Format Tên File

- **Paper**: `P - Tên Paper.md`
- **AI Paper**: `A_TênAI - Tên Paper.md`

**Ví dụ**:
- `P - Federated Learning on Edge.md`
- `A_GPT - Large Language Models.md`

---

## 💡 Tips & Best Practices

### Tiết kiệm chi phí:
1. ✅ **Dùng Ollama** khi không có kinh phí
2. ✅ **Bật caching** (`use_cache: true`)
3. ✅ **Giảm `max_summary_length`** nếu cần (mặc định 3000)
4. ✅ **Tắt novelty/gaps** nếu không cần (`analyze_novelty: false`)

### Tăng chất lượng:
1. ✅ **Bật novelty/gaps** khi có kinh phí
2. ✅ **Dùng model tốt hơn** (gpt-4o, claude-3-opus)
3. ✅ **Tăng `max_summary_length`** nếu cần

### Tăng tốc độ:
1. ✅ **Bật caching**
2. ✅ **Dùng AI tính phí** (nhanh hơn Ollama)
3. ✅ **Giảm `delay_between_files`** nếu không bị rate limit

---

## 🔧 Troubleshooting

### Ollama không hoạt động:
```bash
# Kiểm tra Ollama đang chạy
ollama list

# Kiểm tra model đã download
ollama list

# Test model
ollama run llama3 "Hello"
```

### API key không hoạt động:
1. Kiểm tra API key có đúng không
2. Kiểm tra có đủ credit/quota không
3. Kiểm tra network connection
4. Xem log trong `Folder_CSV/response_log.txt`

### PDF không convert được:
1. Kiểm tra đã cài `pymupdf` chưa: `pip install pymupdf`
2. Kiểm tra PDF có bị lỗi không
3. Thử convert thủ công: `python -c "from lib.pdf_to_md import convert_pdf_to_md; from pathlib import Path; convert_pdf_to_md(Path('test.pdf'))"`

### Cache không hoạt động:
1. Kiểm tra `use_cache: true` trong config.json
2. Kiểm tra quyền ghi vào `.cache/toolsub_v2/`
3. Xem log để biết cache hit/miss

---

## 📚 Metadata Output

### CSV Columns:

| Column | Mô tả |
|--------|-------|
| **No** | STT tự động tăng |
| **Type** | Loại tài liệu (P = Paper, A_ABC = AI + tên AI) |
| **Name** | Tên đầy đủ của paper |
| **Tag** | Các domain nghiên cứu chính (phân cách bằng dấu phẩy) |
| **KeyWord** | 5-7 từ khóa kỹ thuật (phân cách bằng dấu phẩy) |
| **Description** | Tóm tắt 2-3 câu (tiếng Việt) |
| **Year** | Năm xuất bản |
| **Source Type** | Nguồn chi tiết (IEEE, ACM, arXiv, etc.) |
| **References** | Danh sách paper được trích dẫn |
| **Note** | Ghi chú nổi bật (novelty, research gaps, etc.) |

---

## 🎯 Workflow Hoàn Chỉnh

```
1. Download papers (PDF/MD) → Folder_Download/
2. Chạy process_downloads.py → PDF → MD → Folder_MD/
3. Chạy main.py → MD → Metadata → CSV
4. Chạy convert_to_excel.py → CSV → Excel
```

**Hoặc chạy tất cả một lần:**
```bash
python run_workflow.py
```

---

## 📦 Dependencies

Xem `requirements.txt`:
- `langchain`, `langchain-ollama` (LLM)
- `pandas`, `openpyxl` (CSV/Excel)
- `pymupdf` (PDF processing)
- `requests` (Academic APIs)

---

## 🎉 Kết Luận

ToolSub_V2 là hệ thống hoàn chỉnh để xử lý papers học thuật:

- ✅ **Miễn phí**: Dùng Ollama (local)
- ✅ **Linh hoạt**: Dễ dàng chuyển sang AI tính phí
- ✅ **Tối ưu**: Tiết kiệm ~94% token
- ✅ **Tự động**: Workflow hoàn toàn tự động
- ✅ **Phong phú**: Metadata đầy đủ với novelty/gaps

**Chúc bạn sử dụng hiệu quả!** 🚀

---

**Tác giả**: ToolSub_V2 Team  
**Cập nhật**: 2024
