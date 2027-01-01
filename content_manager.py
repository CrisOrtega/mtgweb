import os
import re
import base64
import streamlit as st

CONTENT_DIR = "content"
DEFAULT_LANG = "es"

def format_name_to_id(format_name):
    if not format_name or format_name in ("General", "All Cards"):
        return "all-formats"
    return format_name.lower().replace(" / ", "-").replace(" ", "-")

def resolve_local_images(markdown_text):
    """
    Converts local image references (<img src="..."> and ![alt](...)) into 
    inline base64 Data URIs so Streamlit renders local images reliably.
    """
    def replace_src(match):
        prefix = match.group(1)
        path = match.group(2).strip()
        suffix = match.group(3)

        if not path.startswith(("http://", "https://", "data:")):
            local_path = os.path.normpath(path)
            if os.path.exists(local_path):
                ext = os.path.splitext(local_path)[1].lower().lstrip(".")
                if ext == "jpg":
                    ext = "jpeg"
                mime = f"image/{ext}"
                try:
                    with open(local_path, "rb") as img_f:
                        encoded = base64.b64encode(img_f.read()).decode("utf-8")
                    return f"{prefix}data:{mime};base64,{encoded}{suffix}"
                except Exception:
                    pass
        return match.group(0)

    # HTML <img ... src="...">
    markdown_text = re.sub(r'(src=["\'])([^"\']+)(["\'])', replace_src, markdown_text)
    # Markdown ![alt](path)
    markdown_text = re.sub(r'(!\[.*?\]\()([^\)]+)(\))', replace_src, markdown_text)

    return markdown_text

@st.cache_data
def load_format_content(format_name, lang="es"):
    """
    Loads markdown content for a given format and language.
    Falls back to DEFAULT_LANG if the file does not exist in the requested language.
    Resolves local images to base64 Data URIs for Streamlit rendering.
    """
    format_id = format_name_to_id(format_name)
    
    if format_id == "all-formats":
        rel_path = "all-formats.md"
    else:
        rel_path = os.path.join("formats", f"{format_id}.md")
        
    raw_content = None
    
    # Try requested language
    lang_path = os.path.join(CONTENT_DIR, lang, rel_path)
    if os.path.exists(lang_path):
        try:
            with open(lang_path, "r", encoding="utf-8") as f:
                raw_content = f.read()
        except Exception:
            pass
            
    # Fallback to default language
    if raw_content is None:
        default_path = os.path.join(CONTENT_DIR, DEFAULT_LANG, rel_path)
        if os.path.exists(default_path):
            try:
                with open(default_path, "r", encoding="utf-8") as f:
                    raw_content = f.read()
            except Exception:
                pass
                
    if raw_content is None:
        return f"# {format_name}\n\n*Contenido en desarrollo / Content under development for this format.*"
        
    return resolve_local_images(raw_content)
