import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IGNORE_DIRS = {".git", "python-embed", "__pycache__"}
TARGET_EXTENSIONS = {".py", ".js", ".html", ".css", ".txt", ".md"}

def replace_abc company_everywhere():
    print("Starting global branding replacement (ABC Company -> ABC Company)...")
    
    count_files = 0
    count_replacements = 0
    
    for root, dirs, files in os.walk(BASE_DIR):
        # Skip ignored directories
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext not in TARGET_EXTENSIONS:
                continue
                
            file_path = os.path.join(root, file)
            
            # Read file contents
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception as e:
                # Fallback to standard latin1 if utf-8 fails
                try:
                    with open(file_path, "r", encoding="latin-1") as f:
                        content = f.read()
                except Exception as e2:
                    print(f"Skipping file due to read error: {file_path}")
                    continue
            
            # Count matches
            matches_cap = len(re.findall(r"ABC Company", content))
            matches_low = len(re.findall(r"abc company", content))
            
            if matches_cap > 0 or matches_low > 0:
                # Perform replacements
                new_content = content.replace("ABC Company", "ABC Company")
                new_content = new_content.replace("abc company", "abc company")
                
                # Write back
                try:
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(new_content)
                    print(f"Branded: {os.path.relpath(file_path, BASE_DIR)} (Replaced {matches_cap} Cap, {matches_low} Low)")
                    count_files += 1
                    count_replacements += (matches_cap + matches_low)
                except Exception as e:
                    print(f"Error writing: {file_path} - {e}")
                    
    print(f"\nBranding complete! Replaced {count_replacements} occurrences across {count_files} files.")

if __name__ == "__main__":
    import re
    replace_abc company_everywhere()
