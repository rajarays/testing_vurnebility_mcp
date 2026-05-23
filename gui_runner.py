import os
import threading
from datetime import datetime, timezone, timedelta
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# Import core dependencies from the app package
from app import create_app
from app.models import db, Repository, SecurityIssue, MaintainabilityIssue
from app.services.collector import DataCollector, CollectionError
from app.domain import RepoData, RepoMeta
from app.analyzers.security import SecurityAnalyzer
from app.analyzers.maintainability import MaintainabilityAnalyzer
from app.analyzers.documentation import DocumentationAnalyzer
from app.services.scoring import composite_score, quality_label

# Color Palette (Catppuccin Mocha-inspired)
BG_MAIN = "#1e1e2e"
BG_CARD = "#252538"
BG_INPUT = "#11111b"
BG_HEADER = "#313244"
FG_MAIN = "#cdd6f4"
FG_SUB = "#a6adc8"
COLOR_PRIMARY = "#89b4fa"  # Blue
COLOR_ACCENT = "#cba6f7"   # Mauve

# Quality Label Colors
COLORS_QUALITY = {
    "Excellent": "#a6e3a1",   # Green
    "Good": "#89b4fa",        # Blue
    "Fair": "#f9e2af",        # Yellow
    "Poor": "#fab387",        # Orange
    "Critical": "#f38ba8"     # Red
}

class MCPQualityGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("MCP Quality Evaluator - GUI Pengujian")
        self.root.geometry("950x750")
        self.root.minsize(900, 700)
        self.root.configure(bg=BG_MAIN)
        
        # Initialize Flask App Context
        self.flask_app = create_app()
        
        self.current_repo_data = None
        self.is_running = False
        
        self.setup_styles()
        self.build_ui()
        
        # Load environment variables if any
        token = os.getenv("GITHUB_TOKEN")
        if not token:
            self.update_log("Peringatan: GITHUB_TOKEN tidak ditemukan di file .env.\nBatas limit rate API GitHub tanpa token adalah 60 request per jam.\n")
        else:
            self.update_log("GITHUB_TOKEN berhasil dimuat.\n")

    def setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Configure Frames
        self.style.configure("TFrame", background=BG_MAIN)
        self.style.configure("Card.TFrame", background=BG_CARD, relief="flat", borderwidth=0)
        
        # Configure Labels
        self.style.configure("TLabel", background=BG_MAIN, foreground=FG_MAIN, font=("Segoe UI", 10))
        self.style.configure("Card.TLabel", background=BG_CARD, foreground=FG_MAIN, font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", background=BG_MAIN, foreground=COLOR_PRIMARY, font=("Segoe UI", 13, "bold"))
        self.style.configure("CardHeader.TLabel", background=BG_CARD, foreground=COLOR_ACCENT, font=("Segoe UI", 11, "bold"))
        
        # Big Score Labels
        self.style.configure("CQS.TLabel", background=BG_CARD, foreground=FG_MAIN, font=("Segoe UI", 36, "bold"))
        self.style.configure("CQSLabel.TLabel", background=BG_CARD, foreground=FG_SUB, font=("Segoe UI", 10, "italic"))
        self.style.configure("LabelRating.TLabel", background=BG_CARD, foreground=FG_MAIN, font=("Segoe UI", 16, "bold"))
        
        # Checkbuttons
        self.style.configure("TCheckbutton", background=BG_MAIN, foreground=FG_MAIN, font=("Segoe UI", 9))
        self.style.map("TCheckbutton", background=[("active", BG_MAIN)], foreground=[("active", FG_MAIN)])
        
        # Buttons
        self.style.configure("TButton", font=("Segoe UI", 10, "bold"), borderwidth=0, focuscolor="none")
        self.style.map("TButton",
            background=[("active", "#b4befe"), ("disabled", "#45475a"), ("!disabled", COLOR_PRIMARY)],
            foreground=[("active", "#11111b"), ("disabled", "#a6adc8"), ("!disabled", "#11111b")]
        )
        
        # Secondary Button
        self.style.configure("Secondary.TButton", font=("Segoe UI", 10, "bold"), borderwidth=0, focuscolor="none")
        self.style.map("Secondary.TButton",
            background=[("active", "#585b70"), ("disabled", "#45475a"), ("!disabled", "#313244")],
            foreground=[("active", FG_MAIN), ("disabled", "#a6adc8"), ("!disabled", FG_MAIN)]
        )
        
        # Progressbar
        self.style.configure("Horizontal.TProgressbar", background=COLOR_PRIMARY, troughcolor=BG_CARD, thickness=8)
        
        # Entry
        self.style.configure("TEntry", fieldbackground=BG_INPUT, foreground=FG_MAIN, borderwidth=0)
        
        # Treeview Scrollbar
        self.style.configure("Treeview", 
            background=BG_CARD, 
            foreground=FG_MAIN, 
            fieldbackground=BG_CARD,
            rowheight=25,
            font=("Segoe UI", 9)
        )
        self.style.map("Treeview", background=[("selected", COLOR_PRIMARY)], foreground=[("selected", "#11111b")])
        self.style.configure("Treeview.Heading", background=BG_HEADER, foreground=FG_MAIN, font=("Segoe UI", 9, "bold"))
        self.style.map("Treeview.Heading", background=[("active", BG_HEADER)])

    def build_ui(self):
        # Master Layout: Top, Middle, Bottom, Footer
        
        # 1. TOP PANEL: Input URL & Trigger Button
        top_frame = ttk.Frame(self.root, padding=15)
        top_frame.pack(fill="x")
        
        title_lbl = ttk.Label(top_frame, text="MCP Quality Evaluator", style="Header.TLabel")
        title_lbl.pack(anchor="w", pady=(0, 10))
        
        input_container = ttk.Frame(top_frame)
        input_container.pack(fill="x")
        
        url_lbl = ttk.Label(input_container, text="URL GitHub:")
        url_lbl.pack(side="left", padx=(0, 10))
        
        self.url_var = tk.StringVar(value="https://github.com/modelcontextprotocol/servers")
        self.url_entry = tk.Entry(input_container, textvariable=self.url_var, bg=BG_INPUT, fg=FG_MAIN, insertbackground=FG_MAIN, relief="flat", font=("Segoe UI", 10), bd=5)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.force_var = tk.BooleanVar(value=False)
        self.force_check = ttk.Checkbutton(input_container, text="Force Re-Analyze", variable=self.force_var)
        self.force_check.pack(side="left", padx=(0, 15))
        
        self.btn_analyze = ttk.Button(input_container, text="Mulai Uji", command=self.start_analysis)
        self.btn_analyze.pack(side="left", ipadx=10)
        
        # Progress Bar (Hidden initially)
        self.progress = ttk.Progressbar(top_frame, mode="indeterminate", style="Horizontal.TProgressbar")
        
        # Separator
        sep1 = tk.Frame(self.root, height=1, bg=BG_HEADER)
        sep1.pack(fill="x", padx=15, pady=5)
        
        # 2. MIDDLE PANEL: Dashboard Results (Metadata & Scores)
        middle_frame = ttk.Frame(self.root, padding=15)
        middle_frame.pack(fill="x")
        
        # Left Card: Metadata
        self.meta_card = ttk.Frame(middle_frame, style="Card.TFrame", padding=15)
        self.meta_card.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        meta_title = ttk.Label(self.meta_card, text="Informasi Repositori", style="CardHeader.TLabel")
        meta_title.pack(anchor="w", pady=(0, 10))
        
        self.meta_grid = ttk.Frame(self.meta_card, style="Card.TFrame")
        self.meta_grid.pack(fill="both", expand=True)
        
        # Placeholder labels in metadata grid
        self.meta_labels = {}
        fields = [
            ("Nama Repositori", "-"),
            ("Pemilik / Owner", "-"),
            ("Bahasa Utama", "-"),
            ("Jumlah Stars", "-"),
            ("Jumlah Forks", "-"),
            ("Kontributor", "-"),
            ("Integrasi CI/CD", "-"),
            ("Lisensi", "-")
        ]
        
        for idx, (label_text, val) in enumerate(fields):
            row = idx % 4
            col = (idx // 4) * 2
            
            lbl = ttk.Label(self.meta_grid, text=f"{label_text}:", style="Card.TLabel", font=("Segoe UI", 9, "bold"))
            lbl.grid(row=row, column=col, sticky="w", pady=4, padx=(0, 10))
            
            val_lbl = ttk.Label(self.meta_grid, text=val, style="Card.TLabel", font=("Segoe UI", 9))
            val_lbl.grid(row=row, column=col+1, sticky="w", pady=4, padx=(0, 30))
            self.meta_labels[label_text] = val_lbl
            
        # Right Card: Scores Dashboard
        self.score_card = ttk.Frame(middle_frame, style="Card.TFrame", padding=15, width=320)
        self.score_card.pack(side="right", fill="both")
        self.score_card.pack_propagate(False)
        
        score_title = ttk.Label(self.score_card, text="Skor Evaluasi", style="CardHeader.TLabel")
        score_title.pack(anchor="w", pady=(0, 5))
        
        score_sub_frame = ttk.Frame(self.score_card, style="Card.TFrame")
        score_sub_frame.pack(fill="x", pady=5)
        
        self.cqs_val_lbl = ttk.Label(score_sub_frame, text="0.0", style="CQS.TLabel")
        self.cqs_val_lbl.pack(side="left")
        
        label_side_frame = ttk.Frame(score_sub_frame, style="Card.TFrame")
        label_side_frame.pack(side="left", padx=15, fill="y")
        
        self.quality_lbl = ttk.Label(label_side_frame, text="Critical", style="LabelRating.TLabel")
        self.quality_lbl.pack(anchor="w", pady=(5, 0))
        
        cqs_desc = ttk.Label(label_side_frame, text="Composite Quality Score", style="CQSLabel.TLabel")
        cqs_desc.pack(anchor="w")
        
        # Subscores Progress Bars
        self.subscore_frame = ttk.Frame(self.score_card, style="Card.TFrame")
        self.subscore_frame.pack(fill="x", pady=(10, 0))
        
        self.subscores = {}
        for sub in ["Security", "Maintainability", "Documentation"]:
            sub_container = ttk.Frame(self.subscore_frame, style="Card.TFrame")
            sub_container.pack(fill="x", pady=3)
            
            sub_lbl = ttk.Label(sub_container, text=f"{sub}:", style="Card.TLabel", font=("Segoe UI", 9))
            sub_lbl.pack(side="left")
            
            sub_val_lbl = ttk.Label(sub_container, text="0.0", style="Card.TLabel", font=("Segoe UI", 9, "bold"))
            sub_val_lbl.pack(side="right")
            self.subscores[sub] = sub_val_lbl
            
        # Separator
        sep2 = tk.Frame(self.root, height=1, bg=BG_HEADER)
        sep2.pack(fill="x", padx=15, pady=5)
        
        # 3. BOTTOM PANEL: Notebook with Findings & Logs
        bottom_frame = ttk.Frame(self.root, padding=15)
        bottom_frame.pack(fill="both", expand=True)
        
        self.notebook = ttk.Notebook(bottom_frame)
        self.notebook.pack(fill="both", expand=True)
        
        # Tab 1: Security Issues
        self.sec_tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.sec_tab, text="Temuan Keamanan (Security)")
        self.build_security_tab()
        
        # Tab 2: Maintainability Issues
        self.maint_tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.maint_tab, text="Temuan Pemeliharaan (Maintainability)")
        self.build_maintainability_tab()
        
        # Tab 3: Analisis Penurunan Skor
        self.deduct_tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.deduct_tab, text="Analisis Penurunan Skor")
        self.build_deduction_tab()
        
        # Tab 4: Process Log
        self.log_tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.log_tab, text="Log Proses")
        self.build_log_tab()
        
        # 4. FOOTER PANEL: Export Report & Status
        footer_frame = ttk.Frame(self.root, padding=(15, 10, 15, 15))
        footer_frame.pack(fill="x")
        
        self.btn_export = ttk.Button(footer_frame, text="Ekspor Laporan (Markdown)", style="Secondary.TButton", state="disabled", command=self.export_report)
        self.btn_export.pack(side="left", ipadx=10)
        
        credit_lbl = ttk.Label(footer_frame, text="Evaluator MCP Server · GUI untuk Skripsi", font=("Segoe UI", 9, "italic"), foreground=FG_SUB)
        credit_lbl.pack(side="right")

    def build_security_tab(self):
        columns = ("severity", "type", "file", "line", "desc")
        self.sec_tree = ttk.Treeview(self.sec_tab, columns=columns, show="headings")
        self.sec_tree.heading("severity", text="Severity")
        self.sec_tree.heading("type", text="Tipe Isu")
        self.sec_tree.heading("file", text="File")
        self.sec_tree.heading("line", text="Baris")
        self.sec_tree.heading("desc", text="Deskripsi Temuan")
        
        self.sec_tree.column("severity", width=80, anchor="center")
        self.sec_tree.column("type", width=130, anchor="w")
        self.sec_tree.column("file", width=180, anchor="w")
        self.sec_tree.column("line", width=60, anchor="center")
        self.sec_tree.column("desc", width=400, anchor="w")
        
        vsb = ttk.Scrollbar(self.sec_tab, orient="vertical", command=self.sec_tree.yview)
        self.sec_tree.configure(yscrollcommand=vsb.set)
        
        self.sec_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def build_maintainability_tab(self):
        columns = ("type", "file", "func", "val", "threshold")
        self.maint_tree = ttk.Treeview(self.maint_tab, columns=columns, show="headings")
        self.maint_tree.heading("type", text="Tipe Isu")
        self.maint_tree.heading("file", text="File")
        self.maint_tree.heading("func", text="Fungsi")
        self.maint_tree.heading("val", text="Nilai")
        self.maint_tree.heading("threshold", text="Batas Toleransi")
        
        self.maint_tree.column("type", width=150, anchor="w")
        self.maint_tree.column("file", width=250, anchor="w")
        self.maint_tree.column("func", width=180, anchor="w")
        self.maint_tree.column("val", width=80, anchor="center")
        self.maint_tree.column("threshold", width=100, anchor="center")
        
        vsb = ttk.Scrollbar(self.maint_tab, orient="vertical", command=self.maint_tree.yview)
        self.maint_tree.configure(yscrollcommand=vsb.set)
        
        self.maint_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def build_deduction_tab(self):
        columns = ("dimensi", "penyebab", "dampak", "saran")
        self.deduct_tree = ttk.Treeview(self.deduct_tab, columns=columns, show="headings")
        self.deduct_tree.heading("dimensi", text="Dimensi / Kategori")
        self.deduct_tree.heading("penyebab", text="Penyebab Penurunan")
        self.deduct_tree.heading("dampak", text="Dampak pada Skor")
        self.deduct_tree.heading("saran", text="Rekomendasi Perbaikan")
        
        self.deduct_tree.column("dimensi", width=130, anchor="center")
        self.deduct_tree.column("penyebab", width=250, anchor="w")
        self.deduct_tree.column("dampak", width=200, anchor="w")
        self.deduct_tree.column("saran", width=320, anchor="w")
        
        vsb = ttk.Scrollbar(self.deduct_tab, orient="vertical", command=self.deduct_tree.yview)
        self.deduct_tree.configure(yscrollcommand=vsb.set)
        
        self.deduct_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def build_log_tab(self):
        self.log_txt = tk.Text(self.log_tab, wrap="word", bg=BG_INPUT, fg=FG_MAIN, insertbackground=FG_MAIN, font=("Consolas", 9), relief="flat")
        vsb = ttk.Scrollbar(self.log_tab, orient="vertical", command=self.log_txt.yview)
        self.log_txt.configure(yscrollcommand=vsb.set)
        
        self.log_txt.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def update_log(self, msg):
        self.log_txt.configure(state="normal")
        self.log_txt.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
        self.log_txt.see("end")
        self.log_txt.configure(state="disabled")

    def start_analysis(self):
        if self.is_running:
            return
        
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "URL repositori GitHub tidak boleh kosong!")
            return
        
        if not url.lower().startswith("https://github.com/"):
            messagebox.showerror("Error", "URL harus berupa link GitHub yang valid (contoh: https://github.com/owner/repo)!")
            return

        self.is_running = True
        self.btn_analyze.configure(state="disabled")
        self.url_entry.configure(state="disabled")
        self.force_check.configure(state="disabled")
        self.btn_export.configure(state="disabled")
        self.progress.pack(fill="x", pady=(10, 0))
        self.progress.start(10)
        
        # Clear old tree items
        for item in self.sec_tree.get_children():
            self.sec_tree.delete(item)
        for item in self.maint_tree.get_children():
            self.maint_tree.delete(item)
        for item in self.deduct_tree.get_children():
            self.deduct_tree.delete(item)
            
        # Switch to Process Log tab automatically
        self.notebook.select(3)
        
        self.update_log(f"Memulai analisis untuk link: {url}")
        
        # Start thread
        force = self.force_var.get()
        t = threading.Thread(target=self.run_analysis_thread, args=(url, force), daemon=True)
        t.start()

    def run_analysis_thread(self, url, force):
        try:
            self.update_log("Menginisialisasi pipeline analisis...")
            with self.flask_app.app_context():
                # 1. Check cache first unless force is true
                cached = Repository.query.filter_by(github_url=url).first()
                ttl = timedelta(hours=self.flask_app.config["CACHE_TTL_HOURS"])
                now = datetime.now(timezone.utc)
                if cached and not force and cached.analyzed_at:
                    analyzed_at = cached.analyzed_at
                    if analyzed_at.tzinfo is None:
                        analyzed_at = analyzed_at.replace(tzinfo=timezone.utc)
                    if now - analyzed_at < ttl:
                        self.update_log("Menggunakan hasil analisis dari database (cache aktif)...")
                        self.root.after(0, lambda: self.show_results(cached))
                        return

                # 2. Collect data
                self.update_log("Menghubungkan ke GitHub API...")
                collector = DataCollector(
                    cache_dir=self.flask_app.config["REPO_CACHE_DIR"],
                    min_stars=self.flask_app.config["MIN_STARS"],
                )
                
                # Check url parse
                owner, repo_name = collector.parse_url(url)
                self.update_log(f"Menarik metadata repositori {owner}/{repo_name}...")
                meta = collector.fetch_metadata(owner, repo_name, url)
                
                if meta.stars_count < collector.min_stars:
                    raise CollectionError(f"Repository hanya memiliki {meta.stars_count} stars; minimum {collector.min_stars}.")
                
                self.update_log(f"Mengunduh repositori {owner}/{repo_name} (Git Clone/Pull)...")
                local_path = collector.clone_or_update(url, owner, repo_name)
                
                # Filter files
                self.update_log("Mengidentifikasi file kode (Python, TypeScript, JavaScript)...")
                all_files = [p for p in local_path.rglob("*") if p.is_file() and ".git" not in p.parts]
                py_files = collector._filter_files(all_files, {".py"})
                ts_files = collector._filter_files(all_files, {".ts", ".tsx"})
                js_files = collector._filter_files(all_files, {".js", ".jsx", ".mjs", ".cjs"})
                all_code = py_files + ts_files + js_files
                repo_data = RepoData(meta, local_path, py_files, ts_files, js_files, all_code, all_files)

                # 3. Analyze Security
                self.update_log("Menjalankan Security Analyzer...")
                security = SecurityAnalyzer().analyze(repo_data)

                # 4. Analyze Maintainability
                self.update_log("Menjalankan Maintainability Analyzer...")
                maintainability = MaintainabilityAnalyzer().analyze(repo_data)

                # 5. Analyze Documentation
                self.update_log("Menjalankan Documentation Analyzer...")
                documentation = DocumentationAnalyzer().analyze(repo_data)

                # 6. Scoring
                self.update_log("Menghitung Composite Quality Score (CQS)...")
                cqs, penalties = composite_score(security, maintainability, documentation, repo_data)

                # 7. Save to DB
                self.update_log("Menyimpan/memperbarui data hasil pengujian di database SQLite...")
                repo = cached or Repository(github_url=url)
                repo.owner = repo_data.meta.owner
                repo.repo_name = repo_data.meta.repo_name
                repo.primary_language = repo_data.meta.primary_language
                repo.stars_count = repo_data.meta.stars_count
                repo.forks_count = repo_data.meta.forks_count
                repo.open_issues_count = repo_data.meta.open_issues_count
                repo.total_issues_count = repo_data.meta.total_issues_count
                repo.last_commit_date = repo_data.meta.last_commit_date
                repo.contributor_count = repo_data.meta.contributor_count
                repo.has_ci = repo_data.meta.has_ci
                repo.license_name = repo_data.meta.license_name
                repo.default_branch = repo_data.meta.default_branch
                repo.security_score = security.score
                repo.maintainability_score = maintainability.score
                repo.documentation_score = documentation.score
                repo.composite_score = cqs
                repo.quality_label = quality_label(cqs)
                repo.analyzed_at = now

                repo.security_issues.clear()
                repo.maintainability_issues.clear()
                for finding in security.findings:
                    repo.security_issues.append(
                        SecurityIssue(
                            issue_type=finding.issue_type,
                            severity=finding.severity,
                            file_path=finding.file_path,
                            line_number=finding.line_number,
                            description=finding.description,
                            cwe_id=finding.cwe_id,
                        )
                    )
                for finding in maintainability.findings:
                    repo.maintainability_issues.append(
                        MaintainabilityIssue(
                            issue_type=finding.issue_type,
                            file_path=finding.file_path,
                            function_name=finding.function_name,
                            metric_value=finding.metric_value,
                            threshold=finding.threshold,
                        )
                    )

                if penalties:
                    for penalty in penalties:
                        repo.security_issues.append(
                            SecurityIssue(
                                issue_type="hard_penalty",
                                severity="CRITICAL",
                                file_path="",
                                line_number=None,
                                description=penalty,
                            )
                        )

                db.session.add(repo)
                db.session.commit()

                self.update_log("Semua proses analisis selesai dengan sukses!")
                # Get the repo object with eager loaded details before passing to main thread
                # Wait, to make sure it's fully loaded, we extract its dictionary form or pass it, 
                # but inside show_results we need its issues too. Since the session commits, we can 
                # convert it to dict including issues.
                repo_dict = repo.to_dict(include_issues=True)
                self.root.after(0, lambda: self.show_results_dict(repo_dict))
                
        except CollectionError as e:
            self.update_log(f"Error Koleksi Data: {str(e)}")
            self.root.after(0, lambda: self.on_error(f"Gagal mengumpulkan data: {str(e)}"))
        except Exception as e:
            self.update_log(f"Error Tidak Terduga: {str(e)}")
            self.root.after(0, lambda: self.on_error(f"Gagal memproses analisis:\n{str(e)}"))

    def show_results(self, repo):
        # Fallback method if called directly with a DB object
        with self.flask_app.app_context():
            repo_dict = repo.to_dict(include_issues=True)
        self.show_results_dict(repo_dict)

    def show_results_dict(self, repo_dict):
        self.current_repo_data = repo_dict
        
        # Stop loading progress
        self.progress.stop()
        self.progress.pack_forget()
        self.is_running = False
        self.btn_analyze.configure(state="normal")
        self.url_entry.configure(state="normal")
        self.force_check.configure(state="normal")
        self.btn_export.configure(state="normal")
        
        # Update Metadata Labels
        self.meta_labels["Nama Repositori"].configure(text=repo_dict.get("repo_name", "-"))
        self.meta_labels["Pemilik / Owner"].configure(text=repo_dict.get("owner", "-"))
        self.meta_labels["Bahasa Utama"].configure(text=repo_dict.get("primary_language", "-") or "-")
        self.meta_labels["Jumlah Stars"].configure(text=str(repo_dict.get("stars_count", 0)))
        self.meta_labels["Jumlah Forks"].configure(text=str(repo_dict.get("forks_count", 0)))
        self.meta_labels["Kontributor"].configure(text=str(repo_dict.get("contributor_count", 0)))
        self.meta_labels["Integrasi CI/CD"].configure(text="Ya (Terintegrasi)" if repo_dict.get("has_ci") else "Tidak")
        self.meta_labels["Lisensi"].configure(text=repo_dict.get("license_name", "-") or "-")
        
        # Update Scores
        cqs = repo_dict.get("composite_score", 0.0)
        q_label = repo_dict.get("quality_label", "Critical")
        
        self.cqs_val_lbl.configure(text=f"{cqs:.1f}")
        self.quality_lbl.configure(text=q_label, foreground=COLORS_QUALITY.get(q_label, FG_MAIN))
        
        self.subscores["Security"].configure(text=f"{repo_dict.get('security_score', 0.0):.1f}")
        self.subscores["Maintainability"].configure(text=f"{repo_dict.get('maintainability_score', 0.0):.1f}")
        self.subscores["Documentation"].configure(text=f"{repo_dict.get('documentation_score', 0.0):.1f}")
        
        # Populate Security Issues
        for issue in repo_dict.get("security_issues", []):
            line_str = str(issue.get("line_number")) if issue.get("line_number") is not None else "-"
            self.sec_tree.insert("", "end", values=(
                issue.get("severity", ""),
                issue.get("issue_type", ""),
                issue.get("file_path", "") or "-",
                line_str,
                issue.get("description", "")
            ))
            
        # Populate Maintainability Issues
        for issue in repo_dict.get("maintainability_issues", []):
            val_str = f"{issue.get('metric_value', 0.0):.1f}"
            thresh_str = f"{issue.get('threshold', 0.0):.1f}"
            self.maint_tree.insert("", "end", values=(
                issue.get("issue_type", ""),
                issue.get("file_path", "") or "-",
                issue.get("function_name", "") or "-",
                val_str,
                thresh_str
            ))

        # Generate & Populate Deduction Analysis
        deductions = []
        sec_issues = repo_dict.get("security_issues", [])
        maint_issues = repo_dict.get("maintainability_issues", [])
        
        # 1. Composite Penalties (Penalti CQS)
        for issue in sec_issues:
            if issue.get("issue_type") == "hard_penalty":
                deductions.append((
                    "Composite Penalty",
                    issue.get("description", ""),
                    "Membatasi CQS secara drastis",
                    "Selesaikan celah keamanan utama terlebih dahulu."
                ))
                
        last_commit_raw = repo_dict.get("last_commit_date")
        if last_commit_raw:
            try:
                last_commit = datetime.fromisoformat(last_commit_raw)
                days = (datetime.now(timezone.utc) - last_commit).days
                if days > 365:
                    deductions.append((
                        "Composite Penalty",
                        f"Repositori tidak aktif selama {days} hari (> 1 tahun)",
                        "-10.0 poin pada skor CQS",
                        "Lakukan aktivitas commit/pembaruan minimal setahun sekali."
                    ))
            except Exception:
                pass

        # 2. Security Deductions
        sec_weights = {
            "credential_exposure": (0.30, "Kredensial Bocor"),
            "tool_poisoning": (0.25, "Potensi Tool Poisoning"),
            "access_control": (0.20, "Celah Kontrol Akses"),
            "transport_security": (0.15, "TLS Verification Bypass"),
            "input_validation": (0.05, "eval/exec Tanpa Sanitasi"),
            "cors_resource": (0.05, "CORS Wildcard Terdeteksi")
        }
        sec_severity_vals = {"BLOCKER": 20, "CRITICAL": 10, "MAJOR": 5, "MINOR": 2}
        
        for issue in sec_issues:
            itype = issue.get("issue_type")
            if itype in sec_weights:
                weight, name = sec_weights[itype]
                sev = issue.get("severity", "MINOR")
                sev_val = sec_severity_vals.get(sev, 2)
                penalty = weight * sev_val
                file_info = f" di berkas {os.path.basename(issue.get('file_path'))}" if issue.get("file_path") else ""
                line_info = f" baris {issue.get('line_number')}" if issue.get("line_number") is not None else ""
                
                deductions.append((
                    "Keamanan (Security)",
                    f"{name}{file_info}{line_info}",
                    f"-{penalty:.1f} poin pada skor Keamanan",
                    "Perbaiki kerentanan keamanan spesifik di berkas tersebut."
                ))

        # 3. Maintainability Deductions
        if not repo_dict.get("has_ci"):
            deductions.append((
                "Pemeliharaan (Maint)",
                "Tidak memiliki konfigurasi CI/CD Workflow",
                "-10.0 poin pada skor Pemeliharaan",
                "Buat file konfigurasi workflow CI/CD di folder .github/workflows/."
            ))
            
        contribs = repo_dict.get("contributor_count", 0)
        if contribs == 0:
            deductions.append((
                "Pemeliharaan (Maint)",
                "Tidak terdeteksi adanya kontributor",
                "-15.0 poin pada skor Pemeliharaan",
                "Undang pengembang lain untuk berkolaborasi dalam repositori."
            ))
        elif contribs == 1:
            deductions.append((
                "Pemeliharaan (Maint)",
                "Hanya ada 1 kontributor (Single Point of Failure)",
                "-11.3 poin pada skor Pemeliharaan",
                "Tambahkan kolaborator untuk keberlangsungan proyek."
            ))
        elif contribs < 5:
            deductions.append((
                "Pemeliharaan (Maint)",
                f"Jumlah kontributor sedikit ({contribs} kontributor)",
                "-6.0 poin pada skor Pemeliharaan",
                "Tingkatkan kolaborasi atau partisipasi komunitas."
            ))
            
        if last_commit_raw:
            try:
                last_commit = datetime.fromisoformat(last_commit_raw)
                days = (datetime.now(timezone.utc) - last_commit).days
                if days > 365:
                    deductions.append((
                        "Pemeliharaan (Maint)",
                        f"Repositori tidak aktif selama {days} hari (> 1 tahun)",
                        "-15.0 poin pada skor Pemeliharaan",
                        "Lakukan pembaruan berkala pada dependensi/kode."
                    ))
                elif days > 90:
                    deductions.append((
                        "Pemeliharaan (Maint)",
                        f"Repositori tidak aktif selama {days} hari (> 3 bulan)",
                        "-9.0 poin pada skor Pemeliharaan",
                        "Lakukan pemeliharaan atau aktivitas commit baru."
                    ))
                elif days > 30:
                    deductions.append((
                        "Pemeliharaan (Maint)",
                        f"Repositori tidak aktif selama {days} hari (> 1 bulan)",
                        "-3.8 poin pada skor Pemeliharaan",
                        "Pertahankan keaktifan pengembangan proyek."
                    ))
            except Exception:
                pass
                
        open_i = repo_dict.get("open_issues_count", 0)
        total_i = repo_dict.get("total_issues_count", 0)
        if total_i > 0:
            ratio = open_i / total_i
            penalty = ratio * 100 * 0.10
            if ratio > 0.2:
                deductions.append((
                    "Pemeliharaan (Maint)",
                    f"Banyak issue belum terselesaikan ({open_i} dari {total_i} open)",
                    f"-{penalty:.1f} poin pada skor Pemeliharaan",
                    "Tinjau dan selesaikan isu-isu yang terbuka dari pengguna."
                ))
                
        cc_count_high = sum(1 for issue in maint_issues if issue.get("issue_type") == "high_cognitive_complexity")
        cc_count_crit = sum(1 for issue in maint_issues if issue.get("issue_type") == "critical_cognitive_complexity")
        if cc_count_high > 0:
            deductions.append((
                "Pemeliharaan (Maint)",
                f"{cc_count_high} fungsi memiliki kompleksitas kognitif tinggi",
                f"-{cc_count_high * 0.4:.1f} poin pada skor Pemeliharaan",
                "Sederhanakan percabangan logika (if/else) dalam fungsi."
            ))
        if cc_count_crit > 0:
            deductions.append((
                "Pemeliharaan (Maint)",
                f"{cc_count_crit} fungsi memiliki kompleksitas kognitif kritis",
                f"-{cc_count_crit * 1.0:.1f} poin pada skor Pemeliharaan",
                "Pecah fungsi yang terlalu besar menjadi beberapa fungsi kecil."
            ))
            
        dup_count = sum(1 for issue in maint_issues if issue.get("issue_type") == "code_duplication")
        if dup_count > 0:
            deductions.append((
                "Pemeliharaan (Maint)",
                f"{dup_count} blok duplikasi kode signifikan terdeteksi",
                f"-{dup_count * 0.5:.1f} poin pada skor Pemeliharaan",
                "Refaktorkan kode duplikat ke dalam fungsi utilitas bersama."
            ))

        # 4. Documentation Deductions
        if not repo_dict.get("license_name"):
            deductions.append((
                "Dokumentasi (Doc)",
                "Tidak mendeteksi berkas LICENSE",
                "-10.0 poin pada skor Dokumentasi",
                "Tambahkan file LICENSE standar open-source (misal: MIT/Apache)."
            ))
            
        doc_score = repo_dict.get("documentation_score", 100.0)
        if doc_score < 100.0:
            lost = 100.0 - doc_score
            deductions.append((
                "Dokumentasi (Doc)",
                "Skor Dokumentasi di bawah nilai maksimal",
                f"Kurang {lost:.1f} poin pada skor Dokumentasi",
                "Lengkapi README.md, panduan instalasi, dan docstring MCP tools."
            ))

        # Insert to Treeview
        for row in deductions:
            self.deduct_tree.insert("", "end", values=row)

        # Cache this for report exporting
        self.current_deductions = deductions
            
        # Switch to Deduction tab if there are penalties/score reduction (CQS < 99.0)
        if cqs < 99.0:
            self.notebook.select(2)
        elif repo_dict.get("security_issues"):
            self.notebook.select(0)
        elif repo_dict.get("maintainability_issues"):
            self.notebook.select(1)
        else:
            self.notebook.select(0)
            
        messagebox.showinfo("Sukses", f"Pengujian selesai!\nComposite Score: {cqs:.1f} ({q_label})")

    def on_error(self, err_msg):
        self.progress.stop()
        self.progress.pack_forget()
        self.is_running = False
        self.btn_analyze.configure(state="normal")
        self.url_entry.configure(state="normal")
        self.force_check.configure(state="normal")
        
        messagebox.showerror("Pengujian Gagal", err_msg)

    def export_report(self):
        if not self.current_repo_data:
            messagebox.showerror("Error", "Belum ada data pengujian yang dapat diekspor!")
            return
            
        repo = self.current_repo_data
        default_filename = f"Laporan_Evaluasi_{repo.get('owner')}_{repo.get('repo_name')}.md"
        filepath = filedialog.asksaveasfilename(
            defaultextension=".md",
            filetypes=[("Markdown files", "*.md"), ("All files", "*.*")],
            initialfile=default_filename,
            title="Simpan Laporan Pengujian"
        )
        
        if not filepath:
            return
            
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"# Laporan Pengujian Kualitas Repositori MCP\n\n")
                f.write(f"Laporan ini dibuat otomatis menggunakan aplikasi pengujian MCP Quality Evaluator pada tanggal **{datetime.now().strftime('%d-%m-%Y %H:%M:%S')}**.\n\n")
                
                f.write(f"## 1. Informasi Umum Repositori\n\n")
                f.write(f"| Parameter | Nilai |\n")
                f.write(f"| --- | --- |\n")
                f.write(f"| **Nama Repositori** | {repo.get('owner')}/{repo.get('repo_name')} |\n")
                f.write(f"| **Link GitHub** | [{repo.get('github_url')}]({repo.get('github_url')}) |\n")
                f.write(f"| **Bahasa Utama** | {repo.get('primary_language') or '-'} |\n")
                f.write(f"| **Jumlah Bintang (Stars)** | {repo.get('stars_count', 0)} |\n")
                f.write(f"| **Jumlah Forks** | {repo.get('forks_count', 0)} |\n")
                f.write(f"| **Jumlah Kontributor** | {repo.get('contributor_count', 0)} |\n")
                f.write(f"| **Integrasi CI/CD** | {'Ya' if repo.get('has_ci') else 'Tidak'} |\n")
                f.write(f"| **Lisensi** | {repo.get('license_name') or '-'} |\n\n")
                
                f.write(f"## 2. Hasil Evaluasi Kualitas\n\n")
                f.write(f"Berdasarkan analisis dimensi keamanan, pemeliharaan kode, dan dokumentasi, diperoleh skor composite sebagai berikut:\n\n")
                f.write(f"- **Composite Quality Score (CQS):** `{repo.get('composite_score', 0.0):.1f} / 100.0`\n")
                f.write(f"- **Label Kualitas:** **`{repo.get('quality_label', 'Critical')}`**\n\n")
                
                f.write(f"### Rincian Nilai per Dimensi\n\n")
                f.write(f"| Dimensi Evaluasi | Nilai (0 - 100) |\n")
                f.write(f"| --- | --- |\n")
                f.write(f"| **Security Score** | {repo.get('security_score', 0.0):.1f} |\n")
                f.write(f"| **Maintainability Score** | {repo.get('maintainability_score', 0.0):.1f} |\n")
                f.write(f"| **Documentation Score** | {repo.get('documentation_score', 0.0):.1f} |\n\n")
                
                f.write(f"### Rincian Penurunan Skor & Ancaman Kualitas\n\n")
                deducts = getattr(self, "current_deductions", [])
                if not deducts:
                    f.write(f"*Tidak terdeteksi adanya faktor penurunan skor (skor maksimal).* \n\n")
                else:
                    f.write(f"| Dimensi | Penyebab Penurunan | Dampak | Saran Perbaikan |\n")
                    f.write(f"| --- | --- | --- | --- |\n")
                    for dim, cause, impact, advice in deducts:
                        f.write(f"| {dim} | {cause} | **{impact}** | {advice} |\n")
                    f.write(f"\n")
                
                f.write(f"## 3. Daftar Temuan Masalah (Issues)\n\n")
                
                # Security Issues Section
                f.write(f"### 3.1. Masalah Keamanan (Security Issues)\n\n")
                sec_issues = repo.get("security_issues", [])
                if not sec_issues:
                    f.write(f"*Tidak ditemukan masalah keamanan.*\n\n")
                else:
                    f.write(f"| No | Severity | Tipe Isu | File | Baris | Deskripsi |\n")
                    f.write(f"| --- | --- | --- | --- | --- | --- |\n")
                    for i, issue in enumerate(sec_issues, 1):
                        line_val = issue.get("line_number") if issue.get("line_number") is not None else "-"
                        f.write(f"| {i} | `{issue.get('severity')}` | {issue.get('issue_type')} | `{issue.get('file_path') or '-'}` | {line_val} | {issue.get('description')} |\n")
                    f.write(f"\n")
                
                # Maintainability Issues Section
                f.write(f"### 3.2. Masalah Pemeliharaan Kode (Maintainability Issues)\n\n")
                maint_issues = repo.get("maintainability_issues", [])
                if not maint_issues:
                    f.write(f"*Tidak ditemukan masalah pemeliharaan kode.*\n\n")
                else:
                    f.write(f"| No | Tipe Isu | File | Fungsi | Nilai Aktual | Batas Toleransi |\n")
                    f.write(f"| --- | --- | --- | --- | --- | --- |\n")
                    for i, issue in enumerate(maint_issues, 1):
                        f.write(f"| {i} | {issue.get('issue_type')} | `{issue.get('file_path') or '-'}` | `{issue.get('function_name') or '-'}` | {issue.get('metric_value', 0.0):.1f} | {issue.get('threshold', 0.0):.1f} |\n")
                    f.write(f"\n")
                
                f.write(f"---\n*Laporan ini dihasilkan oleh Sistem Penilai Kualitas MCP (Skripsi).*")
                
            messagebox.showinfo("Sukses", "Laporan berhasil diekspor ke file Markdown!")
            
        except Exception as e:
            messagebox.showerror("Ekspor Gagal", f"Gagal mengekspor laporan:\n{str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = MCPQualityGUI(root)
    root.mainloop()
