import warnings
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", message="iCCP")
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import requests
import json
import os
import re
import time
from datetime import datetime
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# ==================== 配色常量 ====================
class Colors:
    BG_MAIN = "#F5F0E8"
    SIDEBAR = "#2c3e50"
    SIDEBAR_HOVER = "#34495e"
    SIDEBAR_TEXT = "#ecf0f1"
    SIDEBAR_TITLE = "#ffffff"
    SIDEBAR_SEP = "#4a6a8a"
    CARD_BG = "#FFFAF5"
    TEXT_TITLE = "#2C1810"
    TEXT_BODY = "#4A3728"
    TEXT_HINT = "#8B7355"
    ACCENT = "#8B7D6B"
    ACCENT_LIGHT = "#F0EBE3"
    HOVER = "#E8D5B7"
    BORDER = "#D4C4A8"
    SUCCESS = "#6B8E4E"
    WARNING = "#C8985A"
    ERROR = "#C0504D"
    WHITE = "#FFFAF5"
    SUBMENU_BG = "#243342"
    ARROW_COLOR = "#ecf0f1"


# ==================== LLM 适配器 ====================
class SimpleLLM:
    def __init__(self, api_key, base_url, model, temperature=0.7, max_tokens=8192):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.session = self._create_retry_session()

    def _create_retry_session(self, retries=3, backoff_factor=1):
        session = requests.Session()
        retry = Retry(total=retries, read=retries, connect=retries, backoff_factor=backoff_factor,
                      status_forcelist=[500, 502, 503, 504], allowed_methods=["POST"])
        adapter = HTTPAdapter(max_retries=retry)
        session.mount('http://', adapter); session.mount('https://', adapter)
        return session

    def chat(self, prompt, retry_count=3):
        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        data = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                "temperature": self.temperature, "max_tokens": self.max_tokens}
        for attempt in range(1, retry_count + 1):
            try:
                resp = self.session.post(url, headers=headers, json=data, timeout=(10, 180))
                if resp.status_code == 200: return resp.json()["choices"][0]["message"]["content"]
                else:
                    if attempt == retry_count: return f"错误:HTTP {resp.status_code}"
                    time.sleep(2 * attempt)
            except requests.exceptions.Timeout:
                if attempt == retry_count: return "请求异常:超时"
                time.sleep(2 * attempt)
            except Exception as e:
                if attempt == retry_count: return f"请求异常:{str(e)}"
                time.sleep(2 * attempt)
        return "请求异常"


# ==================== 彩色圆点图标工具 ====================
class MenuIcons:
    COLORS = {"拆书": "#3498db", "写书": "#e67e22", "审书": "#27ae60",
              "预判筛查": "#5dade2", "深度拆解": "#48c9b0", "灵感提炼": "#f4d03f",
              "角色塑形": "#af7ac5", "骨架搭建": "#e59866", "脉络铺设": "#45b39d",
              "血肉填充": "#ec7063", "火眼审稿": "#e74c3c", "回炉锻造": "#f39c12",
              "临门终审": "#2ecc71", "AI品测": "#9b59b6"}
    @classmethod
    def get_main_dot(cls, parent, title):
        return tk.Label(parent, text="⬤", font=('微软雅黑', 14), bg=Colors.SIDEBAR, fg=cls.COLORS.get(title, "#95a5a6"))
    @classmethod
    def get_sub_dot(cls, parent, text):
        color = "#95a5a6"
        for key, c in cls.COLORS.items():
            if key in text: color = c; break
        return tk.Label(parent, text="⬤", font=('微软雅黑', 10), bg=Colors.SUBMENU_BG, fg=color)


# ==================== 可折叠侧边栏菜单 ====================
class CollapsibleMenu:
    def __init__(self, parent, title, items, on_select_callback=None):
        self.parent = parent; self.title = title; self.items = items
        self.on_select = on_select_callback; self.is_expanded = True
        self.sub_frames = []; self.arrow_label = None; self._create()

    def _create(self):
        self.menu_container = tk.Frame(self.parent, bg=Colors.SIDEBAR); self.menu_container.pack(fill=tk.X)
        self.header_frame = tk.Frame(self.menu_container, bg=Colors.SIDEBAR, cursor='hand2'); self.header_frame.pack(fill=tk.X)
        self.header_frame.bind('<Button-1>', lambda e: self.toggle())
        inner = tk.Frame(self.header_frame, bg=Colors.SIDEBAR); inner.pack(fill=tk.X, padx=(20, 0), pady=(14, 8))
        self.arrow_label = tk.Label(inner, text="▼", font=('微软雅黑', 8), bg=Colors.SIDEBAR, fg=Colors.ARROW_COLOR, width=1)
        self.arrow_label.pack(side=tk.LEFT, padx=(0, 8)); self.arrow_label.bind('<Button-1>', lambda e: self.toggle())
        dot = MenuIcons.get_main_dot(inner, self.title); dot.pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(inner, text=self.title, font=('微软雅黑', 11, 'bold'), bg=Colors.SIDEBAR, fg=Colors.SIDEBAR_TITLE, anchor='w').pack(side=tk.LEFT)
        self.sub_container = tk.Frame(self.menu_container, bg=Colors.SUBMENU_BG)
        for text, command in self.items: self._create_submenu_item(text, command)
        self._expand()

    def _create_submenu_item(self, text, command):
        sf = tk.Frame(self.sub_container, bg=Colors.SUBMENU_BG, cursor='hand2'); sf.pack(fill=tk.X)
        tk.Frame(sf, bg=Colors.SUBMENU_BG, width=52).pack(side=tk.LEFT); MenuIcons.get_sub_dot(sf, text).pack(side=tk.LEFT, padx=(0, 8), pady=5)
        tk.Label(sf, text=text, font=('微软雅黑', 10), bg=Colors.SUBMENU_BG, fg=Colors.SIDEBAR_TEXT, anchor='w', padx=0, pady=6).pack(side=tk.LEFT, fill=tk.X, expand=True)
        sf.bind('<Button-1>', lambda e, cmd=command: self._on_item_click(cmd)); self.sub_frames.append(sf)

    def _expand(self): self.sub_container.pack(fill=tk.X, after=self.header_frame)
    def _collapse(self): self.sub_container.pack_forget()
    def _on_item_click(self, command):
        if self.on_select: self.on_select()
        if command: command()
    def toggle(self):
        self.is_expanded = not self.is_expanded
        self.arrow_label.config(text="▼" if self.is_expanded else "▶")
        self._expand() if self.is_expanded else self._collapse()


# ==================== 文档管理器 ====================
class DocManager:
    def __init__(self):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.storage_dir = os.path.join(base_dir, "file", "zhishiku")
        self.meta_file = os.path.join(self.storage_dir, "meta.json")
        os.makedirs(self.storage_dir, exist_ok=True)
        self.meta = self._load_meta(); self.sync_with_folder()

    def _load_meta(self):
        if os.path.exists(self.meta_file):
            with open(self.meta_file, 'r', encoding='utf-8') as f: return json.load(f)
        return {}
    def _save_meta(self):
        with open(self.meta_file, 'w', encoding='utf-8') as f: json.dump(self.meta, f, ensure_ascii=False, indent=2)
    def sync_with_folder(self):
        if not os.path.exists(self.storage_dir): return
        for fname in os.listdir(self.storage_dir):
            if fname.endswith('.txt'):
                doc_id = fname[:-4]
                if doc_id not in self.meta: self.meta[doc_id] = {'title': doc_id, 'file': fname, 'time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        for d in [d for d in self.meta if not os.path.exists(os.path.join(self.storage_dir, self.meta[d].get('file', '')))]: del self.meta[d]
        self._save_meta()
    def upload_document(self, title, content):
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
        with open(os.path.join(self.storage_dir, f"{safe_title}.txt"), 'w', encoding='utf-8') as f: f.write(content)
        self.meta[title] = {'title': title, 'file': f"{safe_title}.txt", 'time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        self._save_meta()
    def get_all_documents(self):
        return sorted([{'title': i.get('title', d), 'last_time': i.get('time', ''), 'doc_id': d} for d, i in self.meta.items()], key=lambda x: x['last_time'], reverse=True)
    def get_document_content(self, doc_id):
        if doc_id not in self.meta: return None
        fpath = os.path.join(self.storage_dir, self.meta[doc_id].get('file', ''))
        if os.path.exists(fpath):
            with open(fpath, 'r', encoding='utf-8') as f: return f.read()
        return None


# ==================== 自定义样式 ====================
class StyleConfig:
    FONT_TITLE = ('微软雅黑', 16, 'bold'); FONT_MENU = ('微软雅黑', 11)
    FONT_BODY = ('微软雅黑', 10); FONT_SMALL = ('微软雅黑', 9)
    FONT_LOGO = ('微软雅黑', 20, 'bold'); FONT_SUBTITLE = ('微软雅黑', 9)
    @staticmethod
    def configure_ttk_styles():
        style = ttk.Style(); style.theme_use('clam')
        style.configure('TProgressbar', background=Colors.ACCENT, troughcolor=Colors.BORDER, borderwidth=0)
        style.configure('TEntry', fieldbackground=Colors.WHITE, foreground=Colors.TEXT_BODY, borderwidth=1)
        style.configure('TCombobox', fieldbackground=Colors.WHITE, foreground=Colors.TEXT_BODY, borderwidth=1)
# ==================== 主应用 ====================
class SophisticatedBookAnalyzer:

    MODEL_PRESETS = {
        "deepseek": ("DeepSeek", "https://api.deepseek.com/v1", "deepseek-chat"),
        "doubao-pro": ("豆包-Pro", "https://ark.cn-beijing.volces.com/api/v3", "doubao-seed-2-0-pro-260215"),
        "siliconflow": ("SiliconFlow", "https://api.siliconflow.cn/v1", "deepseek-ai/DeepSeek-V2.5"),
    }

    def __init__(self):
        self.root = tk.Tk(); self.root.title("文渊引墨"); self.root.geometry("1300x800"); self.root.configure(bg=Colors.BG_MAIN)
        StyleConfig.configure_ttk_styles()
        self.api_key = tk.StringVar(); self.base_url = tk.StringVar(value="https://api.deepseek.com/v1")
        self.model_name = tk.StringVar(value="deepseek-chat"); self.temp = tk.DoubleVar(value=0.7)
        self.current_model = tk.StringVar(value="deepseek")
        self.model_screening = tk.StringVar(value="deepseek")
        self.model_deep = tk.StringVar(value="deepseek")
        self.model_inspiration = tk.StringVar(value="deepseek")
        self.model_character = tk.StringVar(value="deepseek")
        self.model_architecture = tk.StringVar(value="deepseek")
        self.model_blueprint = tk.StringVar(value="deepseek")
        self.model_draft = tk.StringVar(value="deepseek")
        self.model_review = tk.StringVar(value="deepseek")
        self.model_revision = tk.StringVar(value="deepseek")
        self.model_ai_detect = tk.StringVar(value="deepseek")
        self.doc_manager = DocManager()
        self.current_book_content = ""; self.current_book_title = ""; self.diagnosis_result = None
        self.inspiration_files = []; self.current_inspiration_file = ""
        self.character_files = []; self.current_character_file = ""
        self.arch_prompt_files = []; self.arch_character_files = []
        self.current_arch_prompt = None; self.current_arch_character = None
        self.blueprint_arch_files = []; self.blueprint_char_files = []
        self.current_blueprint_arch = None; self.current_blueprint_char = None
        self.draft_blueprint_files = []; self.draft_char_files = []
        self.current_draft_blueprint = None; self.current_draft_char = None; self.batch_snapshot = {}
        self.review_draft_files = []; self.review_char_files = []; self.review_arch_files = []
        self.current_review_draft = None; self.current_review_char = None; self.current_review_arch = None
        self.revision_review_files = []; self.revision_char_files = []; self.revision_arch_files = []
        self.current_revision_review = None; self.current_revision_char = None; self.current_revision_arch = None
        self.current_revision_chapter_content = ""; self.current_revision_book_title = ""
        self.ai_detect_files = []
        self.menus = []; self.load_llm_config(); self.setup_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def load_llm_config(self):
        if os.path.exists('llm_config.json'):
            try:
                with open('llm_config.json', 'r', encoding='utf-8') as f: config = json.load(f)
                self.api_key.set(config.get('api_key', '')); self.base_url.set(config.get('base_url', 'https://api.deepseek.com/v1'))
                self.model_name.set(config.get('model_name', 'deepseek-chat')); self.temp.set(config.get('temperature', 0.7))
                self.current_model.set(config.get('current_model', 'deepseek'))
            except: pass
    def save_llm_config(self):
        with open('llm_config.json', 'w', encoding='utf-8') as f:
            json.dump({'api_key': self.api_key.get(), 'base_url': self.base_url.get(), 'model_name': self.model_name.get(),
                       'temperature': self.temp.get(), 'current_model': self.current_model.get()}, f, indent=2)
    def on_closing(self): self.save_llm_config(); self.root.destroy()

    def setup_ui(self):
        self.sidebar = tk.Frame(self.root, bg=Colors.SIDEBAR, width=200); self.sidebar.pack(side=tk.LEFT, fill=tk.Y); self.sidebar.pack_propagate(False)
        logo_frame = tk.Frame(self.sidebar, bg=Colors.SIDEBAR); logo_frame.pack(fill=tk.X, pady=(25, 8))
        logo_inner = tk.Frame(logo_frame, bg=Colors.SIDEBAR); logo_inner.pack()
        for char in "文渊引墨": tk.Label(logo_inner, text=char, font=StyleConfig.FONT_LOGO, bg=Colors.SIDEBAR, fg=Colors.SIDEBAR_TITLE).pack(side=tk.LEFT, padx=1)
        tk.Frame(self.sidebar, bg=Colors.SIDEBAR_SEP, height=1).pack(fill=tk.X, padx=20, pady=8)
        CollapsibleMenu(self.sidebar, "拆书", [("预判筛查", self.show_page_screening), ("深度拆解", self.show_page_deep_analysis)])
        CollapsibleMenu(self.sidebar, "写书", [("灵感提炼", self.show_page_inspiration), ("角色塑形", self.show_page_character), ("骨架搭建", self.show_page_architecture), ("脉络铺设", self.show_page_blueprint), ("血肉填充", self.show_page_draft)])
        CollapsibleMenu(self.sidebar, "审书", [("火眼审稿", self.show_page_review), ("回炉锻造", self.show_page_revision), ("AI品测", self.show_page_ai_detect), ("临门终审", self.show_placeholder)])
        tk.Frame(self.sidebar, bg=Colors.SIDEBAR).pack(expand=True, fill=tk.BOTH)
        sf = tk.Frame(self.sidebar, bg=Colors.SIDEBAR, cursor='hand2'); sf.pack(fill=tk.X, side=tk.BOTTOM, pady=(0, 15))
        si = tk.Frame(sf, bg=Colors.SIDEBAR); si.pack(fill=tk.X, padx=20, pady=8)
        tk.Label(si, text="⚙", font=('微软雅黑', 12), bg=Colors.SIDEBAR, fg=Colors.SIDEBAR_TEXT).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(si, text="系统设置", font=StyleConfig.FONT_MENU, bg=Colors.SIDEBAR, fg=Colors.SIDEBAR_TEXT).pack(side=tk.LEFT)
        for w in [sf, si]: w.bind('<Button-1>', lambda e: self.show_settings())
        self.right_area = tk.Frame(self.root, bg=Colors.BG_MAIN); self.right_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.page_screening = self.create_screening_page(); self.page_deep_analysis = self.create_deep_analysis_page()
        self.page_inspiration = self.create_inspiration_page(); self.page_character = self.create_character_page()
        self.page_architecture = self.create_architecture_page(); self.page_blueprint = self.create_blueprint_page()
        self.page_draft = self.create_draft_page(); self.page_review = self.create_review_page()
        self.page_revision = self.create_revision_page(); self.page_ai_detect = self.create_ai_detect_page()
        self.page_settings = self.create_settings_page(); self.page_placeholder = self.create_placeholder_page()
        self.show_page_screening()

    def create_card(self, parent, title=None):
        card = tk.Frame(parent, bg=Colors.CARD_BG, bd=0, highlightthickness=1, highlightbackground=Colors.BORDER)
        if title:
            tb = tk.Frame(card, bg=Colors.ACCENT_LIGHT, height=36); tb.pack(fill=tk.X); tb.pack_propagate(False)
            tk.Label(tb, text=f"  {title}", font=StyleConfig.FONT_MENU, bg=Colors.ACCENT_LIGHT, fg=Colors.TEXT_TITLE, anchor='w').pack(side=tk.LEFT, fill=tk.Y)
            tk.Frame(card, bg=Colors.BORDER, height=1).pack(fill=tk.X)
        return card
    def create_styled_button(self, parent, text, command, bg_color=None):
        bg = bg_color if bg_color else Colors.CARD_BG; fg = Colors.WHITE if bg_color else Colors.TEXT_TITLE
        fb = tk.Frame(parent, bg=bg, bd=0); btn = tk.Button(fb, text=text, command=command, bg=bg, fg=fg, font=StyleConfig.FONT_BODY, bd=0, padx=20, pady=8, cursor='hand2')
        btn.pack(fill=tk.BOTH, expand=True); return fb, btn

    # ---------- 页面切换 ----------
    def show_page(self, page):
        for child in self.right_area.winfo_children(): child.pack_forget()
        page.pack(fill=tk.BOTH, expand=True)
        page.pack(fill=tk.BOTH, expand=True)
    def show_page_screening(self): self.show_page(self.page_screening); self.refresh_doc_lists()
    def show_page_deep_analysis(self): self.show_page(self.page_deep_analysis); self.refresh_doc_lists()
    def show_page_inspiration(self): self.show_page(self.page_inspiration); self.refresh_inspiration_list()
    def show_page_character(self): self.show_page(self.page_character); self.refresh_character_list()
    def show_page_architecture(self): self.show_page(self.page_architecture); self.refresh_architecture_lists()
    def show_page_blueprint(self): self.show_page(self.page_blueprint); self.refresh_blueprint_lists()
    def show_page_draft(self): self.show_page(self.page_draft); self.refresh_draft_lists()
    def show_page_review(self): self.show_page(self.page_review); self.refresh_review_lists()
    def show_page_revision(self): self.show_page(self.page_revision); self.refresh_revision_lists()
    def show_page_ai_detect(self): self.show_page(self.page_ai_detect); self.refresh_ai_detect_lists()
    def show_settings(self): self.show_page(self.page_settings)
    def show_placeholder(self): self.show_page(self.page_placeholder)

    def create_placeholder_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="🚧 临门终审", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        tk.Label(page, text="功能开发中，敬请期待...", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=30)
        return page

    def refresh_doc_lists(self):
        self.doc_manager.sync_with_folder(); titles = [d['title'] for d in self.doc_manager.get_all_documents()]
        for attr in ['doc_combo_screening', 'doc_combo_deep']:
            if hasattr(self, attr): getattr(self, attr)['values'] = titles
            if titles and hasattr(self, attr): getattr(self, attr).set(titles[0])
    def on_select_doc_screening(self, event=None): self._load_doc(self.doc_combo_screening, self.preview_text)
    def on_select_doc_deep(self, event=None): self._load_doc(self.doc_combo_deep, None)
    def _load_doc(self, combo, preview_widget=None):
        title = combo.get()
        if not title: return
        self.current_book_title = title; content = self.doc_manager.get_document_content(title)
        self.current_book_content = content if content else ""
        if preview_widget: preview_widget.delete(1.0, tk.END); preview_widget.insert(tk.END, self.current_book_content)
    def upload_document(self):
        fp = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        if not fp: return
        title = os.path.splitext(os.path.basename(fp))[0]
        if title in [d['title'] for d in self.doc_manager.get_all_documents()]: messagebox.showwarning("提示", f"文档「{title}」已存在"); return
        content = None
        for enc in ['utf-8', 'gbk', 'gb2312', 'gb18030']:
            try:
                with open(fp, 'r', encoding=enc) as f: content = f.read()
                break
            except: continue
        if content is None: messagebox.showerror("错误", "无法读取文件"); return
        self.doc_manager.upload_document(title, content); self.refresh_doc_lists()
        messagebox.showinfo("成功", f"「{title}」已收入书架")
    def get_llm(self, max_tokens=8192):
        return SimpleLLM(self.api_key.get().strip(), self.base_url.get().strip(), self.model_name.get().strip(), self.temp.get(), max_tokens)
    def get_llm_for(self, model_key, max_tokens=8192):
        """根据页面key获取对应的LLM实例"""
        model_id = getattr(self, f"model_{model_key}").get()
        if model_id in self.MODEL_PRESETS:
            _, url, model_name = self.MODEL_PRESETS[model_id]
        else:
            url = self.base_url.get()
            model_name = self.model_name.get()
        return SimpleLLM(self.api_key.get().strip(), url, model_name, self.temp.get(), max_tokens)

    def _extract_world_rules_from_text(self, text):
    
        rules = []
        for m in re.findall(r'(?:第[一二三四五\d]条铁律|铁律\s*[：:]\s*)[：:\s]*([^\n]+)', text):
            r = m.strip()
            if r and len(r) <= 50: rules.append(f"- {r}")
        return "\n".join(rules) if rules else "待从文本中提取"
    def _extract_book_title(self, result):
        for p in [r'\*\*书名[：:]\*\*\s*[《]?(.+?)[》]?(?:\n|$)', r'书名[：:]\s*[《]?(.+?)[》]?(?:\n|$)']:
            m = re.search(p, result)
            if m:
                t = m.group(1).strip().strip('《》').strip()
                if t and len(t) <= 30: return t
        return ""

    # ---------- 预判筛查页面 ----------
    def create_screening_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="📋 预判筛查", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        tk.Label(page, text="快速判断一本书是否值得深度拆解", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=30)
        card1 = self.create_card(page, "选择文档"); card1.pack(fill=tk.X, padx=30, pady=(10, 10))
        row1 = tk.Frame(card1, bg=Colors.CARD_BG); row1.pack(fill=tk.X, padx=20, pady=15)
        tk.Label(row1, text="文档：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(side=tk.LEFT)
        self.doc_combo_screening = ttk.Combobox(row1, width=50, state="readonly", font=StyleConfig.FONT_BODY)
        self.doc_combo_screening.pack(side=tk.LEFT, padx=10); self.doc_combo_screening.bind('<<ComboboxSelected>>', self.on_select_doc_screening)
        self.create_styled_button(row1, "上传文档", self.upload_document)[0].pack(side=tk.LEFT, padx=5)
        self.create_styled_button(row1, "刷新", self.refresh_doc_lists)[0].pack(side=tk.LEFT, padx=5)
        card2 = self.create_card(page, "内容预览"); card2.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        self.preview_text = scrolledtext.ScrolledText(card2, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.preview_text.pack(fill=tk.BOTH, expand=True)
        card3 = self.create_card(page, "诊断结论"); card3.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        self.diagnosis_text = scrolledtext.ScrolledText(card3, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.diagnosis_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.create_styled_button(btn_frame, "开始预判筛查", self.run_diagnosis, "#90EE90")[0].pack(side=tk.LEFT)
        self.diag_status = tk.Label(btn_frame, text="就绪", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.diag_status.pack(side=tk.LEFT, padx=20); self.diag_progress = ttk.Progressbar(btn_frame, length=300, mode='indeterminate')
        return page

    # ---------- 深度拆解页面 ----------
    def create_deep_analysis_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="📖 深度拆解", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        tk.Label(page, text="叙事机制 + 情感引擎完整分析", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=30)
        card1 = self.create_card(page, "选择文档"); card1.pack(fill=tk.X, padx=30, pady=(10, 10))
        row1 = tk.Frame(card1, bg=Colors.CARD_BG); row1.pack(fill=tk.X, padx=20, pady=15)
        tk.Label(row1, text="文档：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(side=tk.LEFT)
        self.doc_combo_deep = ttk.Combobox(row1, width=50, state="readonly", font=StyleConfig.FONT_BODY)
        self.doc_combo_deep.pack(side=tk.LEFT, padx=10); self.doc_combo_deep.bind('<<ComboboxSelected>>', self.on_select_doc_deep)
        self.analyze_progress = ttk.Progressbar(page, length=1200, mode='indeterminate')
        self.analyze_progress.pack(fill=tk.X, padx=30, pady=(0, 5))
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 10))
        self.analyze_btn = tk.Button(btn_frame, text="开始深度拆解", command=self.run_deep_analysis, bg="#90EE90", fg=Colors.TEXT_TITLE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2')
        self.analyze_btn.pack(side=tk.LEFT)
        self.analyze_status = tk.Label(btn_frame, text="就绪", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.analyze_status.pack(side=tk.LEFT, padx=20)
        card2 = self.create_card(page, "拆书分析报告"); card2.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        self.analysis_text = scrolledtext.ScrolledText(card2, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.analysis_text.pack(fill=tk.BOTH, expand=True)
        save_frame = tk.Frame(page, bg=Colors.BG_MAIN); save_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.create_styled_button(save_frame, "保存报告", self.save_analysis_result, Colors.ACCENT)[0].pack(side=tk.LEFT)
        return page

    # ---------- 系统设置 + 占位 ----------
    def create_settings_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="⚙️ 系统设置", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))

        # API配置
        card1 = self.create_card(page, "API 配置"); card1.pack(fill=tk.X, padx=30, pady=(0, 10))
        form = tk.Frame(card1, bg=Colors.CARD_BG); form.pack(fill=tk.X, padx=30, pady=20)
        for i, (label, var, width, show) in enumerate([("API Key：", self.api_key, 50, True), ("Base URL：", self.base_url, 50, False), ("模型名称：", self.model_name, 30, False)]):
            tk.Label(form, text=label, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY, anchor='e', width=12).grid(row=i, column=0, pady=6, sticky='e')
            tk.Entry(form, textvariable=var, width=width, show="*" if show else "", bg=Colors.WHITE, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY, bd=1, relief='solid').grid(row=i, column=1, padx=10, pady=6, sticky='w')
        tk.Label(form, text="Temperature：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY, anchor='e', width=12).grid(row=3, column=0, pady=6)
        ttk.Scale(form, from_=0.0, to=1.0, variable=self.temp, orient=tk.HORIZONTAL, length=200).grid(row=3, column=1, padx=10, pady=6)

        # 各页面模型分配
        card2 = self.create_card(page, "各页面模型分配"); card2.pack(fill=tk.X, padx=30, pady=(0, 10))
        model_form = tk.Frame(card2, bg=Colors.CARD_BG); model_form.pack(fill=tk.X, padx=30, pady=20)
        model_options = list(self.MODEL_PRESETS.keys())
        pages = [
            ("预判筛查", self.model_screening), ("深度拆解", self.model_deep),
            ("灵感提炼", self.model_inspiration), ("角色塑形", self.model_character),
            ("骨架搭建", self.model_architecture), ("脉络铺设", self.model_blueprint),
            ("血肉填充", self.model_draft), ("火眼审稿", self.model_review),
            ("回炉锻造", self.model_revision), ("AI品测", self.model_ai_detect),
        ]
        for i, (name, var) in enumerate(pages):
            row, col = i // 2, (i % 2) * 2
            tk.Label(model_form, text=f"{name}：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_SMALL, anchor='e', width=10).grid(row=row, column=col, pady=3, sticky='e')
            combo = ttk.Combobox(model_form, textvariable=var, values=model_options, state="readonly", width=15, font=StyleConfig.FONT_SMALL)
            combo.grid(row=row, column=col+1, pady=3, sticky='w', padx=(5, 15))

        # 保存按钮
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 20))
        self.create_styled_button(btn_frame, "保存配置", lambda: [self.save_llm_config(), messagebox.showinfo("成功", "配置已保存")], Colors.ACCENT)[0].pack(side=tk.LEFT)
        return page

    # ============ 预判筛查完整版执行方法 ============
    def run_diagnosis(self):
        if not self.current_book_content: messagebox.showwarning("提示", "请先选择文档"); return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        self.diag_status.config(text="正在诊断..."); self.diag_progress.pack(fill=tk.X, pady=(5, 0)); self.diag_progress.start(8)
        self.diagnosis_text.delete(1.0, tk.END); self.diagnosis_text.insert(tk.END, "正在研判此书是否值得拆解，请稍候...\n")
        def task():
            try:
                llm = self.get_llm_for("screening", max_tokens=4096)
                prompt = f"""你是一位资深小说策划师，曾参与多部畅销书的选题策划和作者培养。你的核心能力不是判断一本书"好不好看"，而是判断一本书"值不值得拆"——即它的成功要素中，有多少是可以通过技术分析提取出来、迁移到另一部作品中的。你的判断必须冷静、务实、不迎合。面对一部爆款书，你敢于说"这书卖得好但学不到东西"。面对一部冷门书，你能发现"虽然不火但某个技术点含金量极高"。

【关于材料】你收到的是按策略提取的关键数据集（全书章节列表、第1-3章、每章结尾500字+开头第一段、最后2章），不是全书完整文本。如果判断依赖中间章节但材料缺失，请基于现有材料推断并标注"建议补充章节X确认"。

【全书章节列表】{self.current_book_content[:500] if len(self.current_book_content) > 500 else ""}
【材料全文】{self.current_book_content[:15000]}

---

## 第一部分：五个核心问题（每个问题必须从三个层次回答）

### 问题1：这本书的核心卖点是什么？它可迁移吗？
- 卖点本身：用一句话概括这本书最吸引读者的点。不是"写得好"，而是"让读者体验到______"或"满足了读者的______需求"。
- 卖点类型判断：这个卖点是一个可以迁移的"技术动作"（如"用XX手法在每章结尾制造信息不对称"），还是不可迁移的"内容设定"（如"主角是特种兵"）？判断标准：如果换一个世界观/题材，这个卖点还能用吗？
- 迁移难度评估：如果要把这个卖点迁移到另一个题材/世界观中，需要做哪些调整？调整难度大吗？

### 问题2：这本书最值得学的技术是什么？它可以练习吗？
- 技术定位：找出一个这本书做得特别好、在同类型作品中不常见的技术点。指明具体体现在哪些章节。
- 可拆解性：这个技术能否被拆解为具体的、可练习的动作步骤？如果能，写出来：第一步做什么，第二步做什么，第三步做什么。如果不能，说明原因。
- 学习门槛：一个写作新手要掌握这个技术，大概需要多长时间？过程中最容易卡在哪一步？

### 问题3：这本书最大的短板是什么？它和卖点绑定了吗？
- 短板定位：从材料中判断，读者最可能在什么位置弃书？具体到章节区间。弃书原因是什么？（节奏拖沓/情节不合逻辑/人设崩塌/爽点疲劳/待遇到期/信息轰炸）
- 修复难度：这个短板是结构性问题（必须大改才能修复）还是节奏性问题（微调即可）？
- 绑定关系：这个短板和核心卖点是不是同一个设计的两面？比如"爽感全靠金手指碾压"带来了前期爽但后期无聊——改掉短板会不会同时毁掉卖点？

### 问题4：这本书的成功，类型红利和技术红利各占多少？
- 类型红利评估：这个类型本身的市场热度如何？这本书是否恰好踩中了某个类型风口？如果这个类型凉了，这本书的吸引力会打几折？
- 技术红利评估：抛开类型的加持，这本书本身有哪些写得好的地方？这些技术点中，哪些是该类型作品的"基本功"（同类型都会），哪些是这本书独有的"加分项"？
- 比例判断：如果这本书的成功是100%，粗略估计类型红利占___%，技术红利占___%，作者个人天赋占___%。三项加起来应为100%。

### 问题5：综合判断——值不值得拆？
- A. 值得完整拆解：技术含金量高，可复用的东西多，短板不致命或可规避。请指明最值得拆的2-3个技术点。
- B. 只学某个特定技术点：整体一般，但某个方面特别突出。请指明是哪个技术点。
- C. 不值得拆：技术上没亮点，或成功主要靠天赋/类型红利。请说明最主要的原因。

---

## 第二部分：六项指标百分制打分（每项0-100分，必须有具体给分理由和分档依据）

### 指标1：卖点可迁移性（0-100分）
- 90-100分：卖点是纯粹的技术动作，换任何一个题材都能用。
- 70-89分：卖点主要是技术动作，但需要根据题材做适配调整。
- 50-69分：卖点部分绑定在设定上，迁移后效果会打折扣。
- 30-49分：卖点高度依赖具体设定，迁移难度大。
- 0-29分：卖点完全绑定在具体设定上，离开这个设定就失效。
- 你的打分：___分 + 理由

### 指标2：技术可复制性（0-100分）
- 90-100分：技术可以拆解为清晰的动作步骤，新手照着练一个月就能掌握。
- 70-89分：技术可拆解，但需要3-6个月刻意练习才能掌握。
- 50-69分：技术可部分拆解，但核心依赖经验判断，需要长期积累。
- 30-49分：技术难以拆解，主要靠作者的直觉和天赋。
- 0-29分：技术完全依赖作者的个人天赋或多年经验，无法通过练习复制。
- 你的打分：___分 + 理由

### 指标3：短板可规避性（0-100分）
- 90-100分：短板完全是独立的，避开它不会影响核心卖点的发挥。
- 70-89分：短板和卖点有一定关联，但可以通过结构调整绕过。
- 50-69分：短板和卖点有较强关联，规避需要牺牲部分卖点效果。
- 30-49分：短板和卖点高度绑定，学卖点大概率继承短板。
- 0-29分：短板和核心卖点完全绑定，学卖点就必然继承短板。
- 你的打分：___分 + 理由

### 指标4：技术红利占比（0-100分）
- 90-100分：成功完全靠技术，类型和天赋贡献可以忽略。
- 70-89分：技术贡献占主导，类型和天赋提供辅助。
- 50-69分：技术、类型、天赋各占约三分之一。
- 30-49分：类型红利或天赋主导，技术只是辅助。
- 0-29分：成功完全靠类型风口或作者天赋，技术上没有可学之处。
- 你的打分：___分 + 理由

### 指标5：分析材料充足度（0-100分）
- 90-100分：材料充足，判断有充分依据。
- 70-89分：材料基本够用，个别判断需要补充确认。
- 50-69分：材料有缺口，部分判断基于推断。
- 30-49分：材料明显不足，多个判断依赖猜测。
- 0-29分：材料严重不足，判断主要靠猜测。
- 你的打分：___分 + 理由（如果低于50分说明需要补充哪些材料）

### 指标6：综合推荐度（0-100分）
- 90-100分：强烈推荐，这本书是绝佳的学习对象。
- 70-89分：推荐拆解，值得投入时间。
- 50-69分：可以拆，但只关注特定技术点即可。
- 30-49分：不太推荐，投入产出比不高。
- 0-29分：强烈不建议，花时间拆这本书纯属浪费。
- 你的打分：___分 + 理由

---

## 第三部分：最终判定

总分：___/600分 | 通过标准（必须同时满足以下三个条件）：
1. 总分≥420分（百分制换算70分）2. "技术可复制性"单项≥60分 3. "技术红利占比"单项≥50分
换算为百分制：总分÷6 = ___分

最终判定：
- 百分制≥75分且三个条件全部满足 → ✅ 通过，建议完整拆解
- 百分制60-74分，或条件1满足但条件2或3不满足 → ⚠️ 有条件通过，建议只拆特定技术点（请指明）
- 百分制<60分 → ❌ 不通过，不建议拆解

如果最终判定的结论与问题5的选项不一致，请用一句话解释为什么。

---

【输出要求】五个问题逐一回答禁止跳过任何子问题，六项指标逐项打分每项必须有具体的给分理由，最终判定明确给出✅/⚠️/❌。总字数不超过1500字。直接输出，不要额外解释。"""
                result = llm.chat(prompt)
                score_match = re.search(r'换算为百分制[：:]\s*(\d+)', result)
                total_score = int(score_match.group(1)) if score_match else 0
                pass_match = re.search(r'最终判定[：:]\s*(.+)', result)
                passed = bool(pass_match and '通过' in pass_match.group(1))
                self.diagnosis_result = {'passed': passed, 'total_score': total_score, 'raw_result': result, 'book_title': self.current_book_title}
                self.root.after(0, lambda: self.diagnosis_text.delete(1.0, tk.END))
                self.root.after(0, lambda: self.diagnosis_text.insert(tk.END, result))
                self.root.after(0, lambda: self.diag_status.config(text=f"诊断完成 · {total_score}分 · {'值得深读' if passed else '建议另选'}", fg=Colors.SUCCESS if passed else Colors.ERROR))
                self.save_diagnosis_result(result, self.current_book_title, total_score)
            except Exception as e:
                self.root.after(0, lambda: self.diagnosis_text.insert(tk.END, f"\n诊断出错：{e}"))
            finally: self.root.after(0, lambda: self.diag_progress.stop()); self.root.after(0, lambda: self.diag_progress.pack_forget())
        threading.Thread(target=task, daemon=True).start()

       # ============ 深度拆解完整版执行方法 ============
    def _extract_analysis_datasets(self, content):
        lines = content.split('\n')
        chapter_titles = []
        for i, line in enumerate(lines):
            if re.match(r'^第[一二三四五六七八九十百千万\d]+章', line.strip()): chapter_titles.append(f"{line.strip()} | {lines[i+1].strip() if i+1 < len(lines) else ''}")
        chapter_list = '\n'.join(chapter_titles) if chapter_titles else "未能自动识别章节列表"
        chapters_collected = []; current_chapter = []; chapter_count = 0
        for line in lines:
            if re.match(r'^第[一二三四五六七八九十百千万\d]+章', line.strip()):
                if chapter_count < 3 and current_chapter: chapters_collected.append('\n'.join(current_chapter)); current_chapter = []
                chapter_count += 1
            current_chapter.append(line)
        if chapter_count < 3 and current_chapter: chapters_collected.append('\n'.join(current_chapter))
        opening_chapters = '\n\n'.join(chapters_collected) if chapters_collected else content[:5000]
        hooks_data = []; chapter_start = []; chapter_end = []
        for line in lines:
            if re.match(r'^第[一二三四五六七八九十百千万\d]+章', line.strip()):
                if chapter_end: hooks_data.append(f"=== 第{len(chapter_start)}章结尾 ===\n{''.join(chapter_end[-50:]) if len(chapter_end)>50 else ''.join(chapter_end)}")
                if chapter_start: hooks_data.append(f"=== 第{len(chapter_start)}章开头 ===\n{chapter_start[0]}")
                chapter_start = [line]; chapter_end = []
            elif chapter_start: chapter_start.append(line); chapter_end.append(line)
        if chapter_end: hooks_data.append(f"=== 第{len(chapter_start)}章结尾 ===\n{''.join(chapter_end[-50:]) if len(chapter_end)>50 else ''.join(chapter_end)}")
        if chapter_start: hooks_data.append(f"=== 第{len(chapter_start)}章开头 ===\n{chapter_start[0]}")
        hooks_text = '\n'.join(hooks_data) if hooks_data else "钩子数据集提取失败"
        total_len = len(content)
        return chapter_list, opening_chapters, hooks_text, content[:min(int(total_len*0.2), 30000)], content[-min(int(total_len*0.1), 10000):]

    def run_deep_analysis(self):
        if not self.current_book_content: messagebox.showwarning("提示", "请先选择文档"); return
        self.analyze_btn.config(state=tk.DISABLED); self.analyze_status.config(text="正在提取数据...")
        self.analyze_progress.pack(fill=tk.X, padx=30, pady=(0,5)); self.analyze_progress.start(8)
        self.analysis_text.delete(1.0, tk.END)
        self.analysis_text.insert(tk.END, f"《{self.current_book_title}》拆书报告\n{'─'*50}\n\n正在提取分析数据集……\n")
        def task():
            try:
                chapter_list, opening_chapters, hooks_dataset, key_chapters, closing_chapters = self._extract_analysis_datasets(self.current_book_content)
                self.root.after(0, lambda: self.analysis_text.insert(tk.END, "数据集提取完成，正在进行深度拆解……\n\n"))
                prompt = f"""你是一位资深小说编辑。在分析一部作品时，你遵循一套严格的思考程序：1.先定位，再解释——找到原文中的具体段落作为依据，然后说明作者为什么这样做、效果如何，不凭空评价。2.不只说"好"，要拆"怎么好"——每一个判断都必须翻译成可操作的技术动作。比如不说"节奏好"，而说"紧张场景用短句加速，每句不超过15字，共持续7句后用一个长句刹车，让读者有喘息"。3.不只分析，还要归档——每个发现都要归类到可复用的叙事模式中，方便后续直接套用。4.发现问题时，指出具体的改进方向——不说"这里有问题"，而说"如果调整XX，效果会从A变成B"。

请对以下材料进行完整的深度拆解，分为两大部分：

**第一部分（叙事机制）**：作者用了什么技术手段，让读者产生"停不下来"的阅读行为？
**第二部分（情感引擎）**：作者用了什么内容设计，让读者产生"放不下"的情感投入？

---

【关于你收到的分析材料】你收到的不是全书完整文本，而是按以下策略提取的关键数据集：1.全书章节列表——每一章的标题或编号，附该章第一句话，用于判断整体结构、节奏分布、章节功能定位。2.第1-3章完整内容——用于分析开篇机制、主角出场、前三章冲突布局。3.钩子数据集——每章的结尾500字和开篇第一段，用于分析章与章之间的悬念接力、节奏切换、信息释放策略。4.关键章节完整内容——由预处理程序根据关键词定位提取的金手指相关、人物首次出场、世界观揭示、情绪爆发等关键节点章节。5.最后2章完整内容——用于分析收束方式、伏笔回收、主题升华。

重要提示：如果你的分析需要某章完整内容但材料中只有该章的钩子数据，请基于已有信息做判断，并标注"基于钩子数据推断，如需确认请参考原文章节X"。如果某个分析维度在当前材料中找不到足够依据，不要编造，直接标注"当前材料不足，建议补充章节X的完整内容"。

---

【全书章节列表】
{chapter_list}

【第1-3章完整内容】
{opening_chapters}

【钩子数据集——每章结尾500字+开篇第一段】
{hooks_dataset}

【关键章节完整内容——金手指相关、人物首次出场、世界观揭示、情绪爆发章节】
{key_chapters}

【最后2章完整内容】
{closing_chapters}

---

# 第一部分：叙事机制拆解

## 一、开篇机制——前300字如何建立阅读契约

### 1.1 第一句话的意图
- 原文第一句话是什么？它制造了什么疑问？
- 它向读者承诺了什么类型的阅读体验？（悬念/共情/好奇/紧张/幽默/震撼）
- 如果换成另一种开头方式，效果会损失什么？

### 1.2 前300字的三重任务完成度
逐项检查：
- "谁"：读者是否对主角有了清晰的初印象？这个印象包括什么？（身份/处境/性格的哪一面）
- "在哪"：读者是否能脑补出场景？场景描写用了什么手法？（白描/氛围渲染/细节特写）
- "要干什么"：读者是否感知到了一个即将展开的方向？这个方向是明确的还是模糊的？
- 如果某项未完成，对后续阅读的影响是什么？如何补上？

### 1.3 主角出场的印象管理
- 主角在第几段出场？出场方式是什么？（日常/危机/特殊事件）
- 出场时展示的第一个特质是什么？这个特质是主角的核心性格还是阶段性状态？
- 作者用了什么手法让读者在出场时就对主角产生兴趣？从中识别出至少两种具体手法（动作塑造/内心独白/他人评价/环境烘托/反差设计），各举原文例子。
- 这个出场设计给后续的成长弧线埋下了什么暗示？

### 1.4 前三章的冲突播种
- 核心冲突在第几章被抛出？抛出方式是什么？（直接呈现/暗示/通过他人之口）
- 前三章埋下了哪些伏笔？每个伏笔在后续是否被回收？
- 前三章是否展现了"正常世界"与"即将打破的平衡"？两个状态之间的对比是否清晰？
- 第一章结尾、第二章结尾、第三章结尾分别给读者留下了什么期待？三个期待之间是递进关系还是并列关系？

## 二、钩子接力机制——章与章之间的阅读惯性

### 2.1 钩子类型全扫描
逐章分析每章结尾使用的钩子类型，标注钩子类型和是否在下一章被承接：
- 悬念钩子（制造信息不对称，读者想知道答案）
- 情感钩子（让读者关心角色的命运走向）
- 冲突钩子（展示即将爆发的矛盾）
- 对话钩子（暗示性对话中途断开）
- 动作钩子（动作进行到一半时断开）
- 反转钩子（突然揭示意外信息）
- 奖励钩子（暗示读者期待的爽点即将到来）
- 问题钩子（角色面临两难选择）

### 2.2 钩子接力链条
- 画出完整的"钩子接力图"：第1章结尾悬念A → 第2章开篇如何承接A，同时制造新悬念B → 第3章开篇如何承接B……
- 链条中是否存在"断点"（某章结尾没有钩子，或某章开篇没有承接上一章的悬念）？
- 如果存在断点，是作者故意的节奏调控（喘息设计），还是疏忽？请判断并说明理由。

### 2.3 钩子强度的变化曲线
- 给每章结尾钩子的强度打分（1-10分），画出强度变化曲线。
- 这条曲线的形状是什么？（递增型/波浪型/前强后弱型/前弱后强型）
- 最强钩子出现在哪几章？这几章在整体故事结构中处于什么位置？
- 钩子强度是否与情节的重要性匹配？有没有重要情节用了弱钩子、过渡章节用了强钩子的错配？

### 2.4 钩子类型轮换策略
- 作者是否有意轮换钩子类型？连续两章使用同类型钩子的情况多吗？
- 如果存在同类型连续使用，是否导致了审美疲劳？
- 提炼这本书的钩子使用公式：主要依赖哪2-3种钩子？辅助使用哪几种？多久轮换一次？

### 2.5 可复用的钩子策略
- 这本书最常用的钩子类型是什么？
- 这种类型是否可迁移到其他题材？
- 如果模仿这本书的钩子策略，核心公式是什么？

## 三、节奏调控机制——快与慢的切换逻辑

### 3.1 宏观节奏分段
将全书分为几个节奏阶段，标明每个阶段的章节区间和节奏特征：
- 铺垫期（第几章到第几章）：节奏特征是什么？主要任务是什么？
- 加速期（第几章到第几章）：什么事件触发了加速？加速的幅度有多大？
- 高潮期（第几章到第几章）：节奏如何推到顶点？是单峰还是多峰？
- 喘息期（第几章到第几章）：高潮后如何让读者休息？喘息的方式是什么？
- 收束期（第几章到第几章）：节奏如何回落？回落的幅度和速度如何？

### 3.2 节奏切换的触发条件
- 作者在什么类型的节点切换节奏？找出至少三种触发条件（如：战斗结束后/真相揭示后/新角色登场时/主角做出重大决定时），每种各举一个原文例子。
- 快节奏段落的持续时间通常多长？慢节奏段落呢？两者的比例大概是多少？
- 是否存在"连续快节奏超过5章"或"连续慢节奏超过3章"的情况？如果是，效果如何？是否造成了疲劳或拖沓？

### 3.3 微观节奏技术
从材料中找例子分析：
- 紧张场景：句子长度是否明显缩短？平均每句多少字？是否使用了短段（一句话一段）？
- 舒缓场景：句子是否明显拉长？有没有用环境描写或内心独白来降速？
- 节奏转换处：作者用什么信号告诉读者"节奏要变了"？（空行/分隔符/场景切换/时间跳跃/视角切换）

### 3.4 中段节奏检验
- 从章节列表和钩子数据集中判断：中段章节（全书1/3到2/3位置）是否存在节奏问题？
- 如果有"中段疲软"的迹象，是什么原因造成的？（冲突密度下降/爽点间隔过大/支线干扰主线/重复同类型事件）
- 作者有没有使用什么技巧来缓解中段疲软？

## 四、信息释放策略——读者知道什么、不知道什么

### 4.1 信息不对称的类型分布
找出书中使用的信息不对称方式，每种举一个原文例子：
- 读者知道、主角不知道（戏剧反讽）：效果是什么？
- 主角知道、读者不知道（悬念留白）：效果是什么？
- 主角和读者都不知道，但某个配角知道：效果是什么？
- 所有人都不知道，等待揭示：效果是什么？

### 4.2 世界观的释放节奏
- 核心设定分别在以下哪些章节被揭示？每次揭示了多少信息？
  - 世界观的基本规则：第___章，揭示方式：______
  - 力量体系/社会结构：第___章，揭示方式：______
  - 隐藏的真相/被掩盖的历史：第___章，揭示方式：______
- 有没有一次释放过多信息导致"信息轰炸"？如果有，具体在哪一章？
- 有没有一个关键信息被反复暗示但迟迟不揭示？吊胃口的效果如何？持续了多少章？

### 4.3 伏笔与回收机制
- 找出至少3个跨章节的伏笔，逐一分析：伏笔埋在哪一章、用什么方式埋下的（明示/暗示/不经意间带过）、在哪一章回收、中间间隔了多少章、回收时是否有"恍然大悟"的效果。
- 伏笔埋下时的隐蔽程度如何？是细心读者能察觉，还是必须读到回收处才知道那是伏笔？
- 有没有埋了但没回收的伏笔？如果有，列出具体章节和内容。

## 五、章节设计策略

### 5.1 章节内部结构模式
- 每章内部是否有可识别的固定结构？如有，画出模式图（如：承接上章30%→发展40%→小冲突20%→结尾悬念10%）。
- 这个模式是严格遵循的还是灵活变化的？哪些章节打破了这个模式？打破的效果如何？

### 5.2 章节标题的功能分析
- 标题的类型是什么？（序号/短语/一句话/无标题/双标题）
- 标题是否承担了吸引点击的功能？是否在发布平台上有SEO考量？
- 如果去掉所有标题重新读，章节边界是否仍然清晰？

### 5.3 断章位置的选择逻辑
- 作者最常在什么位置断章？从材料中统计断章位置的类型分布：悬念点占比___%、情绪高点占比___%、事件收束点占比___%、信息揭示点占比___%
- 哪种断章方式的效果最好？为什么？
- "硬断"（在读者最想知道后续时强行断开）的比例是多少？是否使用过度？

### 5.4 分章长度与节奏的匹配
- 每章字数是否稳定？波动范围是多少？
- 高潮章节是否明显更长或更短？过渡章节呢？
- 分章长度是否与内容节奏匹配？有没有该长却短、该短却长的错配？

## 六、叙事视角与距离

### 6.1 视角选择与稳定性
- 用的是第几人称？是否全程稳定？
- 如果切换视角，切换的规则是什么？（按章节切换/按场景切换/在章节内切换）
- 视角切换是否清晰？读者会不会搞混"现在是谁在说话"？

### 6.2 叙事距离的动态控制
- 叙述者离主角有多近？近距离（能直接看到内心活动）、中距离（能看到行为和对话，偶尔透露心理）、远距离（只能看到外部行为，完全旁观）
- 叙事距离是否随情节变化而调整？高潮时是否拉近？喘息时是否推远？
- 这种距离调控对读者的情感投入有什么影响？

### 6.3 读者代入的通道
- 读者主要通过什么通道代入主角？感官通道（共享所见所闻所感）/情感通道（共享情绪反应）/认知通道（共享判断和推理）/价值通道（认同选择和立场）
- 哪个通道是主要的？是否在关键时刻切换通道来增强代入感？

---

# 第二部分：情感引擎拆解

## 七、情绪累积与释放机制

### 7.1 情绪线的类型
- 这本书的主要情绪线是什么？（燃/虐/甜/爽/悬疑/温情）
- 是否有多条情绪线交织？如果有，它们如何交替？

### 7.2 情绪的累积方式
找出至少三个"情绪累积→释放"的完整周期，标注每个周期：
- 从第几章开始累积什么情绪？通过什么方式累积？（反复压制/逐步升级/对比反衬）
- 在第几章释放？释放的方式是什么？（爆发/揭示/达成/和解）
- 释放后给读者的情绪余味是什么？

### 7.3 情绪的节奏设计
- 相邻两个情绪释放点之间，间隔了多少章？间隔期间是什么情绪状态？
- 是否存在"连续释放"导致情绪疲劳，或"连续累积"导致压抑？
- 情感节奏警戒线：检查是否有连续3章以上情绪基调完全相同的情况

### 7.4 可复用的情绪公式
- 这本书最有效的情绪公式是什么？
- 如果用一句话概括：先让读者______，再让读者______，最后让读者______。

## 八、角色代入机制

### 8.1 主角的代入类型
- 读者代入主角的主要方式是：相似性代入/向往性代入/同情性代入/好奇性代入

### 8.2 代入感的具体建立手法
从关键章节中找出建立代入感的具体手法，每种举一个例子：
- 让主角的欲望清晰可理解 / 让主角在不公中保持尊严 / 让主角展示一个令人共鸣的弱点
- 让主角做出一个读者也会做的选择 / 让主角被更强者压制，激发读者的不平

### 8.3 代入感的维持与加深
- 随着故事推进，代入感是增强还是减弱？作者用什么方式防止代入疲劳？

## 九、爽点的情感本质

### 9.1 爽点类型与深层需求对应
逐一分析书中使用的爽点类型，并标注每种爽点满足的是读者的什么深层需求：
- 升级快感→成长需求 / 打脸快感→公平需求 / 认知快感→好奇需求 / 收集快感→占有需求
- 认同快感→归属需求 / 碾压快感→掌控需求 / 复仇快感→正义需求 / 守护快感→意义需求
- 装逼快感→尊重需求 / 解谜快感→秩序需求

### 9.2 爽点的情感前置条件
- 每种爽点在引发满足感之前，作者做了什么情感铺垫？
- 如果缺少前置铺垫，哪些爽点的效果打了折扣？

### 9.3 爽点的情感后劲
- 爽点过后，读者感受到的是空虚还是充实？如果充实，作者用什么方式延续了爽点的余味？

## 十、价值观锚点分析

### 10.1 作品的核心价值观
- 这本书在传递什么价值观？是通过情节让读者自己感受到的还是角色说出来的？

### 10.2 价值观的戏剧化呈现
- 找出至少两个"价值观冲突"的场景。冲突中作者是否让双方都有合理的理由？

### 10.3 价值观与目标读者的契合度
- 这本书的价值观和它的目标读者的生活处境有什么关联？

## 十一、金手指/核心优势的情感功能

### 11.1 判断是否存在金手指
- 从关键章节材料中是否检测到主角拥有某种特殊优势？（系统/重生/穿越/特殊天赋/特殊血脉/特殊道具/先知记忆/超常能力/特殊身份）
- 如果检测到→继续分析11.2和11.3。如未检测到→跳过11.2和11.3，改为分析11.4"无金手指时的替代情感引擎"

### 11.2 金手指的情感意义（如果存在）
- 金手指在情感上满足了读者什么？安全感/优越感/期待感。有没有因为太强而削弱紧张感？

### 11.3 金手指的情感风险（如果存在）
- 金手指是否削弱了读者的情感投入？作者用什么方式对冲这种风险？

### 11.4 无金手指时的替代情感引擎（如果不存在金手指）
- 没有金手指读者为什么仍然关心主角的成败？主角的核心优势是什么？
- 这种优势和金手指相比在情感调动上的差异是什么？金手指提供"安全期待"，无金手指提供"真实紧张"
- 作者如何在没有金手指的情况下制造"爽感"？靠智力碾压对手/意志力突破极限/人际关系赢得支持/道德选择赢得尊重——各举一个原文例子

## 十二、关键角色的情感功能

### 12.1 配角的情绪功能
列出2-3个主要配角，分析每个人物在情感上承担什么功能：导师型/搭档型/对手型/被保护者型/亦敌亦友型

### 12.2 反派的情感设计
- 反派是否让人"恨"？恨的基础是什么？是否让人"理解"？理解的基础是什么？
- 如果反派只有"恨"没有"理解"，是否影响了故事的深度？如果只有"理解"没有"恨"，是否削弱了爽感？

## 十三、对话与文笔的情感承载力

### 13.1 对话的情感传递效率
- 对话是否同时完成了多项任务？（推进情节+展示性格+传递情绪+暗示关系）
- 有没有只用对话就建立角色好感度的例子？有没有对话让读者"出戏"的情况？

### 13.2 描写的情绪染色能力
- 环境描写是否服务于情绪？有没有通过一个细节描写就让读者感受到强烈情绪的例子？

### 13.3 金句与记忆点
- 有没有让读者想划线、截图、引用的句子？这些句子在什么情绪节点出现？

## 十四、冲突的情感层次

### 14.1 三层冲突的情感重量
- 外在冲突（主角vs环境/敌人）给读者的情绪是紧张/愤怒/兴奋？
- 人际冲突（主角vs他人）给读者的情绪是揪心/矛盾/期待和解？
- 内在冲突（主角vs自己）给读者的情绪是心疼/共鸣/希望他战胜自己？

### 14.2 冲突解决的情感余味
- 每次冲突解决后，读者是感到"松了一口气"还是"意难平"？
- 如果存在"意难平"的设计，是作者故意的（为下一阶段蓄力），还是处理不当（逻辑不合理导致的情绪断裂）？

### 14.3 终极冲突的情感落点
- 整个故事最终的情感落点是什么？读者在读完最后一章时最大的感受是什么？这种感受是故事从一开始就承诺的吗？

---

## ★ 综合提炼：可复用写作模板

### 模板1：开篇公式
- 开场句式模板 / 主角出场时机与形象模板 / 冲突抛出节点模板 / 信息密度控制建议

### 模板2：章节节奏公式
- 每章内部结构：开头钩子→发展→小高潮→结尾悬念 / 具体节奏表

### 模板3：爽点安排公式
- 爽点频率建议 / 常见爽点类型及最佳插入位置

### 模板4：金手指设计公式（如有）
- 金手指类型建议 / 限制条件模板 / 成长解锁路线模板

### 模板5：人物塑造公式
- 主角：身份+性格+目标+弱点 / 配角：与主角关系+独立动机+功能定位 / 反派：动机+实力+与主角关系

### 模板6：完整故事大纲模板（可直接填空）

---

【输出要求】
1. 每个子项必须填满，禁止留空、禁止"同上""略"
2. 分析必须有原文依据，标明具体章节或段落位置
3. 每个发现都要指向可复用的技术动作，不说空话
4. 第一部分和第二部分必须完整输出，不可省略任何一个维度
5. 必须输出"综合提炼：可复用写作模板"部分
6. 总字数不少于5000字
7. 直接输出分析报告，不要加任何额外解释"""
                llm = self.get_llm(max_tokens=16384); result = llm.chat(prompt)
                self.root.after(0, lambda: self.analyze_progress.stop()); self.root.after(0, lambda: self.analyze_progress.pack_forget())
                full_report = f"《{self.current_book_title}》拆书报告\n分析时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n{'─'*50}\n\n{result}\n\n{'─'*50}\n报告完\n"
                self.root.after(0, lambda: self.analysis_text.delete(1.0, tk.END)); self.root.after(0, lambda r=full_report: self.analysis_text.insert(tk.END, r))
                self.root.after(0, lambda: self.analyze_status.config(text="拆解完成", fg=Colors.SUCCESS)); self.save_deep_analysis_result(full_report)
            except Exception as e:
                self.root.after(0, lambda: self.analysis_text.insert(tk.END, f"\n拆解出错：{e}")); self.root.after(0, lambda: self.analyze_status.config(text="拆解失败", fg=Colors.ERROR))
            finally: self.root.after(0, lambda: self.analyze_btn.config(state=tk.NORMAL)); self.root.after(0, lambda: self.analyze_progress.stop())
        threading.Thread(target=task, daemon=True).start()

    def save_diagnosis_result(self, result, book_title, score):
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__)); save_dir = os.path.join(base_dir, "file", "zhenduan"); os.makedirs(save_dir, exist_ok=True)
            with open(os.path.join(save_dir, f"{book_title}-诊断-{score}.txt"), 'w', encoding='utf-8') as f: f.write(result)
        except: pass

    def save_deep_analysis_result(self, content):
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__)); save_dir = os.path.join(base_dir, "file", "chaijie"); os.makedirs(save_dir, exist_ok=True)
            with open(os.path.join(save_dir, f"{self.current_book_title}-拆解.txt"), 'w', encoding='utf-8') as f: f.write(content)
        except: pass

    def save_analysis_result(self):
        content = self.analysis_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        self.save_deep_analysis_result(content); messagebox.showinfo("成功", "报告已保存")
    # ============ 💡 灵感提炼页面 ============
    def create_inspiration_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="💡 灵感提炼", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        main_frame = tk.Frame(page, bg=Colors.BG_MAIN); main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        left_card = self.create_card(main_frame, "选择拆书报告"); left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        sf = tk.Frame(left_card, bg=Colors.CARD_BG); sf.pack(fill=tk.X, padx=10, pady=(10, 5))
        tk.Label(sf, text="🔍", bg=Colors.CARD_BG, font=StyleConfig.FONT_BODY).pack(side=tk.LEFT)
        self.inspiration_search_var = tk.StringVar(); self.inspiration_search_var.trace('w', lambda *a: self.filter_inspiration_list())
        tk.Entry(sf, textvariable=self.inspiration_search_var, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, relief='solid', bd=1).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        lf = tk.Frame(left_card, bg=Colors.CARD_BG); lf.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.inspiration_listbox = tk.Listbox(lf, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, activestyle='none', bd=1, relief='solid')
        self.inspiration_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tk.Scrollbar(lf, orient=tk.VERTICAL, command=self.inspiration_listbox.yview).pack(side=tk.RIGHT, fill=tk.Y)
        self.inspiration_listbox.bind('<<ListboxSelect>>', self.on_select_inspiration)
        right_card = self.create_card(main_frame, "新书写作提示词"); right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        self.inspiration_result_text = scrolledtext.ScrolledText(right_card, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.inspiration_result_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.inspiration_btn = tk.Button(btn_frame, text="生成新书提示词", command=self.run_inspiration, bg="#90EE90", fg=Colors.TEXT_TITLE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.inspiration_btn.pack(side=tk.LEFT)
        self.inspiration_save_btn = tk.Button(btn_frame, text="保存提示词", command=self.save_inspiration_result, bg=Colors.ACCENT, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.inspiration_save_btn.pack(side=tk.LEFT, padx=10)
        self.inspiration_status = tk.Label(btn_frame, text="就绪 | 请先选择拆书报告", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.inspiration_status.pack(side=tk.LEFT, padx=20); self.inspiration_progress = ttk.Progressbar(btn_frame, length=300, mode='indeterminate')
        return page

    def refresh_inspiration_list(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)); chaijie_dir = os.path.join(base_dir, "file", "chaijie")
        self.inspiration_files = []
        if hasattr(self, 'inspiration_listbox'):
            self.inspiration_listbox.delete(0, tk.END)
            if os.path.exists(chaijie_dir):
                for fname in os.listdir(chaijie_dir):
                    if fname.endswith('.txt'): self.inspiration_files.append(fname); self.inspiration_listbox.insert(tk.END, fname.replace('.txt', ''))

    def filter_inspiration_list(self):
        keyword = self.inspiration_search_var.get().lower()
        if hasattr(self, 'inspiration_listbox'):
            self.inspiration_listbox.delete(0, tk.END)
            for fname in self.inspiration_files:
                if keyword in fname.lower(): self.inspiration_listbox.insert(tk.END, fname.replace('.txt', ''))

    def on_select_inspiration(self, event=None):
        sel = self.inspiration_listbox.curselection()
        if not sel: return
        self.current_inspiration_file = self.inspiration_files[sel[0]]
        self.inspiration_btn.config(state=tk.NORMAL)
        self.inspiration_status.config(text=f"已选择：{self.current_inspiration_file.replace('.txt', '')}")

    def run_inspiration(self):
        if not hasattr(self, 'current_inspiration_file') or not self.current_inspiration_file: return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(base_dir, "file", "chaijie", self.current_inspiration_file), 'r', encoding='utf-8') as f: analysis_content = f.read()
        except Exception as e: messagebox.showerror("错误", f"无法读取：{e}"); return
        self.inspiration_btn.config(state=tk.DISABLED); self.inspiration_save_btn.config(state=tk.DISABLED)
        self.inspiration_status.config(text="正在生成..."); self.inspiration_progress.pack(fill=tk.X, pady=(5, 0)); self.inspiration_progress.start(8)
        self.inspiration_result_text.delete(1.0, tk.END); self.inspiration_result_text.insert(tk.END, "正在生成新书写作提示词，请稍候...\n")
        def task():
            try:
                llm = self.get_llm_for("inspiration", max_tokens=16384)
                prompt = f"""你是一位专攻番茄小说平台的算法策划师。你的工作不是判断一本书"好不好看"，而是判断它"能不能跑通算法"。你擅长从成功作品的拆书报告中逆向工程出可复用的叙事公式，并基于这些公式生成全新的、数据友好的小说写作提示词。

下面是一份从成功作品中提取的深度拆书分析报告。请严格基于这份报告揭示的叙事规律和情感引擎，生成一份全新的、原创的小说写作提示词。

---

【创作约束——番茄小说平台】
- 目标读者：18-35岁，碎片化阅读，追求快速的情绪满足。
- 核心指标：完读率、追读率、书架比。你的每一个设计都必须服务于这三个数据。
- 开篇铁律：前三章必须让读者产生"我想知道后面发生了什么"的强烈欲望。
- 章节铁律：每章结尾必须卡悬念，驱动读者点下一章。
- 书名铁律：书名是吸引点击的第一要素，必须直接、有冲击力、包含类型关键词。
- 简介铁律：3行内讲清主角、困境、爽点，不给答案。

---

【反抄袭约束】
- 你必须生成完全原创的故事，不能使用原作品的任何具体剧情、人物姓名、地名、核心设定。
- 如果你发现自己生成的设定与原作相似度超过30%，请自动调整、更换元素。
- 生成完成后，请自查：是否有任何桥段、对话、冲突与原作雷同？如果有，请改写。

---

【拆书分析报告】
{analysis_content}

---

请按以下结构输出新书写作提示词，每个部分都必须填满：

## 一、书名
- 书名要求（二选一，优先类型A）：
  - 类型A（公式型）：场景/身份 + 冲突/动作 + 结果/爽点。示例：《退伍兵王横扫豪门》《开局签到一个亿》《被逐出宗门后我无敌了》《全球觉醒：我能看到隐藏属性》
  - 类型B（痛点型）：直接点出读者痛点+爽点。示例：《重生后我成了前夫的白月光》《退婚后我成了全球首富》
- 要求：3秒内让读者知道这是什么类型的故事，书名必须包含类型关键词。

## 二、简介
- 必须遵循番茄广告三段式，总字数100-200字：
  - 第一句：主角是谁+开局困境。让目标读者3秒内产生"这个处境我懂"的代入感。
  - 第二句：冲突爆发/机遇降临。直接点明爽点类型（打脸逆袭/身份反转/碾压对手/揭开秘密/逆天改命）。
  - 第三句：不给答案的悬念。让读者产生"然后呢？"的强烈好奇，必须点开第一章。

## 三、世界观核心规则（3-5条铁律）
- 第一条铁律：
- 第二条铁律：
- 第三条铁律：
- （如有更多，继续列出）
- 每条铁律不超过30字，必须清晰可执行。铁律是世界运行的底层逻辑，所有人物行为和情节冲突都必须受其约束。每条铁律必须能直接催生至少一个情节冲突。

## 四、开篇设计建议
- 建议采用什么手法开场？（悬念式/场景式/对话式/冲突式）
- 第一句话/第一段怎么写？
- 如何在开场300字内同时做到：建立氛围 + 制造疑问 + 让读者看到这个世界最吸引人的一角？
- 主角如何在第一章出场？出场时应该给读者留下什么第一印象？

## 五、章节节奏建议（100章，每章2500字，总字数约25万字）
- 整体节奏类型：（全程高能/慢热铺垫/张弛交替）
- 每章内部结构：开头钩子（衔接上章悬念）→发展推进→小高潮/小冲突→结尾悬念（为下章造钩子）
- 番茄平台适配：每章结尾必须卡悬念，驱动读者点下一章
- 节奏表（100章分为7个阶段）：
  | 章节区间 | 功能定位 | 节奏类型 | 番茄节点 |
  | 第1-10章 | 开篇铺垫 | 中速 | 前3章必须建立主角+冲突+期待 |
  | 第11-20章 | 第一次发展 | 提速 | 第10章左右出现第一个小爽点 |
  | 第21-35章 | 第一次高潮蓄力 | 张弛交替 | 番茄8万字验证期前积累爽感 |
  | 第36-50章 | 中段发展 | 张弛交替 | 番茄10万字首秀期，安排关键爽点 |
  | 第51-70章 | 中段转折 | 加速 | 世界观扩展，隐藏真相逐渐揭示 |
  | 第71-90章 | 高潮蓄力 | 紧张 | 各势力汇聚，冲突全面升级 |
  | 第91-100章 | 核心高潮+收束 | 爆发→回落 | 最终对决，伏笔回收，主题升华 |

## 六、爽点安排建议
- 爽点频率：小爽点每3-5章一个（让读者微微一笑）、中爽点每10-15章一个（让读者感到痛快）、大爽点每30-40章一个（让读者拍案叫绝）
- 爽点类型分布：
  | 爽点类型 | 出现章节（示例） | 具体设计 |
  | 升级快感 | 第5、15、30、50、70章 |  |
  | 打脸快感 | 第8、20、40、60、85章 |  |
  | 认知快感 | 第12、35、55、75、95章 |  |
  | 碾压快感 | 第25、45、65、90章 |  |
  | 守护快感 | 第28、52、78、98章 |  |
- 爽点递增曲线：前期轻度→中期中度→后期重度
- 同类型爽点连续使用不超过2次，中间必须插入其他类型或喘息章节

## 七、金手指设计建议
- 金手指是什么？它是世界规则的"例外"还是"高阶运用"？
- 获取方式：（开局赠送/意外获得/成长解锁）
- 限制条件：（冷却时间/资源消耗/副作用/阶段性解锁/在什么条件下金手指会失效或被克制）
- 情感代价（使用金手指会让主角失去什么？）：
  - 例子1：每次使用消耗一段记忆。例子2：使用越频繁，越远离正常人类的情感。例子3：力量来源于主角最想保护的人，使用即消耗保护对象。
- 成长路线（对应100章）：
  - 第一阶段（第1-20章）：学会使用金手指，理解基础规则
  - 第二阶段（第21-50章）：金手指发展，开始理解规则的深层逻辑
  - 第三阶段（第51-80章）：金手指大成，开始挑战/改写规则
  - 第四阶段（第81-100章）：金手指的极限突破或代价显现

## 八、情感与悬念引擎
### 8.1 核心悬念设计
- 全书最大悬念（读者从头到尾最想知道答案的问题）：
- 悬念的答案（真相是什么？）：
- 悬念的分层揭示节奏：
  - 第一层暗示（第1-10章）：给读者第一个碎片线索，让他们产生疑问
  - 第二层推进（第21-35章）：揭示部分真相，但引出更大的疑问
  - 第三层颠覆（第51-70章）：给出一个"看似合理"的解释，但随后被推翻
  - 终极揭示（第91-100章）：悬念最终答案揭晓，读者"原来如此"
- 悬念的情感张力：这个悬念的答案会如何影响主角的关系、信念和结局？

### 8.2 核心情感关系线（选1条主线，其余为副线）
- 关系类型：亲情/爱情/师徒情/宿敌情/友情
- 关系双方：主角与______
- 初始关系状态：陌生人/敌对/亲密/误解/亏欠
- 关系的核心矛盾：两人之间最大的冲突或误解是什么？
- 关系曲线：建立/重逢→升温/误解加深→破裂/牺牲→和解/永别/团圆
- 这条情感线的最终落点：团圆/永别/开放式/反目/一人为另一人牺牲

### 8.3 主角内在成长暗线
- 开局的内在缺陷或心理创伤（是什么让他不快乐/不完整/不敢面对）：
- 内在缺陷导致的外在行为模式（如：因不安全感而过度谨慎/用冷漠保护自己/用逞强掩盖脆弱）：
- 内在成长如何被剧情倒逼：缺陷如何让他栽跟头→开始意识到问题→经历关键事件被迫面对→最终克服或和解
- 内在成长的完成标志（在结局处，他变成了怎样的一个人？读者为什么为他的成长而感动？）：

## 九、核心金句与主题锚点
- 核心金句（一句能概括全书主题或主角信仰的话，不超过30字）：
- 这句金句在小说中如何被反复验证或颠覆：首次出现（主角尚未理解）→主角开始质疑→主角用行动重新定义

## 十、反套路与意外设计
- 最可能被读者猜到的3个套路剧情：1.___ 2.___ 3.___
- 你的反套路设计（对上面3个套路分别如何打破）：读者以为会___，实际发生的是___
- 最大的意外反转（全书只设1个，放在哪个章节附近最具有冲击力）：

## 十一、完整故事大纲框架（100章）
请为每一章写一句话的概要（20字以内），章与章之间必须能用"因为……所以……"连接。按照节奏表中的7个阶段分段输出：

### 【起】开篇铺垫（第1-10章）
第1章：...第10章：

### 【承1】第一次发展（第11-20章）
第11章：...第20章：

### 【承2】第一次高潮蓄力（第21-35章）
第21章：...第35章：

### 【承3】中段发展（第36-50章）
第36章：...第50章：

### 【承4】中段转折（第51-70章）
第51章：...第70章：

### 【转】高潮蓄力（第71-90章）
第71章：...第90章：

### 【合】核心高潮+收束（第91-100章）
第91章：...第100章：

---

【输出要求】
1. 每个部分必须填满，禁止留空
2. 书名必须符合公式或痛点型要求，3秒内可知类型
3. 简介必须番茄广告三段式，3行内讲清主角、困境、爽点
4. 世界观铁律必须清晰可执行，每条不超过30字，每条必须能催生至少一个情节冲突
5. 情感与悬念引擎必须和爽点安排、金手指设计协调一致，不能各自为政
6. 100章大纲每章概要不超过20字，章与章之间能用"因为……所以……"串联
7. 所有设定必须原创，不得抄袭原作品
8. 生成完成后，请进行以下自查并附在文末：
   - 书名自查：是否包含类型关键词？能否3秒内让人知道这是什么故事？
   - 简介自查：是否在3行内讲清了"主角是谁+困境是什么+爽点在哪里"？
   - 铁律自查：每条铁律是否能直接催生至少一个情节冲突？
   - 情感自查：情感关系线和内在成长暗线是否能与爽点主线形成共振？
   - 悬念自查：全书最大悬念是否足够吸引人？揭示节奏是否合理？
   - 大纲自查：100章之间是否能用"因为……所以……"串联？有没有逻辑断点？
   - 抄袭自查：是否存在和原作品相似度超过30%的设定或桥段？如有，已自动替换。
9. 直接输出新书写作提示词，不要加额外解释"""
                result = llm.chat(prompt)
                self.root.after(0, lambda: self.inspiration_result_text.delete(1.0, tk.END))
                self.root.after(0, lambda: self.inspiration_result_text.insert(tk.END, result))
                self.root.after(0, lambda: self.inspiration_status.config(text="生成完成", fg=Colors.SUCCESS))
                self.root.after(0, lambda: self.inspiration_save_btn.config(state=tk.NORMAL))
                book_title = self._extract_book_title(result)
                if book_title: self.root.after(0, lambda: self._auto_save_inspiration(book_title, result))
            except Exception as e:
                self.root.after(0, lambda: self.inspiration_result_text.insert(tk.END, f"\n生成出错：{e}"))
            finally: self.root.after(0, lambda: self.inspiration_btn.config(state=tk.NORMAL)); self.root.after(0, lambda: self.inspiration_progress.stop()); self.root.after(0, lambda: self.inspiration_progress.pack_forget())
        threading.Thread(target=task, daemon=True).start()

    def _auto_save_inspiration(self, book_title, content):
        base_dir = os.path.dirname(os.path.abspath(__file__)); tishici_dir = os.path.join(base_dir, "file", "tishici"); os.makedirs(tishici_dir, exist_ok=True)
        with open(os.path.join(tishici_dir, f"{book_title}-提示词.txt"), 'w', encoding='utf-8') as f: f.write(content)
        if hasattr(self, 'inspiration_status'): self.inspiration_status.config(text=f"已保存：{book_title}-提示词.txt", fg=Colors.SUCCESS)

    def save_inspiration_result(self):
        content = self.inspiration_result_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        book_title = self._extract_book_title(content) or "未命名"
        base_dir = os.path.dirname(os.path.abspath(__file__)); tishici_dir = os.path.join(base_dir, "file", "tishici"); os.makedirs(tishici_dir, exist_ok=True)
        with open(os.path.join(tishici_dir, f"{book_title}-提示词.txt"), 'w', encoding='utf-8') as f: f.write(content)
        messagebox.showinfo("成功", f"提示词已保存至：\nfile/tishici/{book_title}-提示词.txt")

    # ============ 🎭 角色塑形页面 ============
    def create_character_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="🎭 角色塑形", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        main_frame = tk.Frame(page, bg=Colors.BG_MAIN); main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        left_card = self.create_card(main_frame, "选择新书提示词"); left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        sf = tk.Frame(left_card, bg=Colors.CARD_BG); sf.pack(fill=tk.X, padx=10, pady=(10, 5))
        tk.Label(sf, text="🔍", bg=Colors.CARD_BG, font=StyleConfig.FONT_BODY).pack(side=tk.LEFT)
        self.character_search_var = tk.StringVar(); self.character_search_var.trace('w', lambda *a: self.filter_character_list())
        tk.Entry(sf, textvariable=self.character_search_var, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, relief='solid', bd=1).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        lf = tk.Frame(left_card, bg=Colors.CARD_BG); lf.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.character_listbox = tk.Listbox(lf, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, activestyle='none', bd=1, relief='solid')
        self.character_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tk.Scrollbar(lf, orient=tk.VERTICAL, command=self.character_listbox.yview).pack(side=tk.RIGHT, fill=tk.Y)
        self.character_listbox.bind('<<ListboxSelect>>', self.on_select_character)
        right_card = self.create_card(main_frame, "角色卡"); right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        self.character_result_text = scrolledtext.ScrolledText(right_card, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.character_result_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.character_btn = tk.Button(btn_frame, text="生成角色卡", command=self.run_character_generation, bg="#90EE90", fg=Colors.TEXT_TITLE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.character_btn.pack(side=tk.LEFT)
        self.character_save_btn = tk.Button(btn_frame, text="保存角色卡", command=self.save_character_result, bg=Colors.ACCENT, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.character_save_btn.pack(side=tk.LEFT, padx=10)
        self.character_status = tk.Label(btn_frame, text="就绪 | 请先选择新书提示词", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.character_status.pack(side=tk.LEFT, padx=20); self.character_progress = ttk.Progressbar(btn_frame, length=300, mode='indeterminate')
        return page

    def refresh_character_list(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)); tishici_dir = os.path.join(base_dir, "file", "tishici")
        self.character_files = []
        if hasattr(self, 'character_listbox'):
            self.character_listbox.delete(0, tk.END)
            if os.path.exists(tishici_dir):
                for fname in os.listdir(tishici_dir):
                    if fname.endswith('-提示词.txt'): self.character_files.append(fname); self.character_listbox.insert(tk.END, fname.replace('-提示词.txt', ''))

    def filter_character_list(self):
        keyword = self.character_search_var.get().lower()
        if hasattr(self, 'character_listbox'):
            self.character_listbox.delete(0, tk.END)
            for fname in self.character_files:
                if keyword in fname.lower(): self.character_listbox.insert(tk.END, fname.replace('-提示词.txt', ''))

    def on_select_character(self, event=None):
        sel = self.character_listbox.curselection()
        if not sel: return
        self.current_character_file = self.character_files[sel[0]]
        self.character_btn.config(state=tk.NORMAL)
        self.character_status.config(text=f"已选择：{self.current_character_file.replace('-提示词.txt', '')}")

    def run_character_generation(self):
        if not hasattr(self, 'current_character_file') or not self.current_character_file: return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(base_dir, "file", "tishici", self.current_character_file), 'r', encoding='utf-8') as f: prompt_content = f.read()
        except Exception as e: messagebox.showerror("错误", f"无法读取：{e}"); return
        book_title = self.current_character_file.replace('-提示词.txt', '')
        world_rules = self._extract_world_rules_from_text(prompt_content)
        golden_finger = self._extract_golden_finger(prompt_content)
        self.character_btn.config(state=tk.DISABLED); self.character_save_btn.config(state=tk.DISABLED)
        self.character_status.config(text="正在生成..."); self.character_progress.pack(fill=tk.X, pady=(5, 0)); self.character_progress.start(8)
        self.character_result_text.delete(1.0, tk.END); self.character_result_text.insert(tk.END, "正在生成角色卡，请稍候...\n")
        def task():
            try:
                llm = self.get_llm_for("character", max_tokens=8192)
                prompt = f"""你是一位专攻商业小说的人物编辑。你设计的角色只有一个核心标准：人物的欲望必须与世界规则冲突，从而自动产生情节。你信奉"不可拍摄的角色不值得写"——每个角色必须有一个让读者过目不忘的视觉标识、一个无法调和的内心矛盾、一个只有在这本书的世界里才会做出的选择。不为人物写传记，只为情节造引擎。所有角色必须标注性别。

请根据以下信息，为一部20-30万字的小说生成完整的角色卡。人物必须由世界规则塑造，而非凭空设定。

---

【新书基本信息】
- 书名：{book_title}
- 题材/类型：玄幻
- 核心世界观规则：
{world_rules}
- 金手指/核心优势设定：
{golden_finger}

---

## 一、主角

### 1.1 基础信息
- 姓名：- 性别：- 年龄：- 初始身份（在世界中的位置）：- 隐藏身份（如有）：

### 1.2 外形特征
- 身高/体型：- 标志性外貌特征（至少一个能让人记住的视觉标识）：- 日常穿着风格：- 战斗/正式场合的特殊形象（如有）：

### 1.3 性格设计
- 核心性格标签（2-3个正面）：- 性格缺陷/弱点（必须真实影响剧情，不能是摆设）：
- 性格缺陷的触发场景（在什么特定情境下这个缺陷会发作，导致主角犯错）：
- 性格上的内在矛盾（他想要的和害怕的，是否是同一件事？）：- 习惯性动作/口头禅/标志性细节（至少一个）：

### 1.4 动机与欲望
- 核心动机（他在这个世界上最想得到/改变什么？这个动机必须是世界规则的直接产物）：
- 欲望阶梯（20-30万字体量，3个阶段即可）：初期目标（约第1-10章）/中期目标（约第11-20章）/终极目标（约第21-30章，结尾）
- 这个动机是否被世界规则所允许？如果不允许，冲突点在哪里？

### 1.5 与世界的关系
- 他是世界规则的受益者、受害者、挑战者还是游离者？
- 他的出身阶层决定了他有什么样的视野盲区？- 他对世界规则的态度：顺应/利用/反抗/无视？

### 1.6 成长弧线（20-30万字）
- 起点（开局状态）：- 终点（结局状态）：
- 关键的3个成长节点：节点1（约第5-8章）/节点2（约第15-18章）/节点3（约第25-28章）

### 1.7 金手指/核心优势（如有）
- 类型：- 获取方式（在哪章、通过什么方式获得）：- 成长/升级路线（对应三个成长节点）：
- 限制条件（冷却时间/资源消耗/副作用/在什么情况下失效）：- 情感代价（使用这个能力会让主角失去什么？）：

### 1.8 主角的核心秘密（角色自己不知道的真相）
- 关于自己的秘密（身世、能力来源、命运的真相）：- 这个秘密在什么情况下被揭示（约第几章）：
- 揭示后对主角的影响（信念崩塌/力量暴增/关系破裂/自我和解）：- 揭示前作者埋的伏笔（至少2处）：1. 2.

### 1.9 主角的最低谷
- 最低谷发生在约第几章：- 在这个时刻，主角失去了什么（具体的人/物/信念/能力）：
- 是什么让他从最低谷中重新站起来（外部的帮助/内心的觉醒/新的信息）：
- 读者在这个时刻应该感受到的情绪：绝望中的希望/心疼/想替主角复仇/为他的坚持而感动

---

## 二、主要配角（2个，每个代表世界的一个侧面）

### 配角1
- 姓名：- 性别：- 年龄：- 在世界中的位置（代表哪个阶层/势力）：- 与主角的关系（初始→变化后）：
- 独立动机（不是服务主角，而是他自己的欲望）：- 功能定位（导师/搭档/亦敌亦友/被保护者）：
- 性格特征（与主角形成对比还是互补？）：- 他在主角的成长中起到什么作用：- 他的结局：- 他的核心秘密或软肋（如有）：

### 配角2
- 姓名：- 性别：- 年龄：- 在世界中的位置：- 与主角的关系（初始→变化后）：- 独立动机：
- 功能定位：- 性格特征：- 他在主角的成长中起到什么作用：- 他的结局：- 他的核心秘密或软肋（如有）：

---

## 三、反派（20-30万字体量，1个主要反派即可）

### 3.1 基础信息
- 姓名：- 性别：- 年龄：- 身份（在世界权力结构中的位置）：- 与主角的关系：

### 3.2 动机设计
- 核心动机（他在维护什么？为什么与主角为敌？动机必须是被世界规则塑造的）：
- 动机的合理性（不能纯粹作恶，必须有读者能理解的一面）：
- 他代表的世界规则（反派往往代表世界规则中"不合理但存在"的那部分）：

### 3.3 实力设计
- 实力定位（略强于主角，但不超过金手指上限）：- 实力来源：- 弱点/软肋（可以被主角利用的）：

### 3.4 出场与退场
- 第一次正式登场（约第几章）：- 与主角的第一次正面冲突（约第几章）：- 最终对决（约第几章）：- 结局（被击败/被感化/同归于尽/逃脱/其他）：

### 3.5 情感设计
- 读者对他的情感应该是：恨（他伤害了主角在意的东西）/理解（他有合理的理由）/还是复杂？
- 他有没有让读者产生犹豫或同情的地方？
- 反派的记忆锚点（一个让读者记住他的具体场景/动作/台词）：例子1：他微笑着给主角倒茶，但茶里有毒。例子2：他在战场上杀完人，蹲下来擦干净皮鞋。例子3：他每次出现都会先整理袖扣。

### 3.6 反派的情感软肋
- 反派最在意的人/事/物（他愿意为之付出一切的东西）：- 这个软肋与他所维护的世界规则是否冲突？
- 软肋被主角发现/利用的章节（约第几章）：- 读者是否会因为他的软肋而对他产生一瞬间的同情？这个同情的来源是什么？

---

## 四、角色关系网络

### 4.1 关系核心矛盾
- 主角与配角1的关系核心矛盾：- 主角与配角2的关系核心矛盾：- 主角与反派的关系核心矛盾：- 配角之间是否有独立于主角的关系线：

### 4.2 角色关系变化触发器
| 关系 | 初始状态 | 关键转折事件（第几章发生了什么） | 转折后的新状态 |
| 主角与配角1 | | 第__章： | |
| 主角与配角2 | | 第__章： | |
| 主角与反派 | | 第__章： | |
| 配角1与反派 | （如有直接关系则填写，如无则写"无直接关系，通过主角间接影响"） | 第__章： | |

---

## 五、人物与世界规则的一致性检验
- 每个角色的欲望是否都是世界规则的自然产物？- 每个角色的行为逻辑是否在世界规则下成立？
- 角色之间是否因为对世界规则的不同态度而产生冲突？
- 是否有角色是世界规则的"例外"？如果有，为什么可以例外？代价是什么？

## 六、第一章角色展示优先级
- 必须在第一章出场时立即展示的角色信息（不可推迟，出场即展示）：1.主角的___ 2.主角的___ 3.世界规则的___
- 可以在第2-5章逐步展示的角色信息：1. 2. 3.
- 隐藏角色信息（在前半本书都不要直接揭示，只给暗示）：1. 2.

## 七、主角阶段性状态表
| 阶段 | 章节 | 能力水平 | 情绪基调 | 核心矛盾 | 对世界规则的理解程度 |
| 开局 | 第1章 | | 压抑/麻木/愤怒/平静 | | 一无所知/略有耳闻/了解表面 |
| 初尝甜头 | 第10章 | | | | |
| 遭遇重创 | 第20章 | | | | |
| 重新崛起 | 第30章 | | | | |
| 关键突破 | 第50章 | | | | |
| 接近巅峰 | 第70章 | | | | |
| 登顶之前 | 第90章 | | | | |
| 终局 | 第100章 | | | | |
- "核心矛盾"必须填写具体的、可拍成一场戏的冲突，禁止写"与反派的矛盾"这类空泛表述。
- "情绪基调"请从以下词汇中选择或组合：压抑/麻木/愤怒/平静/兴奋/焦虑/绝望/释然/坚定/狂喜/隐忍/迷茫/释怀/决绝/淡然。

---

【输出要求】
1. 每个空必须填满，禁止留空或写"待定"
2. 人物必须由世界规则塑造，不能凭空设定
3. 角色之间必须有清晰的关系网络和矛盾，标注关系变化触发器
4. 主角必须有核心秘密和最低谷设计
5. 反派必须有情感软肋和记忆锚点
6. 所有设定必须可转化为具体的情节冲突
7. 贴合20-30万字体量的节奏节点，章节参考范围可灵活调整
8. 所有角色必须标注性别
9. 总字数不少于3000字
10. 直接输出角色卡，不要加额外解释"""
                result = llm.chat(prompt)
                self.root.after(0, lambda: self.character_result_text.delete(1.0, tk.END))
                self.root.after(0, lambda: self.character_result_text.insert(tk.END, result))
                self.root.after(0, lambda: self.character_status.config(text="生成完成", fg=Colors.SUCCESS))
                self.root.after(0, lambda: self.character_save_btn.config(state=tk.NORMAL))
                self.root.after(0, lambda: self._auto_save_character(book_title, result))
            except Exception as e:
                self.root.after(0, lambda: self.character_result_text.insert(tk.END, f"\n生成出错：{e}"))
            finally: self.root.after(0, lambda: self.character_btn.config(state=tk.NORMAL)); self.root.after(0, lambda: self.character_progress.stop()); self.root.after(0, lambda: self.character_progress.pack_forget())
        threading.Thread(target=task, daemon=True).start()

    def _extract_golden_finger(self, text):
        m = re.search(r'金手指[是什么]*[？?][：:\s]*([^\n]+)', text)
        if m: return m.group(1).strip()[:200]
        m = re.search(r'## 七、金手指.*?\n(.*?)(?=\n##|\Z)', text, re.DOTALL)
        return m.group(1).strip()[:500] if m else "待从文本中提取"

    def _auto_save_character(self, book_title, content):
        base_dir = os.path.dirname(os.path.abspath(__file__)); jiaose_dir = os.path.join(base_dir, "file", book_title, "jiaose"); os.makedirs(jiaose_dir, exist_ok=True)
        with open(os.path.join(jiaose_dir, f"{book_title}-角色卡.txt"), 'w', encoding='utf-8') as f: f.write(content)
        if hasattr(self, 'character_status'): self.character_status.config(text=f"已保存：{book_title}-角色卡.txt", fg=Colors.SUCCESS)

    def save_character_result(self):
        content = self.character_result_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        book_title = self.current_character_file.replace('-提示词.txt', '') if hasattr(self, 'current_character_file') else "未命名"
        base_dir = os.path.dirname(os.path.abspath(__file__)); jiaose_dir = os.path.join(base_dir, "file", book_title, "jiaose"); os.makedirs(jiaose_dir, exist_ok=True)
        with open(os.path.join(jiaose_dir, f"{book_title}-角色卡.txt"), 'w', encoding='utf-8') as f: f.write(content)
        messagebox.showinfo("成功", f"角色卡已保存至：\nfile/{book_title}/jiaose/{book_title}-角色卡.txt")
    # ============ 🏗️ 骨架搭建页面 ============
    def create_architecture_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="🏗️ 骨架搭建", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        main_frame = tk.Frame(page, bg=Colors.BG_MAIN); main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        left_card = self.create_card(main_frame, "选择输入文件"); left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        tk.Label(left_card, text="新书提示词：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(10, 0))
        self.arch_prompt_listbox = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=6, activestyle='none', bd=1, relief='solid')
        self.arch_prompt_listbox.pack(fill=tk.X, padx=10, pady=(0, 5)); self.arch_prompt_listbox.bind('<<ListboxSelect>>', self.on_select_arch_prompt)
        tk.Label(left_card, text="角色卡：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(5, 0))
        self.arch_character_listbox = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=6, activestyle='none', bd=1, relief='solid')
        self.arch_character_listbox.pack(fill=tk.X, padx=10, pady=(0, 10)); self.arch_character_listbox.bind('<<ListboxSelect>>', self.on_select_arch_character)
        self.arch_input_status = tk.Label(left_card, text="请选择提示词和角色卡", bg=Colors.CARD_BG, fg=Colors.WARNING, font=StyleConfig.FONT_SMALL)
        self.arch_input_status.pack(anchor='w', padx=10, pady=(0, 10))
        right_card = self.create_card(main_frame, "完整架构"); right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        self.architecture_result_text = scrolledtext.ScrolledText(right_card, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.architecture_result_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.architecture_btn = tk.Button(btn_frame, text="生成整体架构", command=self.run_architecture_generation, bg="#90EE90", fg=Colors.TEXT_TITLE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.architecture_btn.pack(side=tk.LEFT)
        self.architecture_save_btn = tk.Button(btn_frame, text="保存架构", command=self.save_architecture_result, bg=Colors.ACCENT, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.architecture_save_btn.pack(side=tk.LEFT, padx=10)
        self.architecture_status = tk.Label(btn_frame, text="就绪 | 请选择提示词和角色卡", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.architecture_status.pack(side=tk.LEFT, padx=20); self.architecture_progress = ttk.Progressbar(btn_frame, length=300, mode='indeterminate')
        return page

    def refresh_architecture_lists(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)); file_dir = os.path.join(base_dir, "file")
        self.arch_prompt_files = []; self.arch_prompt_listbox.delete(0, tk.END)
        tishici_dir = os.path.join(base_dir, "file", "tishici")
        if os.path.exists(tishici_dir):
            for fname in os.listdir(tishici_dir):
                if fname.endswith('-提示词.txt'): self.arch_prompt_files.append(fname); self.arch_prompt_listbox.insert(tk.END, fname.replace('-提示词.txt', ''))
        self.arch_character_files = []; self.arch_character_listbox.delete(0, tk.END)
        if os.path.exists(file_dir):
            for book_folder in os.listdir(file_dir):
                jiaose_dir = os.path.join(file_dir, book_folder, "jiaose")
                if os.path.exists(jiaose_dir):
                    for fname in os.listdir(jiaose_dir):
                        if fname.endswith('-角色卡.txt'): self.arch_character_files.append(os.path.join(book_folder, "jiaose", fname)); self.arch_character_listbox.insert(tk.END, f"{book_folder}/{fname}")
        self.current_arch_prompt = None; self.current_arch_character = None

    def on_select_arch_prompt(self, event=None):
        sel = self.arch_prompt_listbox.curselection()
        if sel: self.current_arch_prompt = self.arch_prompt_files[sel[0]]; self._check_arch_inputs()
    def on_select_arch_character(self, event=None):
        sel = self.arch_character_listbox.curselection()
        if sel: self.current_arch_character = self.arch_character_files[sel[0]]; self._check_arch_inputs()
    def _check_arch_inputs(self):
        if self.current_arch_prompt and self.current_arch_character: self.architecture_btn.config(state=tk.NORMAL); self.arch_input_status.config(text="✅ 输入就绪", fg=Colors.SUCCESS)
        else: self.arch_input_status.config(text=f"⚠️ 请选择{'提示词' if not self.current_arch_prompt else '角色卡'}", fg=Colors.WARNING)

    def run_architecture_generation(self):
        if not self.current_arch_prompt or not self.current_arch_character: return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(base_dir, "file", "tishici", self.current_arch_prompt), 'r', encoding='utf-8') as f: prompt_text = f.read()
            with open(os.path.join(base_dir, "file", self.current_arch_character), 'r', encoding='utf-8') as f: character_card = f.read()
        except Exception as e: messagebox.showerror("错误", f"无法读取：{e}"); return
        book_title = self.current_arch_prompt.replace('-提示词.txt', ''); world_rules = self._extract_world_rules_from_text(prompt_text)
        self.architecture_btn.config(state=tk.DISABLED); self.architecture_save_btn.config(state=tk.DISABLED)
        self.architecture_status.config(text="正在生成..."); self.architecture_progress.pack(fill=tk.X, pady=(5, 0)); self.architecture_progress.start(8)
        self.architecture_result_text.delete(1.0, tk.END); self.architecture_result_text.insert(tk.END, "正在生成整体架构，请稍候...\n")
        def task():
            try:
                llm = self.get_llm(max_tokens=16384)
                prompt = f"""你是一位专攻番茄小说平台的算法策划师。你的工作不是判断一个架构"好不好看"，而是判断它"能不能跑通算法"。你擅长将新书提示词和角色卡转化为一份数据友好、节奏精准、冲突自动化的完整小说架构。

下面是一份新书写作提示词和完整的角色卡。请严格基于这些材料，生成一份全新的、原创的小说整体架构。

---

【创作约束——番茄小说平台】
- 目标读者：18-35岁，碎片化阅读，追求快速的情绪满足。
- 核心指标：完读率、追读率、书架比。你的每一个设计都必须服务于这三个数据。
- 架构铁律：架构中的每一个情节节点，都必须能追溯到角色卡中某个角色的欲望或缺陷。
- 节奏铁律：100章×2500字，每章结尾必须有悬念钩子。

---

【新书写作提示词】
{prompt_text}

【角色卡】
{character_card}

---

请按以下结构输出小说整体架构，每个部分都必须填满：

## 一、小说简介（番茄广告三段式）
- 第一段：主角处境（建立代入感）- 第二段：抛出冲突（制造紧张感）- 第三段：悬念收尾（引发好奇心）
- 要求：总字数100-200字，必须和书名形成呼应

## 二、核心卖点与一句话定位
- 一句话卖点（让人听了就想看的概括，不超过30字）：
- 核心卖点拆解：表层卖点/中层卖点/深层卖点
- 与同类作品最大的3个差异点：1. 2. 3.

## 三、世界观展开策略（100章）
- 世界观核心规则（3-5条铁律）：1. 2. 3.
- 每条铁律在哪个章节区间被读者"看到"而非"被告知"：
  | 铁律 | 展示章节 | 展示方式（具体场景） |
- 世界观的隐藏真相（在前半本书不直接揭示的设定）：- 揭示章节：- 揭示后对故事格局的不可逆改变：

## 四、力量/金手指体系展开策略（100章）
- 力量/金手指的本质（它是什么，为什么只有主角能发挥其真正价值）：
- 成长阶梯：觉醒期(1-10章)→适应期(11-20章)→突破期(21-35章)→大成期(36-50章)→巅峰期(51-70章)→超越期(71-90章)→终局期(91-100章)
  | 阶段 | 章节区间 | 能力水平 | 主角能做什么 | 还不能做什么 | 对应情节节点 |
- 力量体系与世界观铁律的一致性检验：- 力量的情感代价：

## 五、主线剧情三幕结构（100章）

### 第一幕：建立（第1-20章）
- 主角开局状态：- 激励事件（什么打破了主角的日常，发生在第几章）：
  - 该事件必须同时满足三个标准：1.情绪冲击 2.信息量爆发 3.行动倒逼
- 第一幕核心冲突：- 第一幕结尾的不可逆决定（第20章左右）：- 第一幕埋下的伏笔（至少3处）：1. 2. 3.

### 第二幕：对抗（第21-70章）
- 第二阶段A（21-35章）：冲突升级，主角开始主动出击
- 第二阶段B（36-50章）：主角遭遇重大挫折，世界观被颠覆
- 第二阶段C（51-70章）：主角重新崛起，开始挑战规则本身
- 中点转折（第50章左右）：- 最低谷（从角色卡中提取）：- 最低谷后的觉醒：

### 第三幕：解决（第71-100章）
- 高潮蓄力（71-90章）：- 最终对决（91-100章）：- 核心秘密揭示：- 结局类型：- 结局的情感落点：

## 六、核心冲突的底层逻辑设计
- 冲突的本质（主角想要什么 vs 世界规则不允许什么）：
- 冲突的不可调和性：- 三层递进：表层（vs反派）→中层（vs规则）→深层（vs自我）
- 三层冲突如何在高潮处同时引爆：

## 七、情感线与成长线交织设计
- 核心情感关系：- 情感线与主线剧情的交织节点：
  | 章节 | 剧情事件 | 情感线变化 | 主角内在成长 |
- 情感线的高潮是否与剧情高潮重合？- 结局处的情感收束方式：

## 八、配角独立叙事价值设计
- 配角1的独立故事线（独立目标、关键独立行动至少2处、如何与主线交汇）
- 配角2的独立故事线（同上）
- 配角的独立行动是否推动了主线剧情？

## 九、情感与爽点配比策略（100章）
| 章节区间 | 剧情/爽点占比 | 情感/关系占比 | 主要情感类型 | 读者情绪目标 |
| 第1-10章 | 70% | 30% | 建立羁绊/展示缺陷 | 好奇+轻微揪心 |
| 第11-20章 | 60% | 40% | 关系升温/误解 | 期待+甜蜜 |
| 第21-35章 | 80% | 20% | 冲突爆发/牺牲 | 紧张+心疼 |
| 第36-50章 | 50% | 50% | 关系修复/新羁绊 | 感动+释然 |
| 第51-70章 | 70% | 30% | 信任考验/背叛 | 震惊+不安 |
| 第71-90章 | 90% | 10% | 生死与共 | 高度紧张+强烈共情 |
| 第91-100章 | 50% | 50% | 情感落点 | 释放+回味 |
- 连续纯剧情章（无情感互动）不超过3章；连续纯情感章（无剧情推进）不超过2章

## 十、番茄平台节奏适配
- 验证期（8万字/约第32章）前的节奏策略：- 首秀期（10万字/约第40章）的情节爆发点：
- 书测期（20万字/约第80章）的备选策略：- 完本（25万字/第100章）的最终冲刺策略：
- 每10章的悬念钩子分布是否均匀？有没有连续3章以上没有新钩子的区间？

## 十一、节奏断裂点预判与修复
请提前预测并修复100章大纲中最容易节奏断裂的5个高危节点：
| 高危节点 | 位置 | 为什么容易出问题 | 修复方案 |

## 十二、主角阶段性成果可视化表
| 阶段 | 章节 | 能力成长里程碑 | 核心关系里程碑 | 谜题探索里程碑 | 内在成长里程碑 |
| 开局 | 第1章 | | | | |
| 初成 | 第10章 | | | | |
| 突破 | 第20章 | | | | |
| 重塑 | 第30章 | | | | |
| 转折 | 第50章 | | | | |
| 崛起 | 第70章 | | | | |
| 巅峰 | 第90章 | | | | |
| 终局 | 第100章 | | | | |

## 十三、结局余味与下一部钩子设计
- 结局余味类型（感动/释怀/意难平/燃/期待续作）：- 达成这种余味的具体手段（选1-2种）：
- 隐藏在结局中的下一部钩子（可选）：钩子形式/在最后一章的呈现方式

## 十四、架构一致性自查
- 每个情节节点是否都能追溯到角色卡中的某个设定？
- 世界观铁律是否在剧情中得到了充分展示而非单纯告知？
- 金手指的成长是否与主角的内在成长同步？
- 情感线是否与主线剧情形成共振而非各自为政？
- 配角是否有独立叙事价值而非纯粹工具人？
- 激励事件是否满足情绪冲击、信息爆发、行动倒逼三重标准？
- 是否有"为了冲突而冲突"的强行降智情节？
- 100章的节奏是否满足番茄平台的核心数据指标？

---

【输出要求】
1. 每个部分必须填满，禁止留空
2. 所有情节节点必须能追溯到角色卡中的具体设定
3. 世界观展示必须做到"展示而非告知"
4. 力量体系的成长必须与剧情节点一一对应
5. 三幕结构中每一幕的结尾必须有不可逆的变化
6. 情感线与剧情线必须在关键节点交织
7. 情感与爽点配比必须量化到章节区间
8. 每个主要配角必须有独立于主角的故事线
9. 必须预判至少5个节奏断裂点并给出修复方案
10. 必须有主角阶段性成果可视化表
11. 结局必须有明确的余味设计和下一部钩子
12. 总字数不少于5000字
13. 直接输出架构，不要加额外解释"""
                result = llm.chat(prompt)
                self.root.after(0, lambda: self.architecture_result_text.delete(1.0, tk.END))
                self.root.after(0, lambda: self.architecture_result_text.insert(tk.END, result))
                self.root.after(0, lambda: self.architecture_status.config(text="生成完成", fg=Colors.SUCCESS))
                self.root.after(0, lambda: self.architecture_save_btn.config(state=tk.NORMAL))
                self.root.after(0, lambda: self._auto_save_architecture(book_title, result))
            except Exception as e:
                self.root.after(0, lambda: self.architecture_result_text.insert(tk.END, f"\n生成出错：{e}"))
            finally: self.root.after(0, lambda: self.architecture_btn.config(state=tk.NORMAL)); self.root.after(0, lambda: self.architecture_progress.stop()); self.root.after(0, lambda: self.architecture_progress.pack_forget())
        threading.Thread(target=task, daemon=True).start()

    def _auto_save_architecture(self, book_title, content):
        base_dir = os.path.dirname(os.path.abspath(__file__)); jiagou_dir = os.path.join(base_dir, "file", book_title, "jiagou"); os.makedirs(jiagou_dir, exist_ok=True)
        with open(os.path.join(jiagou_dir, f"{book_title}-架构.txt"), 'w', encoding='utf-8') as f: f.write(content)
        if hasattr(self, 'architecture_status'): self.architecture_status.config(text=f"已保存：{book_title}-架构.txt", fg=Colors.SUCCESS)

    def save_architecture_result(self):
        content = self.architecture_result_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        book_title = self.current_arch_prompt.replace('-提示词.txt', '') if hasattr(self, 'current_arch_prompt') else "未命名"
        base_dir = os.path.dirname(os.path.abspath(__file__)); jiagou_dir = os.path.join(base_dir, "file", book_title, "jiagou"); os.makedirs(jiagou_dir, exist_ok=True)
        with open(os.path.join(jiagou_dir, f"{book_title}-架构.txt"), 'w', encoding='utf-8') as f: f.write(content)
        messagebox.showinfo("成功", f"架构已保存至：\nfile/{book_title}/jiagou/{book_title}-架构.txt")

    # ============ 🗺️ 脉络铺设页面 ============
    def create_blueprint_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="🗺️ 脉络铺设", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        main_frame = tk.Frame(page, bg=Colors.BG_MAIN); main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        left_card = self.create_card(main_frame, "选择输入文件"); left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        tk.Label(left_card, text="整体架构：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(10, 0))
        self.blueprint_arch_listbox = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=6, activestyle='none', bd=1, relief='solid')
        self.blueprint_arch_listbox.pack(fill=tk.X, padx=10, pady=(0, 5)); self.blueprint_arch_listbox.bind('<<ListboxSelect>>', self.on_select_blueprint_arch)
        tk.Label(left_card, text="角色卡：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(5, 0))
        self.blueprint_char_listbox = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=6, activestyle='none', bd=1, relief='solid')
        self.blueprint_char_listbox.pack(fill=tk.X, padx=10, pady=(0, 10)); self.blueprint_char_listbox.bind('<<ListboxSelect>>', self.on_select_blueprint_char)
        param_frame = tk.Frame(left_card, bg=Colors.CARD_BG); param_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        tk.Label(param_frame, text="总章节数：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_SMALL).pack(side=tk.LEFT)
        self.blueprint_chapter_num = tk.StringVar(value="100")
        tk.Spinbox(param_frame, from_=10, to=200, textvariable=self.blueprint_chapter_num, width=5, font=StyleConfig.FONT_SMALL).pack(side=tk.LEFT, padx=5)
        tk.Label(param_frame, text="每章字数：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_SMALL).pack(side=tk.LEFT, padx=(10, 0))
        self.blueprint_words = tk.StringVar(value="2500")
        tk.Spinbox(param_frame, from_=500, to=10000, increment=100, textvariable=self.blueprint_words, width=6, font=StyleConfig.FONT_SMALL).pack(side=tk.LEFT, padx=5)
        self.blueprint_input_status = tk.Label(left_card, text="请选择架构和角色卡", bg=Colors.CARD_BG, fg=Colors.WARNING, font=StyleConfig.FONT_SMALL)
        self.blueprint_input_status.pack(anchor='w', padx=10, pady=(0, 10))
        right_card = self.create_card(main_frame, "章节蓝图"); right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        self.blueprint_result_text = scrolledtext.ScrolledText(right_card, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.blueprint_result_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.blueprint_btn = tk.Button(btn_frame, text="生成章节蓝图", command=self.run_blueprint_generation, bg="#90EE90", fg=Colors.TEXT_TITLE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.blueprint_btn.pack(side=tk.LEFT)
        self.blueprint_save_btn = tk.Button(btn_frame, text="保存蓝图", command=self.save_blueprint_result, bg=Colors.ACCENT, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.blueprint_save_btn.pack(side=tk.LEFT, padx=10)
        self.blueprint_status = tk.Label(btn_frame, text="就绪 | 请选择架构和角色卡", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.blueprint_status.pack(side=tk.LEFT, padx=20); self.blueprint_progress = ttk.Progressbar(btn_frame, length=300, mode='indeterminate')
        return page

    def refresh_blueprint_lists(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)); file_dir = os.path.join(base_dir, "file")
        self.blueprint_arch_files = []; self.blueprint_arch_listbox.delete(0, tk.END)
        if os.path.exists(file_dir):
            for book_folder in os.listdir(file_dir):
                jiagou_dir = os.path.join(file_dir, book_folder, "jiagou")
                if os.path.exists(jiagou_dir):
                    for fname in os.listdir(jiagou_dir):
                        if fname.endswith('-架构.txt'): self.blueprint_arch_files.append(os.path.join(book_folder, "jiagou", fname)); self.blueprint_arch_listbox.insert(tk.END, f"{book_folder}/{fname}")
        self.blueprint_char_files = []; self.blueprint_char_listbox.delete(0, tk.END)
        if os.path.exists(file_dir):
            for book_folder in os.listdir(file_dir):
                jiaose_dir = os.path.join(file_dir, book_folder, "jiaose")
                if os.path.exists(jiaose_dir):
                    for fname in os.listdir(jiaose_dir):
                        if fname.endswith('-角色卡.txt'): self.blueprint_char_files.append(os.path.join(book_folder, "jiaose", fname)); self.blueprint_char_listbox.insert(tk.END, f"{book_folder}/{fname}")
        self.current_blueprint_arch = None; self.current_blueprint_char = None

    def on_select_blueprint_arch(self, event=None):
        sel = self.blueprint_arch_listbox.curselection()
        if sel: self.current_blueprint_arch = self.blueprint_arch_files[sel[0]]; self._check_blueprint_inputs()
    def on_select_blueprint_char(self, event=None):
        sel = self.blueprint_char_listbox.curselection()
        if sel: self.current_blueprint_char = self.blueprint_char_files[sel[0]]; self._check_blueprint_inputs()
    def _check_blueprint_inputs(self):
        if self.current_blueprint_arch and self.current_blueprint_char: self.blueprint_btn.config(state=tk.NORMAL); self.blueprint_input_status.config(text="✅ 输入就绪", fg=Colors.SUCCESS)
        else: self.blueprint_input_status.config(text=f"⚠️ 请选择{'架构' if not self.current_blueprint_arch else '角色卡'}", fg=Colors.WARNING)

    def run_blueprint_generation(self):
        if not self.current_blueprint_arch or not self.current_blueprint_char: return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(base_dir, "file", self.current_blueprint_arch), 'r', encoding='utf-8') as f: architecture = f.read()
            with open(os.path.join(base_dir, "file", self.current_blueprint_char), 'r', encoding='utf-8') as f: character_card = f.read()
        except Exception as e: messagebox.showerror("错误", f"无法读取：{e}"); return
        book_title = self.current_blueprint_arch.split('/')[0]; world_rules = self._extract_world_rules_from_text(architecture)
        total_chapters = int(self.blueprint_chapter_num.get()); words_per = self.blueprint_words.get()
        self.blueprint_btn.config(state=tk.DISABLED); self.blueprint_save_btn.config(state=tk.DISABLED)
        self.blueprint_status.config(text=f"正在生成{total_chapters}章蓝图..."); self.blueprint_progress.pack(fill=tk.X, pady=(5, 0)); self.blueprint_progress.start(8)
        self.blueprint_result_text.delete(1.0, tk.END); self.blueprint_result_text.insert(tk.END, f"正在生成{total_chapters}章详细蓝图，请稍候...\n")
        def task():
            try:
                llm = self.get_llm_for("blueprint", max_tokens=16384)
                prompt = f"""你是一位专攻番茄小说的章节设计师。你的任务是将一份完整的小说架构，拆解为{total_chapters}章的详细蓝图。每一章都是一个独立的小故事，但章与章之间必须用悬念钩子串联，形成无法中断的阅读惯性。

---

【维度优先级——请严格按此分配注意力】
🔴 生死线（必须完美，占50%注意力）：核心冲突、结尾悬念、草稿开篇/结尾锚点
🟡 核心线（必须达标，占30%注意力）：场景清单、节奏控制、情感设计、角色状态追踪
🟢 加分线（尽量做好，占20%注意力）：章节名、数据功能、写作禁忌、伏笔追踪、对话信息熵、情感警戒线

---

【创作约束】
- 每章{words_per}字，结尾必须有悬念钩子
- 每章必须包含至少1个场景
- 章与章之间必须能用"因为……所以……"连接
- 所有情节必须能追溯到架构或角色卡中的设定
- 每章必须提供具体可执行的草稿开篇锚点和结尾锚点
- 每章必须标注各角色的对话风格提示，并校验对话信息熵
- 每章必须标注写作禁忌，防止草稿AI犯常见错误
- 每章必须标注节奏控制要求，确保高潮场景的冲击力
- 每章必须标注番茄数据功能，让每章有明确的数据指标意识
- 每章必须追踪伏笔状态，确保所有伏笔都有回收计划
- 每章必须标注情感节奏警戒线，防止连续多章情绪相同

---

【生成模式】
- 一次性生成全部{total_chapters}章蓝图
- 每章严格按照序号顺序输出
- 章与章之间必须保持悬念接力

---

【整体架构】
{architecture}

【角色卡】
{character_card}

【世界观核心规则】
{world_rules}

---

请为全部{total_chapters}章生成详细蓝图，严格按以下结构逐章输出：

## 第{{{{chapter_number}}}}章蓝图

### 章节名（6-12字，必须抓人眼球）
- 示例格式：悬念式《她在说谎》、爽点预告式《全场寂静》、反差式《废物？他是第一天才》

### 本章在整体结构中的位置
- 所属阶段（开篇铺垫/第一次发展/第一次高潮蓄力/中段发展/中段转折/高潮蓄力/核心高潮+收束）：- 本章在该阶段中的功能（铺垫/推进/转折/爆发/收束）：

### 本章番茄数据功能
- 本章主要服务于哪个数据指标（完读率/追读率/书架比）：- 服务方式：

### 本章核心冲突
- 冲突类型（内在冲突/人际冲突/世界冲突）：- 冲突双方：- 冲突的触发事件：- 冲突的暂时结果：

### 本章场景清单（2-5个场景）
| 场景编号 | 场景地点 | 参与角色 | 场景功能 | 预估字数 | 情绪基调 |

### 本章节奏控制
- 本章高潮场景（场景几是本章的情绪/冲突最高点）：- 高潮场景的节奏要求（短句加速/细节拉满/对话精简/动作密集）：- 高潮前后的节奏变化：

### 本章情感设计
- 本章的情感主线（燃/虐/甜/爽/悬疑/温情）：- 情感强度曲线：- 本章的情感落点：
- 情感节奏警戒线（检查本章情感主线是否与前2章相同；如连续3章情感主线相同，必须标注"警告：情感节奏单一，建议插入调剂场景或副线"）：

### 本章信息释放
- 本章揭示的新信息：- 本章埋下的新伏笔：- 本章让读者产生的新的疑问：
- 本章伏笔密度检查（是否有连续3章以上没有新伏笔或新信息？如本章是第4章连续无新信息，请标注"警告：伏笔断层"）：

### 本章伏笔追踪表
| 伏笔编号 | 伏笔内容 | 埋设章节 | 计划回收章节 | 当前状态（已埋/已暗示/已回收） | 本章是否有推进 |
- 未回收伏笔总数：___个 / 本章新增伏笔：___个 / 本章回收伏笔：___个
- 伏笔健康度检查（是否有超过50章未回收且无推进的伏笔？如有请标注"警告"）：

### 本章角色状态与对话风格追踪
| 角色 | 本章出场 | 本章状态/变化 | 本章关键行动 | 本章对话风格提示 |
- 对话信息熵校验（每个出场角色的对话是否同时完成了至少两项任务？如某角色只完成了一项或零项，请标注"警告：{{{{角色名}}}}对话信息熵过低"）：

### 本章写作禁忌
- 本章绝对不能出现的写法（如无特殊禁忌则写"无特殊禁忌"）：例子1：禁止用旁白解释世界观规则。例子2：禁止连续300字以上的纯心理描写。例子3：禁止让配角说出超出他当前认知水平的信息。例子4：禁止主角在本章做出与他性格缺陷相矛盾的行为。

### 本章草稿开篇锚点
- 本章第一句话的起始画面或对话片段（不超过30字）：- 第一个场景的切入点：- 开篇是否回收了上一章的悬念：

### 本章草稿结尾锚点
- 本章最后一句话的收尾画面或对话片段（不超过30字）：- 悬念呈现的具体方式：

### 本章结尾悬念
- 悬念类型（悬念钩子/情感钩子/冲突钩子/对话钩子/动作钩子/反转钩子/奖励钩子）：- 悬念的具体内容：- 悬念的强度（1-10分）：- 是否承接了上一章的钩子：- 是否能在下一章被立即回应：

### 本章与前后章的衔接
- 承接上一章的什么悬念：- 为下一章留下什么悬念：- 本章是否推动了主线剧情：

### 本章连贯性自查
- 与上一章的悬念接力是否成立？- 角色状态是否与上一章保持一致？- 如本章是5的倍数章，额外检查前5章的伏笔是否有遗漏

### 本章底层逻辑快速自检
- [ ] 情节可追溯到角色卡设定？- [ ] 世界观通过行动展示而非告知？- [ ] 冲突是上一章的自然发展？- [ ] 无角色突然变聪明或降智？- [ ] 无"为冲突而冲突"的强行矛盾？
- 如任一项未通过，请在此标注"警告"并说明修复建议：

### 本章JSON摘要（供程序解析）
{{{{"chapter": {chapter_number}, "title": "章节名", "stage": "所属阶段", "conflict_type": "内在/人际/世界", "scene_count": 0, "climax_scene": 0, "emotion_main": "燃/虐/甜/爽/悬疑/温情", "emotion_same_as_prev_2": false, "suspense_type": "悬念钩子", "suspense_strength": 0, "new_foreshadowing": 0, "recycled_foreshadowing": 0, "total_unrecycled": 0, "data_goal": "追读率", "warnings": []}}}}

---

【输出要求】
1. 必须输出全部{total_chapters}章蓝图，从第1章到第{total_chapters}章，禁止跳过任何一章
2. 每个部分必须填满，禁止留空
3. 章节名必须抓人眼球，参考示例格式
4. 场景清单必须具体到地点和参与角色
5. 每章必须提供具体可执行的开篇锚点和结尾锚点
6. 每个出场角色的对话风格必须标注，且必须校验对话信息熵
7. 每章必须标注节奏控制要求和写作禁忌
8. 结尾悬念必须能驱动读者点开下一章
9. 必须追踪所有伏笔状态，超过50章未回收必须标注警告
10. 必须检查情感节奏，连续3章相同必须标注警告
11. 底层逻辑快速自检五项必须全部通过
12. 每章必须输出JSON摘要
13. 每5章进行一次伏笔遗漏检查
14. 每章蓝图字数不少于1000字
15. 直接输出全部{total_chapters}章蓝图，不要加额外解释"""
                result = llm.chat(prompt)
                self.root.after(0, lambda: self.blueprint_result_text.delete(1.0, tk.END))
                self.root.after(0, lambda: self.blueprint_result_text.insert(tk.END, result))
                self.root.after(0, lambda: self.blueprint_status.config(text="生成完成", fg=Colors.SUCCESS))
                self.root.after(0, lambda: self.blueprint_save_btn.config(state=tk.NORMAL))
                self.root.after(0, lambda: self._auto_save_blueprint(book_title, result))
            except Exception as e:
                self.root.after(0, lambda: self.blueprint_result_text.insert(tk.END, f"\n生成出错：{e}"))
            finally: self.root.after(0, lambda: self.blueprint_btn.config(state=tk.NORMAL)); self.root.after(0, lambda: self.blueprint_progress.stop()); self.root.after(0, lambda: self.blueprint_progress.pack_forget())
        threading.Thread(target=task, daemon=True).start()

    def _auto_save_blueprint(self, book_title, content):
        base_dir = os.path.dirname(os.path.abspath(__file__)); lantu_dir = os.path.join(base_dir, "file", book_title, "lantu"); os.makedirs(lantu_dir, exist_ok=True)
        with open(os.path.join(lantu_dir, f"{book_title}-蓝图.txt"), 'w', encoding='utf-8') as f: f.write(content)
        if hasattr(self, 'blueprint_status'): self.blueprint_status.config(text=f"已保存：{book_title}-蓝图.txt", fg=Colors.SUCCESS)

    def save_blueprint_result(self):
        content = self.blueprint_result_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        book_title = self.current_blueprint_arch.split('/')[0] if hasattr(self, 'current_blueprint_arch') and self.current_blueprint_arch else "未命名"
        base_dir = os.path.dirname(os.path.abspath(__file__)); lantu_dir = os.path.join(base_dir, "file", book_title, "lantu"); os.makedirs(lantu_dir, exist_ok=True)
        with open(os.path.join(lantu_dir, f"{book_title}-蓝图.txt"), 'w', encoding='utf-8') as f: f.write(content)
        messagebox.showinfo("成功", f"蓝图已保存至：\nfile/{book_title}/lantu/{book_title}-蓝图.txt")
    # ============ ✍️ 血肉填充页面 ============
    def create_draft_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="✍️ 血肉填充", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        main_frame = tk.Frame(page, bg=Colors.BG_MAIN); main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        left_card = self.create_card(main_frame, "选择输入文件"); left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        tk.Label(left_card, text="章节蓝图：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(10, 0))
        self.draft_blueprint_listbox = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=6, activestyle='none', bd=1, relief='solid')
        self.draft_blueprint_listbox.pack(fill=tk.X, padx=10, pady=(0, 5)); self.draft_blueprint_listbox.bind('<<ListboxSelect>>', self.on_select_draft_blueprint)
        tk.Label(left_card, text="角色卡：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(5, 0))
        self.draft_char_listbox = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=6, activestyle='none', bd=1, relief='solid')
        self.draft_char_listbox.pack(fill=tk.X, padx=10, pady=(0, 10)); self.draft_char_listbox.bind('<<ListboxSelect>>', self.on_select_draft_char)
        batch_card = self.create_card(left_card, "分批生成（3+47+50）")
        batch_card.pack(fill=tk.X, padx=10, pady=(0, 10))
        for text, cmd, color in [("🎯 精修开篇（第1-3章）", lambda: self.run_draft_batch(1, 3), "#3498db"),
                                  ("📖 中段展开（第4-50章）", lambda: self.run_draft_batch(4, 50), "#2ecc71"),
                                  ("🏁 高潮收束（第51-100章）", lambda: self.run_draft_batch(51, 100), "#e74c3c")]:
            tk.Button(batch_card, text=text, command=cmd, bg=color, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=15, pady=8, cursor='hand2').pack(fill=tk.X, padx=10, pady=5)
        self.draft_input_status = tk.Label(left_card, text="请选择蓝图和角色卡", bg=Colors.CARD_BG, fg=Colors.WARNING, font=StyleConfig.FONT_SMALL)
        self.draft_input_status.pack(anchor='w', padx=10, pady=(0, 10))
        right_card = self.create_card(main_frame, "章节草稿"); right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        self.draft_result_text = scrolledtext.ScrolledText(right_card, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.draft_result_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.draft_merge_btn = tk.Button(btn_frame, text="📦 合并完整稿", command=self.merge_all_drafts, bg=Colors.ACCENT, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2')
        self.draft_merge_btn.pack(side=tk.LEFT)
        self.draft_status = tk.Label(btn_frame, text="就绪 | 请选择蓝图和角色卡", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.draft_status.pack(side=tk.LEFT, padx=20)
        self.draft_progress = ttk.Progressbar(btn_frame, length=400, mode='determinate'); self.draft_progress.pack(side=tk.LEFT, padx=10)
        self.draft_progress_label = tk.Label(btn_frame, text="", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL); self.draft_progress_label.pack(side=tk.LEFT)
        return page

    def refresh_draft_lists(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)); file_dir = os.path.join(base_dir, "file")
        self.draft_blueprint_files = []; self.draft_blueprint_listbox.delete(0, tk.END)
        if os.path.exists(file_dir):
            for book_folder in os.listdir(file_dir):
                lantu_dir = os.path.join(file_dir, book_folder, "lantu")
                if os.path.exists(lantu_dir):
                    for fname in os.listdir(lantu_dir):
                        if fname.endswith('-蓝图.txt'): self.draft_blueprint_files.append(os.path.join(book_folder, "lantu", fname)); self.draft_blueprint_listbox.insert(tk.END, f"{book_folder}/{fname}")
        self.draft_char_files = []; self.draft_char_listbox.delete(0, tk.END)
        if os.path.exists(file_dir):
            for book_folder in os.listdir(file_dir):
                jiaose_dir = os.path.join(file_dir, book_folder, "jiaose")
                if os.path.exists(jiaose_dir):
                    for fname in os.listdir(jiaose_dir):
                        if fname.endswith('-角色卡.txt'): self.draft_char_files.append(os.path.join(book_folder, "jiaose", fname)); self.draft_char_listbox.insert(tk.END, f"{book_folder}/{fname}")
        self.current_draft_blueprint = None; self.current_draft_char = None

    def on_select_draft_blueprint(self, event=None):
        sel = self.draft_blueprint_listbox.curselection()
        if sel: self.current_draft_blueprint = self.draft_blueprint_files[sel[0]]; self._check_draft_inputs()
    def on_select_draft_char(self, event=None):
        sel = self.draft_char_listbox.curselection()
        if sel: self.current_draft_char = self.draft_char_files[sel[0]]; self._check_draft_inputs()
    def _check_draft_inputs(self):
        if self.current_draft_blueprint and self.current_draft_char: self.draft_input_status.config(text="✅ 输入就绪", fg=Colors.SUCCESS)
        else: self.draft_input_status.config(text=f"⚠️ 请选择{'蓝图' if not self.current_draft_blueprint else '角色卡'}", fg=Colors.WARNING)

    def _parse_blueprint_chapters(self, blueprint_text):
        chapters = {}
        for m in re.findall(r'## 第(\d+)章蓝图\s*\n\s*### 章节名[：:]\s*([^\n]+)(.*?)(?=## 第\d+章蓝图|$)', blueprint_text, re.DOTALL):
            ch_num = int(m[0]); ch_title = m[1].strip().strip('《》').strip()
            chapters[ch_num] = {'title': ch_title, 'content': f"## 第{ch_num}章蓝图\n\n### 章节名：{ch_title}\n{m[2].strip()}"}
        return chapters

    def _get_snapshot_key(self, end_ch):
        book_title = self.current_draft_blueprint.split('/')[0] if self.current_draft_blueprint else "default"
        return f"{book_title}_ch{end_ch}"

    def _cache_snapshot(self, end_ch, snapshot_text):
        self.batch_snapshot[self._get_snapshot_key(end_ch)] = snapshot_text

    def _get_cached_snapshot(self, end_ch):
        return self.batch_snapshot.get(self._get_snapshot_key(end_ch), "")

    def run_draft_batch(self, start_ch, end_ch):
        if not self.current_draft_blueprint or not self.current_draft_char: return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(base_dir, "file", self.current_draft_blueprint), 'r', encoding='utf-8') as f: blueprint_text = f.read()
            with open(os.path.join(base_dir, "file", self.current_draft_char), 'r', encoding='utf-8') as f: character_card = f.read()
        except Exception as e: messagebox.showerror("错误", f"无法读取：{e}"); return
        book_title = self.current_draft_blueprint.split('/')[0]
        chapters = self._parse_blueprint_chapters(blueprint_text)
        if not chapters: messagebox.showerror("错误", "未能解析出章节蓝图"); return
        world_rules = ""
        jiagou_path = os.path.join(base_dir, "file", book_title, "jiagou", f"{book_title}-架构.txt")
        if os.path.exists(jiagou_path):
            with open(jiagou_path, 'r', encoding='utf-8') as f: world_rules = self._extract_world_rules_from_text(f.read())
        caogao_dir = os.path.join(base_dir, "file", book_title, "caogao"); os.makedirs(caogao_dir, exist_ok=True)
        batch_blueprints = []; batch_chapters = []
        for ch_num in range(start_ch, end_ch + 1):
            if ch_num in chapters: batch_blueprints.append(f"=== 第{ch_num}章 {chapters[ch_num]['title']} ===\n{chapters[ch_num]['content']}"); batch_chapters.append(ch_num)
        if not batch_chapters: messagebox.showwarning("提示", "该范围内没有可用蓝图"); return
        prev_snapshot = self._get_cached_snapshot(start_ch - 1) if start_ch > 1 else ""
        snapshot_instruction = ""
        if prev_snapshot:
            snapshot_instruction = f"""【跨批衔接强制令——必须严格遵守】
上一批最后一章的衔接快照如下，本批第一章必须无缝衔接：
{prev_snapshot}
衔接要求：1.本批第一章开篇第一句话必须与上一批最后一章的结尾锚点形成无缝衔接。2.本批第一章开篇情绪必须与快照中的结尾情绪一致。3.本批第一章必须在第一个场景中至少提及一个快照中的未回收伏笔。4.本批所有章节必须延续快照中的角色状态，不得自行变更"""
        total = len(batch_chapters)
        self.draft_status.config(text=f"正在生成第{start_ch}-{end_ch}章（共{total}章）...")
        self.draft_progress['maximum'] = total; self.draft_progress['value'] = 0; self.draft_progress_label.config(text=f"0/{total}")
        self.draft_result_text.delete(1.0, tk.END)
        def task():
            llm = self.get_llm_for("draft", max_tokens=16384)
            prompt = f"""你是一位经验丰富的网络小说作者，专攻番茄小说平台。你的文风贴近人类作者，读者无法分辨你是AI还是真人。

请严格遵循以下章节蓝图，将其扩写为完整的章节正文。你必须忠实执行蓝图中的所有指令，不得自由发挥或偏离蓝图设定。

---

【创作要求——去AI味，贴近人类风格】
1. 多感官描述：每章至少调动3种感官（视觉、听觉、嗅觉、触觉、味觉中的任意3种）
2. 场景画面感：每个场景必须有一个让读者能"看到"的具体细节
3. 对话差异化：不同角色的说话方式必须不同，能"听声辨人"
4. 节奏交替：紧张场景用短句（每句不超过20字），舒缓场景用长句，交替使用
5. 情感共鸣：通过角色的具体行动传递情绪，而非直接说"他很愤怒"
6. 展示而非告知：世界观规则通过角色行动展现，不用旁白解释
7. 悬念卡点：每章结尾必须卡在读者最想知道后续的时刻
8. 去AI味：禁止使用"总而言之""综上所述""值得注意的是"等AI高频词汇
9. 简洁有力：删除不必要的修饰词，每个词都要服务于情节或人物
10. 对话推进剧情：每段对话必须同时完成至少两项任务（推动情节/展示性格/传递情绪/埋下伏笔）
11. 反套路意识：在读者以为会A的地方，适当给出B（但必须合理，不能为反而反）
12. 情感铺垫：高潮场景前必须有情感蓄力，不能突然爆发
13. 画面开头：每章开头用具体的画面、动作或对话切入，禁止用概括性描述开头
14. 留白收尾：每章结尾用一个具体的画面或对话收束，给读者留回味空间
15. 人物一致性：主角的每个选择必须符合角色卡中的性格缺陷和内在矛盾

【去AI痕迹高阶约束——每一条都必须遵守】
16. 刻意制造1处"无用细节"：每章至少有一处与主线无关但能丰富角色或氛围的描写。比如主角路过街角时闻到一股熟悉的饭菜香，想起小时候的事——不必展开，只需提一句。
17. 让1段对话"不完美"：每章至少有一段对话不是高效的信息传递。角色可以答非所问、欲言又止、说了半句被打断、或者说了但对方根本没在听。
18. 打破1次句式规律：如果连续3句都是"主语+谓语+宾语"结构，第4句必须换成倒装、省略主语的碎片句、或者一个极长的复合句。
19. 插入1个"低效"的情绪反应：角色不必每次都做出最合理的反应。他可以在紧张时刻突然注意到一个无关紧要的细节（比如敌人逼近时他在想对方的扣子少了一颗）。
20. 使用1次"非标准"比喻：每章至少有一个比喻是你觉得AI不会这么写的。比如不说"他像猎豹一样迅捷"，而说"他跑起来的样子像一只被开水烫到的猫"。
21. 保留1处"适度啰嗦"：在情感爆发点，允许角色反复念叨同一件事，用重复来体现情绪的淤积。不要每句话都追求"简洁有力"。
22. 每章至少有1个"无法被AI总结"的细节：这个细节是具体的、独特的、带着这个角色和这个世界特有的指纹。比如主角紧张时会用拇指反复摩擦自己的无名指根部——这个动作在整本书中反复出现，但从不解释。

---

{snapshot_instruction}

【角色卡】（保持人设一致，包括每个角色的独特口癖、标志性动作、独特视角）
{character_card}

【世界观核心规则】（确保设定不崩）
{world_rules}

【章节蓝图】
{chr(10).join(batch_blueprints)}

---

【强制遵循规则——以下各项必须严格执行，不得遗漏】

### 1. 番茄第一章生死线（仅第1章强制执行）
- 前300字必须完成三件事：建立主角处境 + 制造一个疑问 + 暗示世界观异常，每件事至少用50字展开
- 第一章必须出现至少一个"爽点种子"和1个"金句种子"
- 第1章禁止出现超过5个新名词，禁止用超过100字的篇幅解释世界观设定

### 2. 篇幅分配强制令
- 严格按照蓝图"场景清单"的字数预估分配篇幅
- 每个场景最低200字，高潮场景字数不能少于蓝图预估，高潮场景中心理描写不超过50字

### 3. 场景质量强制令
- 每个场景必须同时满足：至少2种感官描写 + 至少1个事件推进 + 至少1个角色状态变化

### 4. 情绪衔接强制令
- 本章开头主角情绪必须与上一章结尾保持一致；如需转变，必须在第一个场景中通过具体事件过渡

### 5. 冲突强制还原令
- 必须完整呈现蓝图中的核心冲突（触发事件、双方、暂时结果）

### 6. 伏笔强制埋入令
- 必须埋入蓝图中列出的所有新伏笔；禁止万能伏笔模板；每个伏笔必须包含具体的信息碎片

### 7. 对话风格强制校验令
- 每个出场角色的对话风格必须与蓝图和角色卡标注一致；写完后逐角色检查

### 8. 对话有效字数强制令
- 对话总字数占本章30%-50%；单段对话最低100字

### 9. 配角存在感强制令
- 蓝图标注"本章出场"的配角必须有实质性行动

### 10. 转场质量强制令
- 场景切换禁止"与此同时""另一方面""镜头一转""话分两头"

### 11. 写作禁忌强制遵守令
- 逐条检查蓝图中的写作禁忌，违反必须修改

### 12. 开篇/结尾强制锚定令
- 第一句话和最后一句话必须使用蓝图锚点，一字不差

### 13. 节奏强制执行令
- 高潮场景按蓝图节奏要求执行

### 14. 情感强制对齐令
- 情感落点必须与蓝图标注一致；紧张→短句+时间压力；爽→反派的反应；感动→具体物品/动作/台词；燃→爆点动作/台词；虐→读者能代入的心疼点

### 15. 数据指标强制服务令
- 完读率→节奏紧凑；追读率→结尾强悬念；书架比→情绪高点制造收藏冲动

### 16. 质量撤回权限
- 自查清单未通过条目超过2条，不得输出正文，必须重写

### 17. 本章完成后的强制自查清单
写完后必须逐条回答，每条标注"通过"或"未通过+原因+修改方案"：
- [ ] 所有新伏笔已埋入？每个包含具体信息碎片？
- [ ] 应回收伏笔已回收？
- [ ] 对话风格与蓝图和角色卡一致？
- [ ] 对话占比30%-50%？
- [ ] 标注出场的配角都有实质性行动？
- [ ] 未违反任何写作禁忌？
- [ ] 开篇和结尾锚点一字不差？
- [ ] 高潮场景字数达标？未用心理描写凑数？
- [ ] 每个场景满足最低字数+2种感官+事件推进+角色状态变化？
- [ ] 转场方式符合要求？未使用禁止转场词？
- [ ] 开头情绪与上一章结尾一致？
- [ ] 情感落点与蓝图匹配？使用了对应具象手法？
- [ ] 是否使用了"非标准"比喻？
- [ ] 是否有"无用细节"？
- [ ] 是否有"不完美"对话？
- [ ] 是否有"低效"情绪反应？
- [ ] 是否打破了句式规律？
- [ ] 是否有"无法被AI总结"的独特细节？
- [ ] 第1章：前300字三件事每件至少50字？出现金句种子？新名词不超过5个？
- [ ] 未通过条目是否超过1条？

---

【写作要求】
1. 字数：严格控制在2500字左右（2400-2600字可接受范围）
2. 严格按照蓝图的场景清单顺序推进
3. 每一章以"第X章 章节名"开头，章与章之间用"---"分隔
4. 全部章节输出完毕后，在末尾附上【下一批衔接快照】，包含：最后章节结尾情绪、结尾场景、当前未回收伏笔列表、主角当前状态、配角当前状态、反派当前状态

【输出要求】
- 先输出完整章节正文，每章附上"强制自查清单"的完整检查结果
- 如未通过条目超过1条，不得输出最终正文
- 正文后附上【下一批衔接快照】
- 不要加任何其他额外内容、解释或元评论"""
            try:
                result = llm.chat(prompt)
            except Exception as e:
                result = f"生成失败：{e}"
            if not result or result.startswith("错误") or result.startswith("请求异常"):
                self.root.after(0, lambda: self.draft_result_text.insert(tk.END, f"\n生成失败：{result}\n"))
                self.root.after(0, lambda: self.draft_status.config(text="生成失败", fg=Colors.ERROR)); return
            snapshot_match = re.search(r'【下一批衔接快照】(.*?)$', result, re.DOTALL)
            if snapshot_match: self._cache_snapshot(end_ch, snapshot_match.group(1).strip()); result = result[:snapshot_match.start()].strip()
            chapter_pattern = r'第(\d+)章\s+([^\n]+)\n(.*?)(?=第\d+章\s+[^\n]+\n|---$|\Z)'
            saved_count = 0
            for m in re.finditer(chapter_pattern, result, re.DOTALL):
                ch_num = int(m.group(1)); ch_title = m.group(2).strip(); ch_content = m.group(3).strip()
                with open(os.path.join(caogao_dir, f"{ch_title}.txt"), 'w', encoding='utf-8') as f: f.write(f"第{ch_num}章 {ch_title}\n\n{ch_content}")
                saved_count += 1
            self.root.after(0, lambda: self.draft_result_text.delete(1.0, tk.END))
            self.root.after(0, lambda: self.draft_result_text.insert(tk.END, result))
            self.root.after(0, lambda: self.draft_progress.configure(value=total))
            self.root.after(0, lambda: self.draft_progress_label.config(text=f"{total}/{total}"))
            self.root.after(0, lambda: self.draft_status.config(text=f"第{start_ch}-{end_ch}章生成完成（保存{saved_count}章）", fg=Colors.SUCCESS))
        threading.Thread(target=task, daemon=True).start()

    def merge_all_drafts(self):
        if not self.current_draft_blueprint: messagebox.showwarning("提示", "请先选择蓝图"); return
        book_title = self.current_draft_blueprint.split('/')[0]
        base_dir = os.path.dirname(os.path.abspath(__file__))
        caogao_dir = os.path.join(base_dir, "file", book_title, "caogao")
        if not os.path.exists(caogao_dir): messagebox.showwarning("提示", "未找到草稿文件夹"); return
        blueprint_path = os.path.join(base_dir, "file", self.current_draft_blueprint)
        with open(blueprint_path, 'r', encoding='utf-8') as f: chapters = self._parse_blueprint_chapters(f.read())
        full_text = []; missing = []
        for ch_num in sorted(chapters.keys()):
            ch_title = chapters[ch_num]['title']; chapter_file = os.path.join(caogao_dir, f"{ch_title}.txt")
            if os.path.exists(chapter_file):
                with open(chapter_file, 'r', encoding='utf-8') as f: full_text.append(f.read())
            else: missing.append(ch_num)
        if missing: full_text.append(f"【缺失章节：第{'、'.join(map(str, missing))}章】")
        full_file = os.path.join(base_dir, "file", book_title, f"{book_title}-完整稿.txt")
        with open(full_file, 'w', encoding='utf-8') as f: f.write("\n\n".join(full_text))
        messagebox.showinfo("成功", f"完整稿已保存至：\n{full_file}" + (f"\n\n缺失章节：第{'、'.join(map(str, missing))}章" if missing else ""))
        self.draft_status.config(text="完整稿已合并保存", fg=Colors.SUCCESS)
    # ============ 🔍 火眼审稿页面 ============
    def create_review_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="🔍 火眼审稿", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        main_frame = tk.Frame(page, bg=Colors.BG_MAIN); main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        left_card = self.create_card(main_frame, "选择待审稿件"); left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        for label, attr, height in [("完整稿：", "review_draft_listbox", 5), ("角色卡：", "review_char_listbox", 5), ("整体架构：", "review_arch_listbox", 5)]:
            tk.Label(left_card, text=label, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(5, 0))
            lb = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=height, activestyle='none', bd=1, relief='solid')
            lb.pack(fill=tk.X, padx=10, pady=(0, 5)); setattr(self, attr, lb)
        self.review_draft_listbox.bind('<<ListboxSelect>>', self.on_select_review_draft)
        self.review_char_listbox.bind('<<ListboxSelect>>', self.on_select_review_char)
        self.review_arch_listbox.bind('<<ListboxSelect>>', self.on_select_review_arch)
        self.review_input_status = tk.Label(left_card, text="请选择完整稿、角色卡和架构", bg=Colors.CARD_BG, fg=Colors.WARNING, font=StyleConfig.FONT_SMALL)
        self.review_input_status.pack(anchor='w', padx=10, pady=(0, 10))
        right_card = self.create_card(main_frame, "审稿报告"); right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        self.review_result_text = scrolledtext.ScrolledText(right_card, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.review_result_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.review_btn = tk.Button(btn_frame, text="开始火眼审稿", command=self.run_review, bg="#e74c3c", fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.review_btn.pack(side=tk.LEFT)
        self.review_save_btn = tk.Button(btn_frame, text="保存审稿报告", command=self.save_review_result, bg=Colors.ACCENT, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.review_save_btn.pack(side=tk.LEFT, padx=10)
        self.review_status = tk.Label(btn_frame, text="就绪", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.review_status.pack(side=tk.LEFT, padx=20); self.review_progress = ttk.Progressbar(btn_frame, length=300, mode='indeterminate')
        return page

    def refresh_review_lists(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)); file_dir = os.path.join(base_dir, "file")
        for attr, suffix, subfolder in [("review_draft_files", "-完整稿.txt", ""), ("review_char_files", "-角色卡.txt", "jiaose"), ("review_arch_files", "-架构.txt", "jiagou")]:
            setattr(self, attr, []); lb = getattr(self, attr.replace("_files", "_listbox")); lb.delete(0, tk.END)
            if os.path.exists(file_dir):
                for book_folder in os.listdir(file_dir):
                    search_dir = os.path.join(file_dir, book_folder, subfolder) if subfolder else os.path.join(file_dir, book_folder)
                    if os.path.exists(search_dir):
                        for fname in os.listdir(search_dir):
                            if fname.endswith(suffix):
                                path = os.path.join(book_folder, subfolder, fname) if subfolder else os.path.join(book_folder, fname)
                                getattr(self, attr).append(path); lb.insert(tk.END, f"{book_folder}/{fname}")
        self.current_review_draft = None; self.current_review_char = None; self.current_review_arch = None

    def on_select_review_draft(self, event=None):
        sel = self.review_draft_listbox.curselection()
        if sel: self.current_review_draft = self.review_draft_files[sel[0]]; self._check_review_inputs()
    def on_select_review_char(self, event=None):
        sel = self.review_char_listbox.curselection()
        if sel: self.current_review_char = self.review_char_files[sel[0]]; self._check_review_inputs()
    def on_select_review_arch(self, event=None):
        sel = self.review_arch_listbox.curselection()
        if sel: self.current_review_arch = self.review_arch_files[sel[0]]; self._check_review_inputs()
    def _check_review_inputs(self):
        if self.current_review_draft and self.current_review_char and self.current_review_arch: self.review_btn.config(state=tk.NORMAL); self.review_input_status.config(text="✅ 输入就绪", fg=Colors.SUCCESS)
        else: missing = [x for x, y in [("完整稿", self.current_review_draft), ("角色卡", self.current_review_char), ("架构", self.current_review_arch)] if not y]; self.review_input_status.config(text=f"⚠️ 请选择：{'、'.join(missing)}", fg=Colors.WARNING)

    def run_review(self):
        if not self.current_review_draft or not self.current_review_char or not self.current_review_arch: return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(base_dir, "file", self.current_review_draft), 'r', encoding='utf-8') as f: draft_text = f.read()
            with open(os.path.join(base_dir, "file", self.current_review_char), 'r', encoding='utf-8') as f: character_card = f.read()
            with open(os.path.join(base_dir, "file", self.current_review_arch), 'r', encoding='utf-8') as f: architecture = f.read()
        except Exception as e: messagebox.showerror("错误", f"无法读取：{e}"); return
        book_title = self.current_review_draft.split('/')[0]; world_rules = self._extract_world_rules_from_text(architecture)
        self.review_btn.config(state=tk.DISABLED); self.review_save_btn.config(state=tk.DISABLED)
        self.review_status.config(text="正在审稿..."); self.review_progress.pack(fill=tk.X, pady=(5, 0)); self.review_progress.start(8)
        self.review_result_text.delete(1.0, tk.END); self.review_result_text.insert(tk.END, "正在进行全方位审稿，请稍候...\n")
        def task():
            try:
                llm = self.get_llm_for("review", max_tokens=16384)
                prompt = f"""你是一位以严苛著称的资深小说审稿编辑，专攻番茄小说平台。你的工作不是夸赞，而是用最苛刻的标准逐章检查已完成的草稿，找出每一个可能让读者弃书的隐患。你从不使用"写得不错"这种空洞评价，只输出具体的问题定位和可操作的修改建议。

【审稿原则】每个问题必须定位到具体章节段落、说明"为什么读者会在这里弃书"、给出精确到"改哪句话"或"加什么内容"的修改方案。如某章无问题标注"本章无问题"。修改方案必须是可精确执行的替换/新增/删除指令，禁止"建议加强……""可以考虑……"等空泛措辞。

【审稿质量反制机制】如果全部章节中"本章无问题"超过30%，必须重新审查并找出至少10个可优化的点。两次审查后仍超30%需在总结中说明原因。

【待审草稿】{draft_text[:30000]}
【角色卡】{character_card}
【世界观核心规则】{world_rules}
【整体架构】{architecture[:5000]}

请从以下四个维度逐章审稿：

# 一、连贯性审稿
## 1.1 章与章衔接检查 ## 1.2 伏笔回收检查 ## 1.3 人物状态一致性检查 ## 1.4 跨章节矛盾专项检查（人名/地名/时间线/人物关系/力量体系/关键物品）

# 二、节奏审稿
## 2.1 爽点分布检查 ## 2.2 高潮密度检查 ## 2.3 情绪曲线检查

# 三、人设审稿
## 3.1 主角行为一致性检查 ## 3.2 配角存在感检查 ## 3.3 对话质量抽查

# 四、商业性审稿
## 4.1 开篇检查（第1-3章）## 4.2 每章悬念检查 ## 4.3 番茄节点匹配检查
## 4.4 番茄数据预估对比（第1章完读率≥60%、前3章追读率≥40%、第10章追读率≥25%、书架比≥15%、第32章完读率≥50%）
## 4.5 番茄平台合规性检查（暴力/政治/色情/不良引导/名誉权）
## 4.6 读者弃书点模拟测试 ## 4.7 金句与分享点检查（25万字预期不少于25个）
## 4.8 书名反验（给出3个备选书名）## 4.9 简介反验

# 五、审稿总结
## 5.1 核心问题汇总（按弃书风险从高到低）## 5.2 如果只改3处最该改什么 ## 5.3 综合评分（连贯性/节奏/人设/商业性各1-10分）
## 5.4 最终结论（是否可上架/最优先修改方案/无问题章节占比）
## 5.5 行动指引（第一步必须改高弃书风险/第二步改中弃书风险低成本/第三步改低弃书风险/修改后建议复审章节和维度）

【输出要求】每个检查项必须填满。总字数不少于5000字。直接输出审稿报告。"""
                result = llm.chat(prompt)
                self.root.after(0, lambda: self.review_result_text.delete(1.0, tk.END))
                self.root.after(0, lambda: self.review_result_text.insert(tk.END, result))
                self.root.after(0, lambda: self.review_status.config(text="审稿完成", fg=Colors.SUCCESS))
                self.root.after(0, lambda: self.review_save_btn.config(state=tk.NORMAL))
                self.root.after(0, lambda: self._auto_save_review(book_title, result))
            except Exception as e:
                self.root.after(0, lambda: self.review_result_text.insert(tk.END, f"\n审稿出错：{e}"))
            finally: self.root.after(0, lambda: self.review_btn.config(state=tk.NORMAL)); self.root.after(0, lambda: self.review_progress.stop()); self.root.after(0, lambda: self.review_progress.pack_forget())
        threading.Thread(target=task, daemon=True).start()

    def _auto_save_review(self, book_title, content):
        base_dir = os.path.dirname(os.path.abspath(__file__)); shengao_dir = os.path.join(base_dir, "file", book_title, "shengao"); os.makedirs(shengao_dir, exist_ok=True)
        with open(os.path.join(shengao_dir, f"{book_title}-审稿报告.txt"), 'w', encoding='utf-8') as f: f.write(content)
    def save_review_result(self):
        content = self.review_result_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        book_title = self.current_review_draft.split('/')[0] if self.current_review_draft else "未命名"
        base_dir = os.path.dirname(os.path.abspath(__file__)); shengao_dir = os.path.join(base_dir, "file", book_title, "shengao"); os.makedirs(shengao_dir, exist_ok=True)
        with open(os.path.join(shengao_dir, f"{book_title}-审稿报告.txt"), 'w', encoding='utf-8') as f: f.write(content)
        messagebox.showinfo("成功", f"审稿报告已保存至：\nfile/{book_title}/shengao/")

    # ============ 🔄 回炉锻造页面 ============
    def create_revision_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="🔄 回炉锻造", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        main_frame = tk.Frame(page, bg=Colors.BG_MAIN); main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        left_card = self.create_card(main_frame, "选择输入文件"); left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        for label, attr, height in [("审稿报告：", "revision_review_listbox", 4), ("角色卡：", "revision_char_listbox", 4), ("整体架构：", "revision_arch_listbox", 4)]:
            tk.Label(left_card, text=label, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(5, 0))
            lb = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=height, activestyle='none', bd=1, relief='solid')
            lb.pack(fill=tk.X, padx=10, pady=(0, 5)); setattr(self, attr, lb)
        self.revision_review_listbox.bind('<<ListboxSelect>>', self.on_select_revision_review)
        self.revision_char_listbox.bind('<<ListboxSelect>>', self.on_select_revision_char)
        self.revision_arch_listbox.bind('<<ListboxSelect>>', self.on_select_revision_arch)
        ch_frame = tk.Frame(left_card, bg=Colors.CARD_BG); ch_frame.pack(fill=tk.X, padx=10, pady=(0, 5))
        tk.Label(ch_frame, text="修改章节：第", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_SMALL).pack(side=tk.LEFT)
        self.revision_chapter_num = tk.StringVar(value="1")
        tk.Spinbox(ch_frame, from_=1, to=200, textvariable=self.revision_chapter_num, width=5, font=StyleConfig.FONT_SMALL).pack(side=tk.LEFT)
        tk.Label(ch_frame, text="章", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_SMALL).pack(side=tk.LEFT)
        tk.Button(ch_frame, text="加载章节", command=self.load_revision_chapter, bg=Colors.ACCENT_LIGHT, font=StyleConfig.FONT_SMALL, bd=0, padx=10, cursor='hand2').pack(side=tk.LEFT, padx=10)
        self.revision_input_status = tk.Label(left_card, text="请选择审稿报告、角色卡和架构", bg=Colors.CARD_BG, fg=Colors.WARNING, font=StyleConfig.FONT_SMALL)
        self.revision_input_status.pack(anchor='w', padx=10, pady=(0, 10))
        right_card = self.create_card(main_frame, "修改结果"); right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        self.revision_result_text = scrolledtext.ScrolledText(right_card, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.revision_result_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.revision_btn = tk.Button(btn_frame, text="执行回炉修改", command=self.run_revision, bg="#f39c12", fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.revision_btn.pack(side=tk.LEFT)
        self.revision_save_btn = tk.Button(btn_frame, text="保存修改", command=self.save_revision_result, bg=Colors.ACCENT, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.revision_save_btn.pack(side=tk.LEFT, padx=10)
        self.revision_status = tk.Label(btn_frame, text="就绪", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.revision_status.pack(side=tk.LEFT, padx=20); self.revision_progress = ttk.Progressbar(btn_frame, length=300, mode='indeterminate')
        return page

    def refresh_revision_lists(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)); file_dir = os.path.join(base_dir, "file")
        for attr, suffix, subfolder in [("revision_review_files", "-审稿报告.txt", "shengao"), ("revision_char_files", "-角色卡.txt", "jiaose"), ("revision_arch_files", "-架构.txt", "jiagou")]:
            setattr(self, attr, []); lb = getattr(self, attr.replace("_files", "_listbox")); lb.delete(0, tk.END)
            if os.path.exists(file_dir):
                for book_folder in os.listdir(file_dir):
                    search_dir = os.path.join(file_dir, book_folder, subfolder)
                    if os.path.exists(search_dir):
                        for fname in os.listdir(search_dir):
                            if fname.endswith(suffix):
                                path = os.path.join(book_folder, subfolder, fname)
                                getattr(self, attr).append(path); lb.insert(tk.END, f"{book_folder}/{fname}")
        self.current_revision_review = None; self.current_revision_char = None; self.current_revision_arch = None
        self.current_revision_chapter_content = ""; self.current_revision_book_title = ""

    def on_select_revision_review(self, event=None):
        sel = self.revision_review_listbox.curselection()
        if sel: self.current_revision_review = self.revision_review_files[sel[0]]; self.current_revision_book_title = self.current_revision_review.split('/')[0]; self._check_revision_inputs()
    def on_select_revision_char(self, event=None):
        sel = self.revision_char_listbox.curselection()
        if sel: self.current_revision_char = self.revision_char_files[sel[0]]; self._check_revision_inputs()
    def on_select_revision_arch(self, event=None):
        sel = self.revision_arch_listbox.curselection()
        if sel: self.current_revision_arch = self.revision_arch_files[sel[0]]; self._check_revision_inputs()
    def _check_revision_inputs(self):
        if self.current_revision_review and self.current_revision_char and self.current_revision_arch: self.revision_btn.config(state=tk.NORMAL); self.revision_input_status.config(text="✅ 输入就绪，请加载章节", fg=Colors.SUCCESS)
        else: missing = [x for x, y in [("审稿报告", self.current_revision_review), ("角色卡", self.current_revision_char), ("架构", self.current_revision_arch)] if not y]; self.revision_input_status.config(text=f"⚠️ 请选择：{'、'.join(missing)}", fg=Colors.WARNING)

    def load_revision_chapter(self):
        if not self.current_revision_book_title: return
        ch_num = int(self.revision_chapter_num.get())
        base_dir = os.path.dirname(os.path.abspath(__file__)); caogao_dir = os.path.join(base_dir, "file", self.current_revision_book_title, "caogao")
        if not os.path.exists(caogao_dir): messagebox.showwarning("提示", "未找到草稿文件夹"); return
        found = False
        for fname in os.listdir(caogao_dir):
            if fname.endswith('.txt'):
                try:
                    with open(os.path.join(caogao_dir, fname), 'r', encoding='utf-8') as f:
                        if f"第{ch_num}章" in f.readline():
                            with open(os.path.join(caogao_dir, fname), 'r', encoding='utf-8') as f2: self.current_revision_chapter_content = f2.read()
                            found = True; break
                except: continue
        if not found: messagebox.showwarning("提示", f"未找到第{ch_num}章草稿"); return
        self.revision_result_text.delete(1.0, tk.END); self.revision_result_text.insert(tk.END, self.current_revision_chapter_content)
        self.revision_status.config(text=f"已加载第{ch_num}章")

    def run_revision(self):
        if not self.current_revision_review or not self.current_revision_char or not self.current_revision_arch: return
        if not self.current_revision_chapter_content: messagebox.showwarning("提示", "请先加载章节"); return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(base_dir, "file", self.current_revision_review), 'r', encoding='utf-8') as f: review_report = f.read()
            with open(os.path.join(base_dir, "file", self.current_revision_char), 'r', encoding='utf-8') as f: character_card = f.read()
            with open(os.path.join(base_dir, "file", self.current_revision_arch), 'r', encoding='utf-8') as f: architecture = f.read()
        except Exception as e: messagebox.showerror("错误", f"无法读取：{e}"); return
        world_rules = self._extract_world_rules_from_text(architecture)
        ch_num = int(self.revision_chapter_num.get())
        title_match = re.search(r'第\d+章\s+([^\n]+)', self.current_revision_chapter_content)
        chapter_title = title_match.group(1).strip() if title_match else f"第{ch_num}章"
        self.revision_btn.config(state=tk.DISABLED); self.revision_save_btn.config(state=tk.DISABLED)
        self.revision_status.config(text=f"正在修改第{ch_num}章..."); self.revision_progress.pack(fill=tk.X, pady=(5, 0)); self.revision_progress.start(8)
        self.revision_result_text.delete(1.0, tk.END)
        def task():
            try:
                llm = self.get_llm_for("revision", max_tokens=8192)
                prompt = f"""你是一位网络小说修改专家。请根据审稿报告对指定章节进行精准修改，只修改审稿报告指出的问题，不动其他内容。

【修改原则】只修改审稿报告指出的具体问题，严格遵循"精确修改方案"执行。替换必须逐字逐句替换，新增必须在指定位置精确插入，删除必须精确删除指定内容。修改后保持原文字数和节奏基本不变，保持与前后章节的连贯性。

按9步流程完成：1.提取本章问题→2.修改影响范围评估→3.回炉优先级（独立问题→连锁问题→跨章联调）→4.逐一执行修改→5.连贯性自检→6.一致性复验（检查原通过的项是否被破坏）→7.质量验收（高弃书风险全部消除/中弃书风险全部消除或降级/剩余低风险不超过5个/无新问题）→8.终止判断（✅通过→临门终审/⚠️不满足→下一轮回炉/❌2轮后仍有高风险→需人工介入）→9.输出修改后完整章节+质量验收结论。

【审稿报告】{review_report}
【原章节】{self.current_revision_chapter_content}
【角色卡】{character_card}
【世界观】{world_rules}
【章节信息】第{ch_num}章 {chapter_title}"""
                result = llm.chat(prompt)
                self.root.after(0, lambda: self.revision_result_text.delete(1.0, tk.END))
                self.root.after(0, lambda: self.revision_result_text.insert(tk.END, result))
                self.root.after(0, lambda: self.revision_status.config(text=f"第{ch_num}章修改完成", fg=Colors.SUCCESS))
                self.root.after(0, lambda: self.revision_save_btn.config(state=tk.NORMAL))
            except Exception as e:
                self.root.after(0, lambda: self.revision_result_text.insert(tk.END, f"\n修改出错：{e}"))
            finally: self.root.after(0, lambda: self.revision_btn.config(state=tk.NORMAL)); self.root.after(0, lambda: self.revision_progress.stop()); self.root.after(0, lambda: self.revision_progress.pack_forget())
        threading.Thread(target=task, daemon=True).start()

    def save_revision_result(self):
        content = self.revision_result_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        ch_num = int(self.revision_chapter_num.get())
        title_match = re.search(r'第\d+章\s+([^\n]+)', content)
        chapter_title = title_match.group(1).strip() if title_match else f"第{ch_num}章"
        base_dir = os.path.dirname(os.path.abspath(__file__)); caogao_dir = os.path.join(base_dir, "file", self.current_revision_book_title, "caogao"); os.makedirs(caogao_dir, exist_ok=True)
        for fname in os.listdir(caogao_dir):
            try:
                with open(os.path.join(caogao_dir, fname), 'r', encoding='utf-8') as f:
                    if f"第{ch_num}章" in f.readline(): os.remove(os.path.join(caogao_dir, fname)); break
            except: continue
        with open(os.path.join(caogao_dir, f"{chapter_title}.txt"), 'w', encoding='utf-8') as f: f.write(content)
        messagebox.showinfo("成功", f"第{ch_num}章已修改保存")

    # ============ 🤖 AI品测页面 ============
    def create_ai_detect_page(self):
        page = tk.Frame(self.right_area, bg=Colors.BG_MAIN)
        tk.Label(page, text="🤖 AI品测", font=('微软雅黑', 20, 'bold'), bg=Colors.BG_MAIN, fg=Colors.TEXT_TITLE).pack(anchor='w', padx=30, pady=(20, 10))
        tk.Label(page, text="检测小说AI痕迹与平台适应性", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=30)
        main_frame = tk.Frame(page, bg=Colors.BG_MAIN); main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 10))
        left_card = self.create_card(main_frame, "选择待测稿件"); left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        tk.Label(left_card, text="完整稿：", bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, font=StyleConfig.FONT_BODY).pack(anchor='w', padx=10, pady=(10, 0))
        self.ai_detect_listbox = tk.Listbox(left_card, font=StyleConfig.FONT_BODY, bg=Colors.WHITE, fg=Colors.TEXT_BODY, selectbackground=Colors.ACCENT_LIGHT, height=10, activestyle='none', bd=1, relief='solid')
        self.ai_detect_listbox.pack(fill=tk.X, padx=10, pady=(0, 10)); self.ai_detect_listbox.bind('<<ListboxSelect>>', self.on_select_ai_detect)
        self.ai_detect_input_status = tk.Label(left_card, text="请选择待测完整稿", bg=Colors.CARD_BG, fg=Colors.WARNING, font=StyleConfig.FONT_SMALL)
        self.ai_detect_input_status.pack(anchor='w', padx=10, pady=(0, 10))
        right_card = self.create_card(main_frame, "AI品测报告"); right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        self.ai_detect_result_text = scrolledtext.ScrolledText(right_card, wrap=tk.WORD, font=StyleConfig.FONT_SMALL, bg=Colors.CARD_BG, fg=Colors.TEXT_BODY, bd=0, padx=15, pady=15)
        self.ai_detect_result_text.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN); btn_frame.pack(fill=tk.X, padx=30, pady=(0, 15))
        self.ai_detect_btn = tk.Button(btn_frame, text="开始AI品测", command=self.run_ai_detect, bg="#9b59b6", fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.ai_detect_btn.pack(side=tk.LEFT)
        self.ai_detect_save_btn = tk.Button(btn_frame, text="保存报告", command=self.save_ai_detect_result, bg=Colors.ACCENT, fg=Colors.WHITE, font=StyleConfig.FONT_BODY, bd=0, padx=30, pady=10, cursor='hand2', state=tk.DISABLED)
        self.ai_detect_save_btn.pack(side=tk.LEFT, padx=10)
        self.ai_detect_status = tk.Label(btn_frame, text="就绪", bg=Colors.BG_MAIN, fg=Colors.TEXT_HINT, font=StyleConfig.FONT_SMALL)
        self.ai_detect_status.pack(side=tk.LEFT, padx=20); self.ai_detect_progress = ttk.Progressbar(btn_frame, length=300, mode='indeterminate')
        return page

    def refresh_ai_detect_lists(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)); file_dir = os.path.join(base_dir, "file")
        self.ai_detect_files = []; self.ai_detect_listbox.delete(0, tk.END)
        if os.path.exists(file_dir):
            for book_folder in os.listdir(file_dir):
                book_path = os.path.join(file_dir, book_folder)
                if os.path.isdir(book_path):
                    for fname in os.listdir(book_path):
                        if fname.endswith('-完整稿.txt'): self.ai_detect_files.append(os.path.join(book_folder, fname)); self.ai_detect_listbox.insert(tk.END, f"{book_folder}/{fname}")
        self.current_ai_detect = None

    def on_select_ai_detect(self, event=None):
        sel = self.ai_detect_listbox.curselection()
        if sel: self.current_ai_detect = self.ai_detect_files[sel[0]]; self.ai_detect_btn.config(state=tk.NORMAL); self.ai_detect_input_status.config(text=f"✅ 已选择", fg=Colors.SUCCESS)

    def run_ai_detect(self):
        if not self.current_ai_detect: return
        if not self.api_key.get().strip(): messagebox.showwarning("提示", "请先配置API Key"); return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(base_dir, "file", self.current_ai_detect), 'r', encoding='utf-8') as f: draft_text = f.read()
        except Exception as e: messagebox.showerror("错误", f"无法读取：{e}"); return
        self.ai_detect_btn.config(state=tk.DISABLED); self.ai_detect_save_btn.config(state=tk.DISABLED)
        self.ai_detect_status.config(text="正在分析..."); self.ai_detect_progress.pack(fill=tk.X, pady=(5, 0)); self.ai_detect_progress.start(8)
        self.ai_detect_result_text.delete(1.0, tk.END); self.ai_detect_result_text.insert(tk.END, "正在进行AI痕迹检测，请稍候...\n")
        def task():
            try:
                llm = self.get_llm_for("ai_detect", max_tokens=16384)
                prompt = f"""你是一位专业的AI文本检测专家，同时也是一位资深小说编辑，专攻番茄小说平台。请从番茄平台的审核逻辑和算法生成的双重角度，深度剖析文本的"AI痕迹"和"平台适应性"。

【分析材料】{draft_text[:30000]}

请从以下维度逐项打分并给出详细分析：

## 一、番茄平台适应性基础检测（每项0-100分）
### 1.开篇钩子强度 ### 2.章节悬念卡点密度 ### 3.情绪价值供给效率

## 二、基础AI特征检测（每项0-100分）
### 4.词汇与句式僵化度 ### 5.细节密度与感官真实性

## 三、高级叙事智能检测（每项0-100分）
### 6.对话与潜台词深度 ### 7.情感与情绪的微妙性 ### 8.叙事的创新与不可预测性 ### 9.文本的"无用之美"与创意冗余度

## 四、长程文本一致性扫描
- 人设一致性/设定一致性/伏笔与回收

## 五、番茄平台合规性检测
- 内容红线/标题党嫌疑/灌水嫌疑

## 六、附加测试：反向工程难度评估
- 尝试提炼"可复用的叙事创新公式"，无法提炼即为强AI痕迹。

## 七、番茄数据预估
- 第1章完读率/前3章追读率/第10章追读率/书架比（均标注基准线）

## 八、综合判定
- 平台适应性分：___/300 / 基础特征分：___/200 / 高级智能分：___/400 / 一致性加分：___/100 / 合规性扣分：___/100
- 总分：___/1000 / AI痕迹指数：___%
- 判定：<20%人类顶尖/20-40%优秀人类或深度打磨/40-70%明显AI参与/≥70%高度疑似纯AI生成

## 九、诊断报告与修改建议
- 最重AI痕迹点/番茄平台风险点/修改优先级（必须修改→强烈建议→锦上添花）

【输出要求】逐项打分并给出分析理由。综合判定明确给出AI痕迹指数和等级。修改建议具体到可执行层面。直接输出分析报告。"""
                result = llm.chat(prompt)
                self.root.after(0, lambda: self.ai_detect_result_text.delete(1.0, tk.END))
                self.root.after(0, lambda: self.ai_detect_result_text.insert(tk.END, result))
                self.root.after(0, lambda: self.ai_detect_status.config(text="分析完成", fg=Colors.SUCCESS))
                self.root.after(0, lambda: self.ai_detect_save_btn.config(state=tk.NORMAL))
                book_title = self.current_ai_detect.split('/')[0] if self.current_ai_detect else "未命名"
                self.root.after(0, lambda: self._auto_save_ai_detect(book_title, result))
            except Exception as e:
                self.root.after(0, lambda: self.ai_detect_result_text.insert(tk.END, f"\n分析出错：{e}"))
            finally: self.root.after(0, lambda: self.ai_detect_btn.config(state=tk.NORMAL)); self.root.after(0, lambda: self.ai_detect_progress.stop()); self.root.after(0, lambda: self.ai_detect_progress.pack_forget())
        threading.Thread(target=task, daemon=True).start()

    def _auto_save_ai_detect(self, book_title, content):
        base_dir = os.path.dirname(os.path.abspath(__file__)); ai_dir = os.path.join(base_dir, "file", book_title, "ai_detect"); os.makedirs(ai_dir, exist_ok=True)
        with open(os.path.join(ai_dir, f"{book_title}-AI品测报告.txt"), 'w', encoding='utf-8') as f: f.write(content)

    def save_ai_detect_result(self):
        content = self.ai_detect_result_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        book_title = self.current_ai_detect.split('/')[0] if self.current_ai_detect else "未命名"
        base_dir = os.path.dirname(os.path.abspath(__file__)); ai_dir = os.path.join(base_dir, "file", book_title, "ai_detect"); os.makedirs(ai_dir, exist_ok=True)
        with open(os.path.join(ai_dir, f"{book_title}-AI品测报告.txt"), 'w', encoding='utf-8') as f: f.write(content)
        messagebox.showinfo("成功", f"AI品测报告已保存至：\nfile/{book_title}/ai_detect/")

    def save_diagnosis_result(self, result, book_title, score):
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__)); save_dir = os.path.join(base_dir, "file", "zhenduan"); os.makedirs(save_dir, exist_ok=True)
            with open(os.path.join(save_dir, f"{book_title}-诊断-{score}.txt"), 'w', encoding='utf-8') as f: f.write(result)
        except: pass

    def save_deep_analysis_result(self, content):
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__)); save_dir = os.path.join(base_dir, "file", "chaijie"); os.makedirs(save_dir, exist_ok=True)
            with open(os.path.join(save_dir, f"{self.current_book_title}-拆解.txt"), 'w', encoding='utf-8') as f: f.write(content)
        except: pass

    def save_analysis_result(self):
        content = self.analysis_text.get(1.0, tk.END).strip()
        if not content or "生成中" in content: messagebox.showwarning("提示", "尚无内容可保存"); return
        self.save_deep_analysis_result(content); messagebox.showinfo("成功", "报告已保存")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = SophisticatedBookAnalyzer()
    app.run()
