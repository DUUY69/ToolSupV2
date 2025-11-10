import re
from collections import Counter
from typing import List, Dict, Any

class ReferenceAnalyzer:
    """Class to extract and analyze references in academic papers."""
    
    def __init__(self, academic_apis=None):
        self.academic_apis = academic_apis
        
        # Regular expressions for different citation formats
        self.harvard_pattern = r'\(([A-Za-z\s-]+(?:et al\.)?),?\s+(\d{4}[a-z]?)\)'
        self.ieee_pattern = r'\[(\d+(?:-\d+)?(?:,\s*\d+(?:-\d+)?)*)\]'
        self.apa_pattern = r'([A-Za-z\s-]+(?:et al\.)?)\s+\((\d{4}[a-z]?)\)'
        
        # References section markers
        self.ref_section_markers = [
            r'references', r'bibliography', r'works cited', r'literature cited',
            r'cited literature', r'cited works'
        ]
    
    def extract_citations_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract citations from the main text of a paper."""
        citations = []
        
        # Extract Harvard style citations
        harvard_matches = re.finditer(self.harvard_pattern, text)
        for match in harvard_matches:
            author = match.group(1).strip()
            year = match.group(2)
            citations.append({
                'format': 'harvard',
                'author': author,
                'year': year,
                'raw_citation': match.group(0),
                'frequency': 1
            })
        
        # Extract IEEE style citations
        ieee_matches = re.finditer(self.ieee_pattern, text)
        for match in ieee_matches:
            ref_ids = match.group(1)
            if '-' in ref_ids:
                start, end = map(int, ref_ids.split('-'))
                for ref_id in range(start, end + 1):
                    citations.append({
                        'format': 'ieee',
                        'ref_id': str(ref_id),
                        'raw_citation': f'[{ref_id}]',
                        'frequency': 1
                    })
            else:
                for ref_id in re.findall(r'\d+', ref_ids):
                    citations.append({
                        'format': 'ieee',
                        'ref_id': ref_id,
                        'raw_citation': f'[{ref_id}]',
                        'frequency': 1
                    })
        
        # Extract APA style citations
        apa_matches = re.finditer(self.apa_pattern, text)
        for match in apa_matches:
            author = match.group(1).strip()
            year = match.group(2)
            citations.append({
                'format': 'apa',
                'author': author,
                'year': year,
                'raw_citation': match.group(0),
                'frequency': 1
            })
        
        return citations
    
    def extract_reference_section(self, text: str) -> str:
        """Extract the references section from the paper."""
        pattern = '|'.join(self.ref_section_markers)
        match = re.search(f'({pattern})', text, re.IGNORECASE)
        
        if match:
            start_pos = match.start()
            section_headers = [
                r'\nappendix', r'\nacknowledgements', r'\nfunding', 
                r'\ndeclaration', r'\nauthor contributions'
            ]
            end_pattern = '|'.join(section_headers)
            end_match = re.search(f'({end_pattern})', text[start_pos:], re.IGNORECASE)
            
            if end_match:
                end_pos = start_pos + end_match.start()
                return text[start_pos:end_pos]
            else:
                return text[start_pos:]
        
        return ""
    
    def parse_reference_list(self, ref_section: str) -> List[Dict[str, Any]]:
        """Parse the reference list into structured data."""
        references = []
        lines = ref_section.strip().split('\n')
        current_ref = ""
        ref_entries = []
        
        for line in lines:
            if re.match(f"({'|'.join(self.ref_section_markers)})", line, re.IGNORECASE) or not line.strip():
                continue
                
            if re.match(r'^\s*\[\d+\]|\s*\d+\.', line):
                if current_ref:
                    ref_entries.append(current_ref)
                current_ref = line
            else:
                current_ref += " " + line
        
        if current_ref:
            ref_entries.append(current_ref)
        
        for entry in ref_entries:
            ref = {}
            num_match = re.match(r'^\s*\[(\d+)\]|\s*(\d+)\.', entry)
            if num_match:
                ref['ref_id'] = num_match.group(1) or num_match.group(2)
            
            title_match = re.search(r'"([^"]+)"|"([^"]+)"', entry)
            if title_match:
                ref['title'] = title_match.group(1) or title_match.group(2)
            else:
                ref['title'] = entry[:100] + "..." if len(entry) > 100 else entry
            
            year_match = re.search(r'\((\d{4}[a-z]?)\)|\b(19|20)\d{2}[a-z]?\b', entry)
            if year_match:
                ref['year'] = year_match.group(1) or year_match.group(2)
            
            if 'ref_id' in ref and ref['ref_id']:
                entry_without_id = re.sub(r'^\s*\[\d+\]|\s*\d+\.', '', entry).strip()
                potential_authors = entry_without_id.split(',')[0]
                ref['authors'] = [potential_authors]
            
            references.append(ref)
        
        return references
    
    def match_citations_to_references(self, citations: List[Dict[str, Any]], references: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Match in-text citations to the reference list."""
        citation_counter = Counter()
        
        for citation in citations:
            if citation['format'] == 'ieee' and 'ref_id' in citation:
                citation_counter[citation['ref_id']] += 1
            elif 'author' in citation and 'year' in citation:
                key = f"{citation['author']}_{citation['year']}"
                citation_counter[key] += 1
        
        for ref in references:
            if 'ref_id' in ref:
                ref['frequency'] = citation_counter.get(ref['ref_id'], 0)
            elif 'authors' in ref and 'year' in ref:
                max_freq = 0
                for author in ref['authors']:
                    key = f"{author}_{ref['year']}"
                    freq = citation_counter.get(key, 0)
                    if freq > max_freq:
                        max_freq = freq
                ref['frequency'] = max_freq
            else:
                ref['frequency'] = 0
        
        return references
    
    def get_most_cited_references(self, text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get the most frequently cited references in a paper."""
        citations = self.extract_citations_from_text(text)
        ref_section = self.extract_reference_section(text)
        references = self.parse_reference_list(ref_section)
        matched_refs = self.match_citations_to_references(citations, references)
        sorted_refs = sorted(matched_refs, key=lambda x: x.get('frequency', 0), reverse=True)
        return sorted_refs[:limit]

