"""
Text Preprocessing Module - Tối ưu hóa text trước khi gửi vào LLM
Dựa trên các tính năng của ScholarLens:
- Xóa hình ảnh, bảng, DOI, URL
- Xóa header/footer của tạp chí
- Chia nhỏ bài theo tiêu đề Markdown
- Chuẩn hóa UTF-8
"""
import re
from typing import List, Tuple

class TextPreprocessor:
    """Class để làm sạch và tối ưu text trước khi xử lý"""
    
    def __init__(self):
        # Patterns để xóa các phần không cần thiết
        self.url_pattern = re.compile(
            r'https?://[^\s]+|www\.[^\s]+|ftp://[^\s]+',
            re.IGNORECASE
        )
        self.doi_pattern = re.compile(
            r'doi:\s*[^\s]+|DOI:\s*[^\s]+|doi\.org/[^\s]+',
            re.IGNORECASE
        )
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        )
        
        # Patterns cho header/footer của tạp chí
        self.journal_header_patterns = [
            r'^\s*(?:Proceedings|Conference|Journal|Workshop|Symposium).*?\n',
            r'^\s*\d{4}\s+(?:IEEE|ACM|Springer|Elsevier).*?\n',
            r'^\s*©\s*\d{4}.*?\n',
            r'^\s*Page\s+\d+\s+of\s+\d+.*?\n',
            r'^\s*\d+\s+/\s+\d+.*?\n',
        ]
        
        # Patterns cho hình ảnh và bảng trong Markdown
        self.image_pattern = re.compile(
            r'!\[.*?\]\(.*?\)|\[.*?\]\(.*?\.(?:png|jpg|jpeg|gif|svg)\)',
            re.IGNORECASE
        )
        self.table_pattern = re.compile(
            r'\|.*?\|.*?\n(?:\|[-:\s]+\|.*?\n)*',  # Markdown table
            re.MULTILINE
        )
    
    def normalize_utf8(self, text: str) -> str:
        """
        Chuẩn hóa ký tự đặc biệt sang UTF-8
        
        Args:
            text: Text cần chuẩn hóa
            
        Returns:
            Text đã được chuẩn hóa UTF-8
        """
        try:
            # Đảm bảo text là UTF-8
            if isinstance(text, bytes):
                text = text.decode('utf-8', errors='ignore')
            
            # Thay thế các ký tự đặc biệt phổ biến
            replacements = {
                '\u2013': '-',  # en dash
                '\u2014': '--',  # em dash
                '\u2018': "'",  # left single quote
                '\u2019': "'",  # right single quote
                '\u201C': '"',  # left double quote
                '\u201D': '"',  # right double quote
                '\u2026': '...',  # ellipsis
                '\u00A0': ' ',  # non-breaking space
                '\u2009': ' ',  # thin space
                '\u200B': '',  # zero-width space
            }
            
            for old, new in replacements.items():
                text = text.replace(old, new)
            
            # Loại bỏ các ký tự control không cần thiết
            text = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F-\x9F]', '', text)
            
            return text
        except Exception as e:
            print(f"⚠️ Warning: Error normalizing UTF-8: {e}")
            return text
    
    def remove_urls_and_dois(self, text: str) -> str:
        """
        Xóa URLs và DOIs khỏi text
        
        Args:
            text: Text cần làm sạch
            
        Returns:
            Text đã xóa URLs và DOIs
        """
        # Xóa URLs
        text = self.url_pattern.sub('', text)
        
        # Xóa DOIs
        text = self.doi_pattern.sub('', text)
        
        # Xóa emails
        text = self.email_pattern.sub('', text)
        
        return text
    
    def remove_images_and_tables(self, text: str) -> str:
        """
        Xóa hình ảnh và bảng khỏi Markdown text
        
        Args:
            text: Markdown text
            
        Returns:
            Text đã xóa hình ảnh và bảng
        """
        # Xóa hình ảnh
        text = self.image_pattern.sub('', text)
        
        # Xóa bảng
        text = self.table_pattern.sub('', text)
        
        return text
    
    def remove_journal_headers_footers(self, text: str) -> str:
        """
        Xóa header và footer của tạp chí
        
        Args:
            text: Text cần làm sạch
            
        Returns:
            Text đã xóa header/footer
        """
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Kiểm tra xem có phải header/footer không
            is_header_footer = False
            for pattern in self.journal_header_patterns:
                if re.match(pattern, line, re.IGNORECASE):
                    is_header_footer = True
                    break
            
            # Bỏ qua header/footer
            if not is_header_footer:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def split_by_markdown_headers(self, text: str) -> List[Tuple[str, str]]:
        """
        Chia text thành các phần dựa trên tiêu đề Markdown (#, ##, ###)
        
        Args:
            text: Markdown text
            
        Returns:
            List of tuples (header, content)
        """
        sections = []
        lines = text.split('\n')
        current_header = None
        current_content = []
        
        for line in lines:
            # Kiểm tra xem có phải header không
            header_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if header_match:
                # Lưu section trước đó
                if current_header is not None:
                    sections.append((
                        current_header,
                        '\n'.join(current_content).strip()
                    ))
                
                # Bắt đầu section mới
                level = len(header_match.group(1))
                current_header = header_match.group(2).strip()
                current_content = []
            else:
                # Thêm vào content hiện tại
                if current_header is not None:
                    current_content.append(line)
                elif not sections:
                    # Nếu chưa có header nào, thêm vào section đầu tiên
                    if not sections:
                        sections.append(('Introduction', ''))
                    sections[0] = (sections[0][0], sections[0][1] + '\n' + line)
        
        # Lưu section cuối cùng
        if current_header is not None:
            sections.append((
                current_header,
                '\n'.join(current_content).strip()
            ))
        
        return sections
    
    def clean_text(self, text: str, remove_images: bool = True, 
                   remove_tables: bool = True, remove_urls: bool = True,
                   remove_headers_footers: bool = True) -> str:
        """
        Làm sạch text với tất cả các bước preprocessing
        
        Args:
            text: Text cần làm sạch
            remove_images: Có xóa hình ảnh không
            remove_tables: Có xóa bảng không
            remove_urls: Có xóa URLs/DOIs không
            remove_headers_footers: Có xóa header/footer không
            
        Returns:
            Text đã được làm sạch
        """
        # Chuẩn hóa UTF-8 trước
        text = self.normalize_utf8(text)
        
        # Xóa header/footer
        if remove_headers_footers:
            text = self.remove_journal_headers_footers(text)
        
        # Xóa hình ảnh và bảng
        if remove_images:
            text = self.remove_images_and_tables(text)
        elif remove_tables:
            # Chỉ xóa bảng nếu không xóa hình ảnh
            text = self.table_pattern.sub('', text)
        
        # Xóa URLs và DOIs
        if remove_urls:
            text = self.remove_urls_and_dois(text)
        
        # Loại bỏ các dòng trống thừa
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Loại bỏ khoảng trắng thừa
        text = re.sub(r'[ \t]+', ' ', text)
        
        return text.strip()
    
    def get_important_sections(self, text: str, max_length: int = 3000) -> str:
        """
        Lấy các phần quan trọng từ text (Abstract, Introduction, Conclusion)
        và làm sạch chúng
        
        Args:
            text: Full text
            max_length: Độ dài tối đa
            
        Returns:
            Text đã được làm sạch và giới hạn độ dài
        """
        # Làm sạch text trước
        cleaned_text = self.clean_text(text)
        
        # Tìm các sections quan trọng
        sections = self.split_by_markdown_headers(cleaned_text)
        
        important_sections = []
        important_keywords = ['abstract', 'introduction', 'conclusion', 'summary']
        
        for header, content in sections:
            header_lower = header.lower()
            if any(keyword in header_lower for keyword in important_keywords):
                important_sections.append((header, content))
        
        # Nếu không tìm thấy bằng header, dùng regex
        if not important_sections:
            abstract_match = re.search(
                r'(?i)(?:abstract|summary)[:\s]*\n(.*?)(?=\n(?:introduction|1\.|background)|$)',
                cleaned_text, re.DOTALL
            )
            if abstract_match:
                important_sections.append(('Abstract', abstract_match.group(1).strip()))
            
            intro_match = re.search(
                r'(?i)(?:introduction|background)[:\s]*\n(.*?)(?=\n(?:method|2\.|related work)|$)',
                cleaned_text, re.DOTALL
            )
            if intro_match:
                important_sections.append(('Introduction', intro_match.group(1).strip()))
            
            conclusion_match = re.search(
                r'(?i)(?:conclusion|concluding remarks|summary)[:\s]*\n(.*?)(?=\n(?:references|acknowledgment|$)|$)',
                cleaned_text, re.DOTALL
            )
            if conclusion_match:
                important_sections.append(('Conclusion', conclusion_match.group(1).strip()))
        
        # Kết hợp các sections
        combined = '\n\n'.join([f"{header}\n{content}" for header, content in important_sections])
        
        # Giới hạn độ dài
        if len(combined) > max_length:
            combined = combined[:max_length] + "..."
        
        return combined

