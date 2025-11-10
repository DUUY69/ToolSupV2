"""
Academic APIs Integration for ToolSub_V2
Adapted from ScholarLens academic_apis.py
Supports arXiv and Semantic Scholar APIs
"""
import requests
import urllib.parse
import time
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional

class AcademicAPIs:
    """Class to handle interactions with academic APIs like arXiv and Semantic Scholar"""
    
    def __init__(self, request_delay: float = 2.0):
        """
        Initialize Academic APIs
        
        Args:
            request_delay: Delay between requests in seconds (to avoid rate limiting)
        """
        self.arxiv_base_url = "http://export.arxiv.org/api/query"
        self.semantic_scholar_base_url = "https://api.semanticscholar.org/graph/v1"
        self.request_delay = request_delay
        self.max_retries = 3

    def search_arxiv(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Search arXiv for papers matching the query
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            List of papers with metadata
        """
        encoded_query = urllib.parse.quote(query)
        request_url = f"{self.arxiv_base_url}?search_query=all:{encoded_query}&start=0&max_results={max_results}"
        
        try:
            response = requests.get(request_url, timeout=30)
            if response.status_code != 200:
                raise Exception(f"arXiv API request failed with status code {response.status_code}")
            
            # Parse XML response
            root = ET.fromstring(response.content)
            papers = []
            namespace = {'arxiv': 'http://www.w3.org/2005/Atom'}
            
            for entry in root.findall('arxiv:entry', namespace):
                paper = {
                    'title': entry.find('arxiv:title', namespace).text.strip() if entry.find('arxiv:title', namespace) is not None else '',
                    'authors': [author.find('arxiv:name', namespace).text for author in entry.findall('arxiv:author', namespace)],
                    'abstract': entry.find('arxiv:summary', namespace).text.strip() if entry.find('arxiv:summary', namespace) is not None else '',
                    'published': entry.find('arxiv:published', namespace).text if entry.find('arxiv:published', namespace) is not None else '',
                    'updated': entry.find('arxiv:updated', namespace).text if entry.find('arxiv:updated', namespace) is not None else '',
                    'arxiv_url': next((link.get('href') for link in entry.findall('arxiv:link', namespace) 
                                      if link.get('type') == 'text/html'), None),
                    'pdf_url': next((link.get('href') for link in entry.findall('arxiv:link', namespace) 
                                    if link.get('title') == 'pdf'), None),
                    'arxiv_id': entry.find('arxiv:id', namespace).text.split('/')[-1] if entry.find('arxiv:id', namespace) is not None else ''
                }
                
                # Add categories
                paper['categories'] = [category.get('term') for category in entry.findall('arxiv:category', namespace)]
                papers.append(paper)
            
            return papers
        except Exception as e:
            print(f"Error searching arXiv: {e}")
            return []
    
    def download_arxiv_paper(self, arxiv_id: str) -> Optional[bytes]:
        """
        Download a paper from arXiv by its ID
        
        Args:
            arxiv_id: The arXiv ID of the paper (e.g., "2312.12345")
            
        Returns:
            PDF content as bytes or None if download fails
        """
        time.sleep(self.request_delay)
        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        
        try:
            response = requests.get(pdf_url, timeout=60)
            if response.status_code == 200:
                return response.content
            else:
                print(f"Failed to download PDF: Status code {response.status_code}")
                return None
        except Exception as e:
            print(f"Error downloading PDF: {e}")
            return None
    
    def search_semantic_scholar(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search Semantic Scholar for papers matching the query
        
        Args:
            query: Search query string
            limit: Maximum number of results to return
            
        Returns:
            List of papers with metadata
        """
        encoded_query = urllib.parse.quote(query)
        request_url = f"{self.semantic_scholar_base_url}/paper/search?query={encoded_query}&limit={limit}&fields=title,abstract,url,authors,year,venue,publicationDate,citationCount,openAccessPdf"
        
        headers = {"User-Agent": "ToolSub_V2/1.0"}
        
        retry_count = 0
        while retry_count < self.max_retries:
            try:
                time.sleep(self.request_delay)
                response = requests.get(request_url, headers=headers, timeout=30)
                
                if response.status_code == 429:
                    retry_count += 1
                    if retry_count < self.max_retries:
                        sleep_time = self.request_delay * (2 ** retry_count)
                        print(f"Rate limited, retrying in {sleep_time} seconds...")
                        time.sleep(sleep_time)
                        continue
                
                if response.status_code != 200:
                    raise Exception(f"Semantic Scholar API failed with status {response.status_code}")
                
                data = response.json()
                papers = []
                
                for item in data.get('data', []):
                    if item is None:
                        continue
                    
                    authors = []
                    for author in (item.get('authors', []) or []):
                        if author:
                            authors.append(author.get('name', ''))
                    
                    pdf_url = None
                    open_access = item.get('openAccessPdf')
                    if open_access and isinstance(open_access, dict):
                        pdf_url = open_access.get('url')
                    
                    paper = {
                        'title': item.get('title', ''),
                        'authors': authors,
                        'abstract': item.get('abstract', ''),
                        'year': item.get('year'),
                        'venue': item.get('venue', ''),
                        'publication_date': item.get('publicationDate'),
                        'citation_count': item.get('citationCount', 0),
                        'url': item.get('url'),
                        'pdf_url': pdf_url,
                        'semantic_scholar_id': item.get('paperId')
                    }
                    papers.append(paper)
                
                return papers
                
            except Exception as e:
                retry_count += 1
                if retry_count < self.max_retries:
                    time.sleep(self.request_delay)
                    continue
                print(f"Error searching Semantic Scholar: {e}")
                return []
        
        return []
    
    def get_paper_details(self, paper_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a paper from Semantic Scholar
        
        Args:
            paper_id: Semantic Scholar paper ID
            
        Returns:
            Detailed paper metadata or None if error
        """
        time.sleep(self.request_delay)
        request_url = f"{self.semantic_scholar_base_url}/paper/{paper_id}?fields=title,abstract,authors,year,venue,publicationDate,citationCount,references,citations,openAccessPdf"
        
        headers = {"User-Agent": "ToolSub_V2/1.0"}
        
        try:
            response = requests.get(request_url, headers=headers, timeout=30)
            if response.status_code != 200:
                print(f"Failed to get paper details: Status {response.status_code}")
                return None
            
            data = response.json()
            
            authors = []
            for author in (data.get('authors', []) or []):
                if author:
                    authors.append(author.get('name', ''))
            
            pdf_url = None
            open_access = data.get('openAccessPdf')
            if open_access and isinstance(open_access, dict):
                pdf_url = open_access.get('url')
            
            return {
                'title': data.get('title', ''),
                'authors': authors,
                'abstract': data.get('abstract', ''),
                'year': data.get('year'),
                'venue': data.get('venue', ''),
                'publication_date': data.get('publicationDate'),
                'citation_count': data.get('citationCount', 0),
                'url': data.get('url'),
                'pdf_url': pdf_url,
                'references': data.get('references', []),
                'citations': data.get('citations', [])
            }
        except Exception as e:
            print(f"Error getting paper details: {e}")
            return None

