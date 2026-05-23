import os
import subprocess
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POLICIES_DIR = os.path.join(BASE_DIR, "policies")
EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

def markdown_to_html(title, md_content):
    # Convert simple markdown headers, lists, and horizontal lines into HTML
    html_lines = []
    lines = md_content.split("\n")
    
    in_list = False
    in_ordered = False
    
    for line in lines:
        line_str = line.strip()
        
        # Lists closing check
        if not line_str.startswith("-") and not line_str.startswith("*") and in_list:
            html_lines.append("</ul>")
            in_list = False
            
        if not re.match(r'^\d+\.', line_str) and in_ordered:
            html_lines.append("</ol>")
            in_ordered = False

        if not line_str:
            html_lines.append("<br>")
            continue

        # Headers
        if line_str.startswith("###"):
            html_lines.append(f"<h3>{line_str[3:].strip()}</h3>")
        elif line_str.startswith("##"):
            html_lines.append(f"<h2>{line_str[2:].strip()}</h2>")
        elif line_str.startswith("#"):
            html_lines.append(f"<h1>{line_str[1:].strip()}</h1>")
            
        # Horizontal lines
        elif line_str == "---":
            html_lines.append("<hr>")
            
        # Unordered Lists
        elif line_str.startswith("- ") or line_str.startswith("* "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            content = line_str[2:].strip()
            # Inline bold check
            content = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', content)
            html_lines.append(f"<li>{content}</li>")
            
        # Ordered Lists
        elif re.match(r'^\d+\.', line_str):
            if not in_ordered:
                html_lines.append("<ol>")
                in_ordered = True
            match = re.match(r'^\d+\.\s+(.*)$', line_str)
            content = match.group(1).strip() if match else line_str
            content = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', content)
            html_lines.append(f"<li>{content}</li>")
            
        else:
            # Paragraph text with bold check
            content = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', line_str)
            html_lines.append(f"<p>{content}</p>")

    if in_list:
        html_lines.append("</ul>")
    if in_ordered:
        html_lines.append("</ol>")

    body_content = "\n".join(html_lines)

    # Return full, styled HTML document with a beautiful corporate layout
    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{title}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            color: #333;
            line-height: 1.6;
            margin: 40px;
            background-color: #ffffff;
        }}
        h1 {{
            color: #1e3a8a;
            border-bottom: 2px solid #3b82f6;
            padding-bottom: 10px;
            font-size: 26px;
        }}
        h2 {{
            color: #2563eb;
            margin-top: 30px;
            font-size: 20px;
            border-bottom: 1px solid #e5e7eb;
            padding-bottom: 5px;
        }}
        h3 {{
            color: #1d4ed8;
            font-size: 16px;
            margin-top: 20px;
        }}
        p, li {{
            font-size: 14px;
            color: #4b5563;
        }}
        ul, ol {{
            margin-bottom: 20px;
            padding-left: 20px;
        }}
        li {{
            margin-bottom: 8px;
        }}
        strong {{
            color: #111827;
        }}
        hr {{
            border: 0;
            border-top: 1px solid #e5e7eb;
            margin: 25px 0;
        }}
        .header {{
            text-align: center;
            margin-bottom: 40px;
            border-bottom: 3px double #1e3a8a;
            padding-bottom: 20px;
        }}
        .logo {{
            font-size: 24px;
            font-weight: bold;
            color: #1e3a8a;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .doc-tag {{
            font-size: 11px;
            color: #6b7280;
            text-transform: uppercase;
            letter-spacing: 2px;
            margin-top: 5px;
        }}
        .footer {{
            margin-top: 50px;
            text-align: center;
            font-size: 11px;
            color: #9ca3af;
            border-top: 1px solid #e5e7eb;
            padding-top: 15px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <div class="logo">ABC Company India IT</div>
        <div class="doc-tag">Approved Corporate Policy Registry</div>
    </div>
    
    {body_content}
    
    <div class="footer">
        Confidential - Internal Use Only - ABC Company Group HR Compliance Registry 2026
    </div>
</body>
</html>
"""

def generate_all_pdfs():
    print("Compiling markdown policies to corporate PDFs...")
    
    if not os.path.exists(POLICIES_DIR):
        print(f"Error: {POLICIES_DIR} does not exist.")
        return
        
    for file_name in os.listdir(POLICIES_DIR):
        if not file_name.endswith(".txt"):
            continue
            
        base_name = file_name.replace(".txt", "")
        txt_path = os.path.join(POLICIES_DIR, file_name)
        html_path = os.path.join(POLICIES_DIR, f"{base_name}.html")
        pdf_path = os.path.join(POLICIES_DIR, f"{base_name}.pdf")
        
        print(f"Processing: {file_name}...")
        
        with open(txt_path, "r", encoding="utf-8") as f:
            md_content = f.read()
            
        title = base_name.replace("_", " ").title()
        html_content = markdown_to_html(title, md_content)
        
        # Save html temporarily
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
            
        # Run Edge headlessly to print to PDF
        cmd = [
            EDGE_PATH,
            "--headless",
            "--disable-gpu",
            f"--print-to-pdf={pdf_path}",
            html_path
        ]
        
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            print(f"Successfully generated: {base_name}.pdf")
        except subprocess.CalledProcessError as e:
            print(f"Error compiling PDF for {base_name}: {e}")
        finally:
            # Clean up HTML
            if os.path.exists(html_path):
                os.remove(html_path)

if __name__ == "__main__":
    generate_all_pdfs()
