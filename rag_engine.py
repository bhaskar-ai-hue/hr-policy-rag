import os
import re
import math
from typing import List, Dict, Any

class RAGEngine:
    def __init__(self, policies_dir: str):
        self.policies_dir = policies_dir
        self.chunks: List[Dict[str, Any]] = []
        self.vocab = set()
        self.doc_frequencies = {}
        self.total_docs = 0
        self.load_and_index_policies()

    def _clean_text(self, text: str) -> List[str]:
        # Simple tokenization: lowercase, remove non-alphanumeric, split by space
        words = re.findall(r'\b\w+\b', text.lower())
        # Remove very common words (stop words)
        stopwords = {
            'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and', 'any', 'are', 'arent',
            'as', 'at', 'be', 'because', 'been', 'before', 'being', 'below', 'between', 'both', 'but', 'by', 'cant',
            'cannot', 'could', 'couldnt', 'did', 'didnt', 'do', 'does', 'doesnt', 'doing', 'dont', 'down', 'during',
            'each', 'few', 'for', 'from', 'further', 'had', 'hadnt', 'has', 'hasnt', 'have', 'havent', 'having',
            'he', 'hed', 'hell', 'hes', 'her', 'here', 'heres', 'hers', 'herself', 'him', 'himself', 'his', 'how',
            'hows', 'i', 'id', 'ill', 'im', 'ive', 'if', 'in', 'into', 'is', 'isnt', 'it', 'its', 'itself', 'lets',
            'me', 'more', 'most', 'mustnt', 'my', 'myself', 'no', 'nor', 'not', 'of', 'off', 'on', 'once', 'only',
            'or', 'other', 'ought', 'our', 'ours', 'ourselves', 'out', 'over', 'own', 'same', 'shant', 'she',
            'shed', 'shell', 'shes', 'should', 'shouldnt', 'so', 'some', 'such', 'than', 'that', 'thats', 'the',
            'their', 'theirs', 'them', 'themselves', 'then', 'there', 'theres', 'these', 'they', 'theyd', 'theyll',
            'theyre', 'theyve', 'this', 'those', 'through', 'to', 'too', 'under', 'until', 'up', 'very', 'was',
            'wasnt', 'we', 'wed', 'well', 'were', 'weve', 'werent', 'what', 'whats', 'when', 'whens', 'where',
            'wheres', 'which', 'while', 'who', 'whos', 'whom', 'why', 'whys', 'with', 'wont', 'would', 'wouldnt',
            'you', 'youd', 'youll', 'youre', 'youve', 'your', 'yours', 'yourself', 'yourselves'
        }
        return [w for w in words if w not in stopwords]

    def _normalize_query_aliases(self, query: str) -> str:
        """Expand common HR abbreviations and variants to improve retrieval recall."""
        normalized = query.lower()
        replacements = {
            r'\bcontinues\b': 'continuous',
            r'\bcontinous\b': 'continuous',
            r'\bcl\b': 'casual leave',
            r'\bsl\b': 'sick leave',
            r'\bel\b': 'earned leave',
            r'\bpl\b': 'privilege leave'
        }
        for pattern, replacement in replacements.items():
            normalized = re.sub(pattern, replacement, normalized)
        return normalized

    def _extract_clean_text_from_pdf_binary(self, pdf_path: str) -> str:
        """Fallback binary stream text extractor using standard zlib and keyword filters (0 pip dependencies)."""
        import zlib
        try:
            with open(pdf_path, 'rb') as f:
                content = f.read()
            streams = []
            matches = re.finditer(b'stream\r?\n(.*?)\r?\nendstream', content, re.DOTALL)
            for m in matches:
                streams.append(m.group(1))
            text_parts = []
            for stream_data in streams:
                try:
                    decompressed = zlib.decompress(stream_data)
                except Exception:
                    try:
                        decompressed = zlib.decompress(stream_data, -15)
                    except Exception:
                        continue
                matches_text = re.findall(rb'\(((?:[^)\\]|\\.)*)\)', decompressed)
                for mt in matches_text:
                    try:
                        txt = mt.decode('utf-8', errors='ignore')
                        txt = txt.replace(r'\(', '(').replace(r'\)', ')').replace(r'\\', '\\')
                        txt_strip = txt.strip()
                        # Ignore font metrics, binary headings, or lookup tables
                        if len(txt_strip) > 2 and not any(tag in txt_strip for tag in ['glyf', 'head', 'hmtx', 'loca', 'maxp', 'name', 'post', 'cmap', 'fpgm', 'cvt', 'prep']):
                            text_parts.append(txt_strip)
                    except Exception:
                        continue
            return " ".join(text_parts)
        except Exception as e:
            print(f"Error parsing raw PDF {pdf_path}: {e}")
            return "General Policy Guidelines"

    def load_and_index_policies(self):
        """Loads PDF files, extracts their contents, splits into logical chunks, and builds the search index."""
        if not os.path.exists(self.policies_dir):
            print(f"Warning: Directory {self.policies_dir} not found.")
            return

        # Map files to HR categories
        category_map = {
            'career_framework.pdf': 'career',
            'insurance_benefits.pdf': 'insurance',
            'compensation_sti.pdf': 'incentive',
            'holiday_lists.pdf': 'holiday',
            'recruitment_hiring.pdf': 'recruitment',
            'compliance_ethics.pdf': 'compliance',
            'posh_safety.pdf': 'posh',
            'local_guidelines.pdf': 'local_guidelines',
            'travel_facilities.pdf': 'travel'
        }

        self.chunks = []
        for file_name in os.listdir(self.policies_dir):
            if not file_name.endswith('.pdf'):
                continue

            file_path = os.path.join(self.policies_dir, file_name)
            category = category_map.get(file_name, 'general')
            
            # Read from corresponding text file if present for high-fidelity extraction
            base_name = file_name.replace('.pdf', '')
            txt_file_path = os.path.join(self.policies_dir, f"{base_name}.txt")
            
            if os.path.exists(txt_file_path):
                with open(txt_file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            else:
                # Binary stream fallback
                content = self._extract_clean_text_from_pdf_binary(file_path)

            # Split document by markdown headers (e.g. ##, ### or #) to create contextual chunks
            raw_sections = re.split(r'\n(?=#{1,4} )', content)
            
            current_main_header = "General Policy Guidelines"
            for section in raw_sections:
                section = section.strip()
                if not section:
                    continue

                # Identify if there is a header in this chunk
                header_match = re.match(r'^(#{1,4})\s+(.+)$', section.split('\n')[0])
                if header_match:
                    current_main_header = header_match.group(2).strip()

                # Clean clean content for RAG
                tokens = self._clean_text(section)
                
                chunk_info = {
                    'id': f"{category}_{len(self.chunks)}",
                    'file_name': file_name,
                    'category': category,
                    'title': current_main_header,
                    'content': section,
                    'tokens': tokens,
                    'token_counts': {}
                }

                # Count term frequencies within this chunk
                for token in tokens:
                    chunk_info['token_counts'][token] = chunk_info['token_counts'].get(token, 0) + 1
                    self.vocab.add(token)

                self.chunks.append(chunk_info)

        # Calculate Doc Frequencies for TF-IDF ranking
        self.total_docs = len(self.chunks)
        self.doc_frequencies = {}
        for token in self.vocab:
            df = sum(1 for chunk in self.chunks if token in chunk['token_counts'])
            self.doc_frequencies[token] = df


    def search(self, query: str, category: str = None, top_k: int = 3) -> List[Dict[str, Any]]:
        """Performs localized TF-IDF and keyword matching over document chunks, filtered by category if required."""
        normalized_query = self._normalize_query_aliases(query)
        query_tokens = self._clean_text(normalized_query)
        if not query_tokens:
            # If query is short/empty or has only stop words, do a direct string match fallback
            return self._fallback_match(normalized_query, category, top_k)

        scored_chunks = []
        for chunk in self.chunks:
            # Category Filtering
            if category and chunk['category'] != category:
                continue

            score = 0.0
            matched_words = 0
            
            # Calculate TF-IDF score for matched terms
            for token in query_tokens:
                if token in chunk['token_counts']:
                    matched_words += 1
                    tf = chunk['token_counts'][token] / len(chunk['tokens'])
                    df = self.doc_frequencies.get(token, 1)
                    idf = math.log((self.total_docs + 1) / (df + 0.5)) + 1
                    score += tf * idf

            # Keyword match boost
            keyword_coverage = matched_words / len(query_tokens) if query_tokens else 0
            score += keyword_coverage * 2.0  # Boost for matching more query terms

            # Phrase-level matching boost
            query_lower = normalized_query
            content_lower = chunk['content'].lower()
            if query_lower in content_lower:
                score += 5.0
            else:
                # Sub-phrase match boost (match continuous chunks of words)
                sub_phrases = [query_lower[i:i+8] for i in range(0, len(query_lower)-8, 4)]
                matches = sum(1 for sp in sub_phrases if sp in content_lower)
                if sub_phrases:
                    score += (matches / len(sub_phrases)) * 2.0

            # Title matching boost
            title_lower = chunk['title'].lower()
            for token in query_tokens:
                if token in title_lower:
                    score += 1.0

            if score > 0.0:
                scored_chunks.append((chunk, score))

        # Sort descending by score
        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        results = [item[0] for item in scored_chunks[:top_k]]

        # Fallback if no results
        if not results:
            fallback_results = self._fallback_match(normalized_query, category, top_k)
            if fallback_results:
                return fallback_results

            # Last resort: when category is known, return top chunks from that category
            # so the assistant can still ground the response in the relevant policy document.
            if category:
                category_chunks = [chunk for chunk in self.chunks if chunk.get('category') == category]
                if category_chunks:
                    return category_chunks[:top_k]
            return []

        return results

    def _fallback_match(self, query: str, category: str = None, top_k: int = 3) -> List[Dict[str, Any]]:
        query_lower = query.lower()
        scored = []
        for chunk in self.chunks:
            if category and chunk['category'] != category:
                continue
            
            score = 0
            if query_lower in chunk['content'].lower():
                score += 10
            if query_lower in chunk['title'].lower():
                score += 5

            # Count words matching
            for word in query_lower.split():
                if len(word) > 2 and word in chunk['content'].lower():
                    score += 1

            if score > 0:
                scored.append((chunk, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        return [item[0] for item in scored[:top_k]]

# Test instantiation
if __name__ == "__main__":
    engine = RAGEngine("./policies")
    print(f"Indexed {len(engine.chunks)} policy chunks.")
    res = engine.search("Is Apollo Hospital covered under CARE insurance?")
    for r in res:
        print(f"Match: {r['title']} in {r['file_name']} (Cat: {r['category']})")
