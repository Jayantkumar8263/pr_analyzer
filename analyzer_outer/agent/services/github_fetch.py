import io # io se memory mein ek temporary file (BytesIO) banti hai, taaki zip disk par save na karna pade.
import re # it is a regular expression module, jo ki string matching aur searching ke liye use hota hai, url se owner aur repo name nikalne ke liye use hota hai.
import zipfile # for opeaning zip files, jo ki github se download kiye gaye repo ke liye use hota hai.
import requests 

SKIP_DIRS = {"node_modules", ".git", "dist", "build", "venv", ".venv",
             "__pycache__", "vendor", ".next", "target"}# while analysing tthe repo, the agent will skip these dictionaries because they are not revelent for code analysis.

CODE_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs", ".rb",
            ".php", ".c", ".cpp", ".h", ".cs", ".md", ".json", ".yml", ".yaml",
            ".toml", ".sql", ".html", ".css", ".sh", ".txt"}

MAX_ZIP_MB = 50

MAX_FILE_KB = 200

def parse_repo_url(url: str) -> tuple[str, str]:# this function will take the url and return the name and owner of the url, (url: str): here url is the name of the input parameter, and its type is string, (->) will return the function in the tuple format.
    m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+)", url.strip()) #([^/]+): this is the first group here the owner ka naam ya releated to owner ki details hoti hai, ([^/#?]+) this is the secound group here the info is releated to the repo name, strip() is the function which removes the extra space.
    
    if not m:
        raise ValueError("Valid GitHub repo URL do, jaise https://github.com/owner/repo")
    return m.group(1), m.group(2). removesuffix(".git")# this will return the name and owner, and will remove the suffix .git 

def download_repo_files(owner: str, name: str) -> list[tuple[str, str]]:
    #list[tuple[str, str]] : it is thelist of the tuples of (file_path, file_text)
    
    resp = requests.get(f"https://api.github.com/repos/{owner}/{name}/zipball",headers={"Accept": "application/vnd.github+json"},timeout=60,stream=True,) # ye GitHub ke zipball endpoint par GET request jaati hai, gitHub use redirect karta hai aur requests redirect apne aap follow kar leta hai. timeout=60 ka matlab 60 second se zyada na ruke. stream=True ka matlab poori file ek saath memory mein nahi aati, tukdon mein aati hai.
    
    if resp.status_code == 404:
        raise ValueError("Repo nahi mili, ya wo private hai")
    resp.raise_for_status()

    data = io.BytesIO()
    for part in resp.iter_content(chunk_size=1024 * 256):
        data.write(part)
        if data.tell() > MAX_ZIP_MB * 1024 * 1024:
            raise ValueError(f"Repo {MAX_ZIP_MB}MB se badi hai")

    files = []
    with zipfile.ZipFile(data) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            parts = info.filename.split("/")[1:]
            if not parts or any(p in SKIP_DIRS for p in parts[:-1]):
                continue
            path = "/".join(parts)
            ext = "." + parts[-1].rsplit(".", 1)[-1].lower() if "." in parts[-1] else ""
            if ext not in CODE_EXT or info.file_size > MAX_FILE_KB * 1024:
                continue
            try:
                text = zf.read(info).decode("utf-8")
            except UnicodeDecodeError:
                continue
            files.append((path, text))
    return files