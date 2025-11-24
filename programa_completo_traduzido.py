import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import sys
import os
import unicodedata

def obter_caminho_recurso(nome_arquivo):
    """Obtém o caminho correto do arquivo (executável ou desenvolvimento)"""
    if getattr(sys, 'frozen', False):
        caminho_base = sys._MEIPASS
    else:
        caminho_base = os.path.dirname(os.path.abspath(__file__))
    
    return os.path.join(caminho_base, nome_arquivo)

def normalizar_texto(texto):
    """Normaliza o texto removendo acentos e convertendo para minúsculas"""
    texto = str(texto).strip().lower()
    texto = unicodedata.normalize('NFD', texto)
    texto = ''.join(char for char in texto if unicodedata.category(char) != 'Mn')
    return texto

def encontrar_coluna(df, palavras_chave):
    """
    Encontra uma coluna no DataFrame baseada em palavras-chave
    Retorna o nome original da coluna
    """
    if isinstance(palavras_chave, str):
        palavras_chave = [palavras_chave]
    
    palavras_normalizadas = [normalizar_texto(p) for p in palavras_chave]
    
    for col in df.columns:
        col_normalizada = normalizar_texto(col)
        for palavra in palavras_normalizadas:
            if palavra in col_normalizada:
                return col
    
    return None

class LabelManagementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Gestão de Rótulos - BOMIX")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)
        self.root.configure(bg='white')

        # ===== CABEÇALHO FIXO =====
        self.create_professional_header()

        # ===== CANVAS COM SCROLLBAR =====
        self.create_scrollable_area()

        self.solicitacao_path = None
        self.carteira_path = None
        self.df_solicitacao = None
        self.carteira_df = None
        self.coluna_codigo_solicitacao = None
        self.coluna_codigo_carteira = None
        self.colunas_checkboxes = {}
        self.codigos_nao_encontrados_solicitacao = []
        self.codigos_nao_encontrados_carteira = []

    def create_professional_header(self):
        """Cria cabeçalho profissional compacto (FIXO)"""
        header_frame = tk.Frame(self.root, bg='white', relief='solid', bd=1, height=70)
        header_frame.pack(fill='x', padx=0, pady=0)
        header_frame.pack_propagate(False)

        main_container = tk.Frame(header_frame, bg='white')
        main_container.pack(fill='both', expand=True, padx=15, pady=8)

        bomix_label = tk.Label(main_container, text="Bomix", font=('Arial', 18, 'bold'), 
                              fg='#001a4d', bg='white')
        bomix_label.pack(side='left', padx=10)

        separator_v = tk.Frame(main_container, bg='#e0e0e0', width=2)
        separator_v.pack(side='left', fill='y', padx=10)

        text_frame = tk.Frame(main_container, bg='white')
        text_frame.pack(side='left', fill='both', expand=True, padx=10)

        title = tk.Label(text_frame, text="GESTÃO DE RÓTULOS", font=('Arial', 14, 'bold'), 
                        fg='#001a4d', bg='white')
        title.pack(anchor='w', pady=0)

        subtitle = tk.Label(text_frame, text="Automação de planilhas por Gerência e Vendedor", 
                           font=('Arial', 9), fg='#666', bg='white')
        subtitle.pack(anchor='w', pady=0)

        separator_h = tk.Frame(self.root, bg='#001a4d', height=2)
        separator_h.pack(fill='x', padx=0, pady=0)

    def create_scrollable_area(self):
        """Cria a área com scrollbar"""
        container_frame = tk.Frame(self.root, bg='white')
        container_frame.pack(fill='both', expand=True, padx=0, pady=0)

        self.main_canvas = tk.Canvas(container_frame, bg='white', highlightthickness=0)
        
        scrollbar = tk.Scrollbar(container_frame, orient="vertical", command=self.main_canvas.yview)
        
        self.scrollable_frame = tk.Frame(self.main_canvas, bg='white')
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
        )
        
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        
        self.main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.main_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.main_canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.main_canvas.bind_all("<Button-5>", self._on_mousewheel)
        
        # ===== SEÇÃO 1: CARREGAR ARQUIVOS =====
        self.create_section_1()

        # ===== SEÇÃO 2: INFO VENDEDORES =====
        self.create_section_info()

        # ===== SEÇÃO 3: SELECIONAR COLUNAS PARA INCLUIR =====
        self.create_section_select_columns()

        # ===== SEÇÃO 3: COLUNAS PARA PREENCHER =====
        self.create_section_3()
        
        # ===== SEÇÃO 5: CÓDIGOS NÃO ENCONTRADOS =====
        self.create_section_codigos_nao_encontrados()

        # ===== SEÇÃO 6: BOTÕES DE AÇÃO =====
        self.create_section_2()

    def _on_mousewheel(self, event):
        """Trata o scroll do mouse wheel"""
        if event.num == 5 or event.delta < 0:
            self.main_canvas.yview_scroll(1, "units")
        elif event.num == 4 or event.delta > 0:
            self.main_canvas.yview_scroll(-1, "units")

    def create_section_1(self):
        """Seção 1: Carregar Arquivos"""
        section1 = tk.LabelFrame(self.scrollable_frame, text="[1. CARREGAR ARQUIVOS]", font=('Arial', 11, 'bold'), 
                                 fg='#001a4d', bg='white')
        section1.pack(padx=15, pady=8, fill='x')
        section1.configure(bg='white')

        frame1 = tk.Frame(section1, bg='white')
        frame1.pack(fill="x", pady=6, padx=10)
        tk.Label(frame1, text="📁 Solicitação de Rótulos:", font=('Arial', 10), width=25, anchor='w', 
                bg='white').pack(side="left")
        tk.Button(frame1, text="Carregar", command=self.load_solicitacao, bg='#007bff', fg='white', 
                 width=15, padx=5, relief='raised').pack(side="left", padx=5)
        self.solicitacao_label = tk.Label(frame1, text="❌ Não carregado", fg='red', font=('Arial', 9, 'bold'), 
                                         bg='white')
        self.solicitacao_label.pack(side="left", padx=10)

        frame2 = tk.Frame(section1, bg='white')
        frame2.pack(fill="x", pady=6, padx=10)
        tk.Label(frame2, text="📁 Carteira Bomix:", font=('Arial', 10), width=25, anchor='w', 
                bg='white').pack(side="left")
        tk.Button(frame2, text="Carregar", command=self.load_carteira, bg='#007bff', fg='white', 
                 width=15, padx=5, relief='raised').pack(side="left", padx=5)
        self.carteira_label = tk.Label(frame2, text="❌ Não carregado", fg='red', font=('Arial', 9, 'bold'), 
                                      bg='white')
        self.carteira_label.pack(side="left", padx=10)

    def create_section_info(self):
        """Seção 2: Informações de Vendedores"""
        section_cols = tk.LabelFrame(self.scrollable_frame, text="[2. VENDEDORES ENCONTRADOS NO ARQUIVO SOLICITAÇÃO DE RÓTULOS]", font=('Arial', 11, 'bold'), 
                                     fg='#001a4d', bg='white')
        section_cols.pack(padx=15, pady=8, fill='x')
        section_cols.configure(bg='white')

        frame_info = tk.Frame(section_cols, bg='white')
        frame_info.pack(fill="both", expand=True, padx=10, pady=8)

        self.text_vendedores = tk.Text(frame_info, height=5, width=60, font=('Courier', 9), bg='#f9f9f9')
        self.text_vendedores.pack(fill="both", expand=True)
        self.text_vendedores.config(state='disabled')
        
        section_cols.pack(padx=15, pady=8, fill='both', expand=True)
        section_cols.configure(bg='white')

        canvas_frame = tk.Frame(section_cols, bg='white')
        canvas_frame.pack(fill="both", expand=True, padx=10, pady=8)

        canvas = tk.Canvas(canvas_frame, bg='#f9f9f9', height=120)
        scrollbar = tk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)

    def create_section_select_columns(self):
        """Seção 2.5: Selecionar Colunas para Incluir"""
        section_cols = tk.LabelFrame(self.scrollable_frame, text="[3.  SELECIONAR COLUNAS DO ARQUIVO SOLICITAÇÃO DE RÓTULOS PARA INCLUIR NO GESTÃO DE RÓTULOS]", 
                                     font=('Arial', 11, 'bold'), fg='#001a4d', bg='white')
        section_cols.pack(padx=15, pady=8, fill='both', expand=True)
        section_cols.configure(bg='white')

        canvas_frame = tk.Frame(section_cols, bg='white')
        canvas_frame.pack(fill="both", expand=True, padx=10, pady=8)

        canvas = tk.Canvas(canvas_frame, bg='#f9f9f9', height=120)
        scrollbar = tk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        
        self.checkbox_frame = tk.Frame(canvas, bg='#f9f9f9')
        
        self.checkbox_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.checkbox_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        button_frame = tk.Frame(section_cols, bg='white')
        button_frame.pack(fill="x", padx=10, pady=5)

        tk.Button(button_frame, text="✅ Selecionar Todas", command=self.selecionar_todas_colunas, 
                 bg='#007bff', fg='white', font=('Arial', 9), padx=10, pady=3).pack(side="left", padx=5)
        
        tk.Button(button_frame, text="❌ Desmarcar Todas", command=self.desmarcar_todas_colunas, 
                 bg='#dc3545', fg='white', font=('Arial', 9), padx=10, pady=3).pack(side="left", padx=5)

    def popular_colunas_checkbox(self):
        """Popula os checkboxes com as colunas da Solicitação"""
        for widget in self.checkbox_frame.winfo_children():
            widget.destroy()
        
        self.colunas_checkboxes = {}
        
        if self.df_solicitacao is None:
            return
        
        for idx, col in enumerate(self.df_solicitacao.columns):
            var = tk.BooleanVar(value=True)
            cb = tk.Checkbutton(self.checkbox_frame, text=col, variable=var, 
                               font=('Arial', 9), bg='#f9f9f9', anchor='w')
            cb.grid(row=idx//3, column=idx%3, sticky='w', padx=10, pady=2)
            
            self.colunas_checkboxes[col] = var

    def selecionar_todas_colunas(self):
        """Seleciona todas as colunas"""
        for var in self.colunas_checkboxes.values():
            var.set(True)

    def desmarcar_todas_colunas(self):
        """Desmarca todas as colunas"""
        for var in self.colunas_checkboxes.values():
            var.set(False)

    def exibir_codigos_nao_encontrados(self):
        """Exibe os códigos não encontrados em ambas as abas"""
        # ABA 1: Solicitação → Carteira
        self.text_codigos_solicitacao.config(state='normal')
        self.text_codigos_solicitacao.delete('1.0', tk.END)
        
        if not self.codigos_nao_encontrados_solicitacao:
            self.text_codigos_solicitacao.insert(tk.END, "✅ TODOS OS CÓDIGOS DA SOLICITAÇÃO FORAM ENCONTRADOS NA CARTEIRA BOMIX!\n", 'success')
        else:
            self.text_codigos_solicitacao.insert(tk.END, f"❌ {len(self.codigos_nao_encontrados_solicitacao)} CÓDIGO(S) DA SOLICITAÇÃO NÃO ENCONTRADO(S) NA CARTEIRA:\n", 'error')
            self.text_codigos_solicitacao.insert(tk.END, "="*80 + "\n", 'error')
            
            for i, codigo in enumerate(sorted(self.codigos_nao_encontrados_solicitacao), 1):
                self.text_codigos_solicitacao.insert(tk.END, f"{i:3}. {codigo}\n", 'error')
        
        self.text_codigos_solicitacao.tag_config('success', foreground='green', font=('Courier', 9, 'bold'))
        self.text_codigos_solicitacao.tag_config('error', foreground='#d32f2f', font=('Courier', 9))
        self.text_codigos_solicitacao.config(state='disabled')

        # ABA 2: Carteira → Solicitação
        self.text_codigos_carteira.config(state='normal')
        self.text_codigos_carteira.delete('1.0', tk.END)
        
        if not self.codigos_nao_encontrados_carteira:
            self.text_codigos_carteira.insert(tk.END, "✅ TODOS OS CÓDIGOS DA CARTEIRA FORAM ENCONTRADOS NA SOLICITAÇÃO!\n", 'success')
        else:
            self.text_codigos_carteira.insert(tk.END, f"❌ {len(self.codigos_nao_encontrados_carteira)} CÓDIGO(S) DA CARTEIRA NÃO ENCONTRADO(S) NA SOLICITAÇÃO:\n", 'warning')
            self.text_codigos_carteira.insert(tk.END, "="*80 + "\n", 'warning')
            
            for i, codigo in enumerate(sorted(self.codigos_nao_encontrados_carteira), 1):
                self.text_codigos_carteira.insert(tk.END, f"{i:3}. {codigo}\n", 'warning')
        
        self.text_codigos_carteira.tag_config('success', foreground='green', font=('Courier', 9, 'bold'))
        self.text_codigos_carteira.tag_config('warning', foreground='#f57f17', font=('Courier', 9))
        self.text_codigos_carteira.config(state='disabled')

    def create_section_codigos_nao_encontrados(self):
        """Seção 2.7: Códigos de Rótulos Não Encontrados"""
        section_codigos = tk.LabelFrame(self.scrollable_frame, text="❌ CÓDIGOS NÃO ENCONTRADOS NOS ARQUIVOS IMPORTADOS]", 
                                        font=('Arial', 11, 'bold'), fg='#d32f2f', bg='#ffebee')
        section_codigos.pack(padx=15, pady=8, fill='both', expand=True)
        section_codigos.configure(bg='#ffebee')

        # ===== NOTEBOOK COM ABAS =====
        notebook = ttk.Notebook(section_codigos)
        notebook.pack(fill='both', expand=True, padx=10, pady=8)

        # Aba 1: Códigos da Solicitação não encontrados na Carteira
        frame_sol = tk.Frame(notebook, bg='#ffcdd2')
        notebook.add(frame_sol, text="📋 Solicitação → Carteira")

        self.text_codigos_solicitacao = tk.Text(frame_sol, height=6, width=80, font=('Courier', 9), bg='#ffcdd2')
        self.text_codigos_solicitacao.pack(fill="both", expand=True, padx=5, pady=5)
        self.text_codigos_solicitacao.config(state='disabled')

        scrollbar_sol = tk.Scrollbar(frame_sol, command=self.text_codigos_solicitacao.yview)
        scrollbar_sol.pack(side="right", fill="y")
        self.text_codigos_solicitacao.config(yscrollcommand=scrollbar_sol.set)

        # Aba 2: Códigos da Carteira não encontrados na Solicitação
        frame_cart = tk.Frame(notebook, bg='#c8e6c9')
        notebook.add(frame_cart, text="📦 Carteira → Solicitação")

        self.text_codigos_carteira = tk.Text(frame_cart, height=6, width=80, font=('Courier', 9), bg='#c8e6c9')
        self.text_codigos_carteira.pack(fill="both", expand=True, padx=5, pady=5)
        self.text_codigos_carteira.config(state='disabled')

        scrollbar_cart = tk.Scrollbar(frame_cart, command=self.text_codigos_carteira.yview)
        scrollbar_cart.pack(side="right", fill="y")
        self.text_codigos_carteira.config(yscrollcommand=scrollbar_cart.set)
        
    def create_section_3(self):
        """Seção 3: Colunas para preencher"""
        section3 = tk.LabelFrame(self.scrollable_frame, text="[4. SELECIONAR COLUNAS PARA PREENCHER AUTOMATICAMENTE O ARQUIVO GESTÃO DE RÓTULOS]", 
                                font=('Arial', 11, 'bold'), fg='#001a4d', bg='white')
        section3.pack(padx=15, pady=8, fill='x')
        section3.configure(bg='white')

        columns_info = [
            ("OP:", "op_col"),
            ("Qtd Faturada:", "qtd_col"),
            ("Data Rami:", "data_col"),
            ("Observação:", "obs_col")
        ]

        for col_label, col_attr in columns_info:
            frame = tk.Frame(section3, bg='white')
            frame.pack(fill="x", pady=3, padx=10)
            tk.Label(frame, text=col_label, font=('Arial', 10), width=15, anchor='w', 
                    bg='white').pack(side="left")
            var = tk.StringVar()
            cb = ttk.Combobox(frame, textvariable=var, state='readonly', width=40)
            cb.pack(side="left", fill="x", expand=True, padx=5)
            setattr(self, col_attr, var)
            setattr(self, f"{col_attr}_combo", cb)

    def create_section_2(self):
        """Seção 4: Botões de Ação"""
        section2 = tk.Frame(self.scrollable_frame, bg='white')
        section2.pack(padx=15, pady=10, fill='x')

        self.run_button = tk.Button(section2, text="GERAR GESTÃO DE RÓTULOS", command=self.process_files, 
                                   state='disabled', bg='#007bff', fg='white', font=('Arial', 12, 'bold'), 
                                   padx=10, pady=6, relief='raised', bd=2)
        self.run_button.pack(side="left", padx=10, fill='x')

        close_button = tk.Button(section2, text="FECHAR", command=self.root.quit, 
                                bg='#dc3545', fg='white', font=('Arial', 12, 'bold'), 
                                padx=10, pady=6, relief='raised', bd=2)
        close_button.pack(side="left", padx=10, fill='x')

    def limpar_vendedor(self, vendedor):
        if pd.isna(vendedor):
            return ''
        vendedor_str = str(vendedor).strip()
        if not vendedor_str or vendedor_str.lower() == 'nan':
            return ''
        return vendedor_str.title()

    def atualizar_lista_vendedores(self):
        if self.df_solicitacao is None:
            return
        
        vendedor_col = self.df_solicitacao.iloc[:, 3].apply(self.limpar_vendedor)
        vendedor_col_validos = vendedor_col[vendedor_col.str.strip() != '']
        vendedores = sorted(vendedor_col_validos.unique())
        
        self.text_vendedores.config(state='normal')
        self.text_vendedores.delete('1.0', tk.END)
        
        self.text_vendedores.insert(tk.END, "VENDEDORES: ")
        
        if len(vendedores) == 0:
            self.text_vendedores.insert(tk.END, "⚠️  Nenhum vendedor válido!")
        else:
            for i, vendedor in enumerate(vendedores, 1):
                count = (vendedor_col == vendedor).sum()
                if i > 1:
                    self.text_vendedores.insert(tk.END, " | ")
                self.text_vendedores.insert(tk.END, f"{vendedor} ({count})")
        
        self.text_vendedores.config(state='disabled')

    def load_solicitacao(self):
        path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls")])
        if not path:
            return

        try:
            xls = pd.ExcelFile(path)
            sheet_names = xls.sheet_names
            
            solicitacao_sheet = None
            for sheet in sheet_names:
                if 'solicitação' in sheet.lower() or 'solicitacao' in sheet.lower():
                    solicitacao_sheet = sheet
                    break
            
            if not solicitacao_sheet:
                messagebox.showerror("❌ Erro", "Planilha 'Solicitação de rótulos' não encontrada!")
                return
            
            self.df_solicitacao = pd.read_excel(path, sheet_name=solicitacao_sheet)
            self.df_solicitacao.iloc[:, 3] = self.df_solicitacao.iloc[:, 3].apply(self.limpar_vendedor)
            
            self.coluna_codigo_solicitacao = encontrar_coluna(self.df_solicitacao, ['código', 'codigo', 'rotulo', 'rótulo'])
            
            if not self.coluna_codigo_solicitacao:
                messagebox.showerror("❌ Erro", "Coluna 'Código do Rótulo' não encontrada!")
                self.df_solicitacao = None
                return
            
            self.solicitacao_path = path
            self.solicitacao_label.config(text=f"✅ {solicitacao_sheet}", fg='green')
            
            self.atualizar_lista_vendedores()
            self.popular_colunas_checkbox()
            self.check_both_loaded()
            messagebox.showinfo("✅ Sucesso", "Arquivo carregado com sucesso!")
            
        except Exception as e:
            messagebox.showerror("❌ Erro", f"Falha ao ler arquivo:\n{str(e)}")

    def load_carteira(self):
        path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls")])
        if not path:
            return

        try:
            xls = pd.ExcelFile(path)
            sheet_names = xls.sheet_names
            
            carteira_sheet = None
            for sheet in sheet_names:
                if 'carteira' in sheet.lower() and 'bomix' in sheet.lower():
                    carteira_sheet = sheet
                    break
            
            if not carteira_sheet:
                messagebox.showerror("❌ Erro", "Planilha 'Carteira Bomix' não encontrada!")
                return
            
            self.carteira_df = pd.read_excel(path, sheet_name=carteira_sheet)
            
            coluna_item = encontrar_coluna(self.carteira_df, ['item'])
            
            if coluna_item:
                self.carteira_df = self.separar_coluna_item(self.carteira_df, coluna_item)
            else:
                messagebox.showwarning("⚠️ Aviso", "Coluna 'Item' não encontrada! Tentando usar coluna G...")
                if len(self.carteira_df.columns) > 6:
                    self.carteira_df = self.separar_coluna_g(self.carteira_df)
            
            self.coluna_codigo_carteira = encontrar_coluna(self.carteira_df, ['código', 'codigo', 'rotulo', 'rótulo'])
            
            self.carteira_path = path
            self.carteira_label.config(text=f"✅ {carteira_sheet}", fg='green')
            
            cols = self.carteira_df.columns.tolist()
            for combo_name in ['op_col_combo', 'qtd_col_combo', 'data_col_combo', 'obs_col_combo']:
                getattr(self, combo_name)['values'] = cols
            
            self.check_both_loaded()
            messagebox.showinfo("✅ Sucesso", "Arquivo carregado com sucesso!")
            
        except Exception as e:
            messagebox.showerror("❌ Erro", f"Falha ao ler arquivo:\n{str(e)}")

    def separar_coluna_item(self, df, coluna_item):
        """Separa a coluna Item em código e descrição"""
        def extrair_codigo(valor):
            if pd.isna(valor) or valor == '':
                return ''
            valor_str = str(valor).strip()
            if ' ' not in valor_str:
                return valor_str
            return valor_str.split(' ', 1)[0]
        
        def extrair_descricao(valor):
            if pd.isna(valor) or valor == '':
                return ''
            valor_str = str(valor).strip()
            if ' ' not in valor_str:
                return ''
            return valor_str.split(' ', 1)[1]
        
        codigo_rotulo = df[coluna_item].apply(extrair_codigo)
        descricao_rotulo = df[coluna_item].apply(extrair_descricao)
        
        posicao_coluna_item = list(df.columns).index(coluna_item)
        
        df.insert(posicao_coluna_item + 1, 'Código do Rótulo', codigo_rotulo)
        df.insert(posicao_coluna_item + 2, 'Descrição do Rótulo', descricao_rotulo)
        
        return df

    def separar_coluna_g(self, df):
        """Separa a coluna G em código e descrição (fallback)"""
        if len(df.columns) > 6:
            coluna_g = df.columns[6]
            
            def extrair_codigo(valor):
                if pd.isna(valor) or valor == '':
                    return ''
                valor_str = str(valor).strip()
                if ' ' not in valor_str:
                    return valor_str
                return valor_str.split(' ', 1)[0]
            
            def extrair_descricao(valor):
                if pd.isna(valor) or valor == '':
                    return ''
                valor_str = str(valor).strip()
                if ' ' not in valor_str:
                    return ''
                return valor_str.split(' ', 1)[1]
            
            codigo_rotulo = df[coluna_g].apply(extrair_codigo)
            descricao_rotulo = df[coluna_g].apply(extrair_descricao)
            
            posicao_coluna_g = list(df.columns).index(coluna_g)
            
            df.insert(posicao_coluna_g + 1, 'Código do Rótulo', codigo_rotulo)
            df.insert(posicao_coluna_g + 2, 'Descrição do Rótulo', descricao_rotulo)
        
        return df

    def check_both_loaded(self):
        if self.df_solicitacao is not None and self.carteira_df is not None:
            self.run_button.config(state='normal')

    def process_files(self):
        if not all([self.op_col.get(), self.qtd_col.get(), self.data_col.get(), self.obs_col.get()]):
            messagebox.showerror("❌ Erro", "Selecione todas as colunas para preencher!")
            return

        try:
            output_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")],
                initialfile="Gestão_de_Rótulos.xlsx"
            )
            
            if not output_path:
                return

            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                self.criar_aba_rotulo_rami(writer)
                self.criar_abas_gestao_rotulos(writer)
                self.criar_abas_gestao_rotulos_por_gerencia(writer)
                self.adicionar_logo_excel(output_path)

            self.exibir_codigos_nao_encontrados()
            messagebox.showinfo("✅ Sucesso", f"Planilha gerada com sucesso!\n\n📁 {output_path}")
            
        except Exception as e:
            messagebox.showerror("❌ Erro", f"Erro ao processar:\n{str(e)}")

    def adicionar_logo_excel(self, output_path):
        try:
            from openpyxl import load_workbook
            from openpyxl.drawing.image import Image as XLImage
            
            logo_path = obter_caminho_recurso("Marca-Bomix-JPEG.jpg")
            
            wb = load_workbook(output_path)
            
            for sheet in wb.sheetnames:
                ws = wb[sheet]
                try:
                    img = XLImage(logo_path)
                    ws.add_image(img, 'A1')
                    ws.row_dimensions[1].height = 110
                except:
                    pass
            
            wb.save(output_path)
            
        except:
            pass

    def criar_aba_rotulo_rami(self, writer):
        df_rotulo_rami = self.carteira_df.copy()
        df_rotulo_rami.to_excel(writer, sheet_name="Rótulo Rami", index=False, header=True, startrow=0)

    def criar_abas_gestao_rotulos(self, writer):
        vendedor_col = self.df_solicitacao.iloc[:, 3]
        vendedor_col_validos = vendedor_col[vendedor_col.str.strip() != '']
        vendedores = sorted(vendedor_col_validos.unique())
        
        colunas_selecionadas = [col for col, var in self.colunas_checkboxes.items() if var.get()]
        
        if not colunas_selecionadas:
            messagebox.showwarning("⚠️ Aviso", "Nenhuma coluna selecionada! Usando todas as colunas.")
            colunas_selecionadas = list(self.df_solicitacao.columns)
        
        carteira_dict = {}
        codigos_carteira = set()
        
        for idx, row in self.carteira_df.iterrows():
            codigo = str(row[self.coluna_codigo_carteira]).strip().upper()
            if codigo and codigo != 'NAN':
                carteira_dict[codigo] = row
                codigos_carteira.add(codigo)
        
        col_op_carteira = self.op_col.get()
        col_qtd_carteira = self.qtd_col.get()
        col_data_carteira = self.data_col.get()
        col_obs_carteira = self.obs_col.get()
        
        self.codigos_nao_encontrados_solicitacao = []
        self.codigos_nao_encontrados_carteira = list(codigos_carteira)
        
        for vendedor in vendedores:
            vendedor_limpo = str(vendedor).strip()
            if not vendedor_limpo:
                continue
            
            mask = (vendedor_col == vendedor)
            df_vendedor = self.df_solicitacao[mask].copy()
            df_vendedor.reset_index(drop=True, inplace=True)
            
            df_vendedor = df_vendedor[colunas_selecionadas]
            
            col_op_sol = encontrar_coluna(df_vendedor, ['op'])
            col_qtd_sol = encontrar_coluna(df_vendedor, ['qtd', 'faturada'])
            col_data_rami_sol = encontrar_coluna(df_vendedor, ['rami'])
            col_obs_sol = encontrar_coluna(df_vendedor, ['observacao', 'observação'])
            
            for idx in range(len(df_vendedor)):
                idx_original = self.df_solicitacao[mask].index[idx]
                codigo_solicitacao = str(self.df_solicitacao.loc[idx_original, self.coluna_codigo_solicitacao]).strip().upper()
                
                if not codigo_solicitacao or codigo_solicitacao == 'NAN':
                    continue
                
                if codigo_solicitacao in carteira_dict:
                    row_carteira = carteira_dict[codigo_solicitacao]
                    
                    # Remover do set de não encontrados na carteira
                    if codigo_solicitacao in self.codigos_nao_encontrados_carteira:
                        self.codigos_nao_encontrados_carteira.remove(codigo_solicitacao)
                    
                    if col_op_sol and col_op_carteira in self.carteira_df.columns:
                        try:
                            valor_atual = df_vendedor.at[idx, col_op_sol]
                            if pd.isna(valor_atual) or str(valor_atual).strip() == '':
                                valor_novo = row_carteira[col_op_carteira]
                                df_vendedor.at[idx, col_op_sol] = valor_novo
                        except:
                            pass
                    
                    if col_qtd_sol and col_qtd_carteira in self.carteira_df.columns:
                        try:
                            valor_atual = df_vendedor.at[idx, col_qtd_sol]
                            if pd.isna(valor_atual) or str(valor_atual).strip() == '':
                                valor_novo = row_carteira[col_qtd_carteira]
                                df_vendedor.at[idx, col_qtd_sol] = valor_novo
                        except:
                            pass
                    
                    if col_data_rami_sol and col_data_carteira in self.carteira_df.columns:
                        try:
                            valor_atual = df_vendedor.at[idx, col_data_rami_sol]
                            if pd.isna(valor_atual) or str(valor_atual).strip() == '':
                                valor_novo = row_carteira[col_data_carteira]
                                df_vendedor.at[idx, col_data_rami_sol] = valor_novo
                        except:
                            pass
                    
                    if col_obs_sol and col_obs_carteira in self.carteira_df.columns:
                        try:
                            valor_atual = df_vendedor.at[idx, col_obs_sol]
                            if pd.isna(valor_atual) or str(valor_atual).strip() == '':
                                valor_novo = row_carteira[col_obs_carteira]
                                df_vendedor.at[idx, col_obs_sol] = valor_novo
                        except:
                            pass
                else:
                    if codigo_solicitacao not in self.codigos_nao_encontrados_solicitacao:
                        self.codigos_nao_encontrados_solicitacao.append(codigo_solicitacao)
            
            sheet_name = vendedor_limpo[:31]
            df_vendedor.to_excel(writer, sheet_name=sheet_name, index=False, header=True, startrow=0)

    def criar_abas_gestao_rotulos_por_gerencia(self, writer):
        """Cria abas na planilha Gestão de Rótulos agrupadas por Gerência"""
        # Encontrar a coluna de gerência
        gerencia_col = encontrar_coluna(self.df_solicitacao, ['gerencia', 'gerência'])
        
        if gerencia_col is None:
            messagebox.showwarning("⚠️ Aviso", "Coluna 'Gerência' não encontrada! Pulando criação de abas por gerência.")
            return
        
        gerencia_col_data = self.df_solicitacao[gerencia_col]
        # Converter para string e filtrar valores vazios
        gerencia_col_str = gerencia_col_data.astype(str).str.strip()
        gerencia_col_validos = gerencia_col_data[gerencia_col_str != '']
        # Obter valores únicos e converter para string, tratando valores NaN
        gerencias_unicos = gerencia_col_validos.unique()
        gerencias = []
        for g in gerencias_unicos:
            if pd.notna(g):
                g_str = str(g).strip()
                if g_str and g_str != 'nan':
                    gerencias.append(g_str)
        gerencias = sorted(gerencias)
        
        colunas_selecionadas = [col for col, var in self.colunas_checkboxes.items() if var.get()]
        
        if not colunas_selecionadas:
            messagebox.showwarning("⚠️ Aviso", "Nenhuma coluna selecionada! Usando todas as colunas.")
            colunas_selecionadas = list(self.df_solicitacao.columns)
        
        carteira_dict = {}
        codigos_carteira = set()
        
        for idx, row in self.carteira_df.iterrows():
            codigo = str(row[self.coluna_codigo_carteira]).strip().upper()
            if codigo and codigo != 'NAN':
                carteira_dict[codigo] = row
                codigos_carteira.add(codigo)
        
        col_op_carteira = self.op_col.get()
        col_qtd_carteira = self.qtd_col.get()
        col_data_carteira = self.data_col.get()
        col_obs_carteira = self.obs_col.get()
        
        for gerencia in gerencias:
            gerencia_limpo = str(gerencia).strip()
            if not gerencia_limpo:
                continue
            
            # Usar a versão já convertida para string para comparação consistente
            mask = (gerencia_col_str == gerencia_limpo)
            df_gerencia = self.df_solicitacao[mask].copy()
            df_gerencia.reset_index(drop=True, inplace=True)
            
            df_gerencia = df_gerencia[colunas_selecionadas]
            
            col_op_sol = encontrar_coluna(df_gerencia, ['op'])
            col_qtd_sol = encontrar_coluna(df_gerencia, ['qtd', 'faturada'])
            col_data_rami_sol = encontrar_coluna(df_gerencia, ['rami'])
            col_obs_sol = encontrar_coluna(df_gerencia, ['observacao', 'observação'])
            
            for idx in range(len(df_gerencia)):
                idx_original = self.df_solicitacao[mask].index[idx]
                codigo_solicitacao = str(self.df_solicitacao.loc[idx_original, self.coluna_codigo_solicitacao]).strip().upper()
                
                if not codigo_solicitacao or codigo_solicitacao == 'NAN':
                    continue
                
                if codigo_solicitacao in carteira_dict:
                    row_carteira = carteira_dict[codigo_solicitacao]
                    
                    if col_op_sol and col_op_carteira in self.carteira_df.columns:
                        try:
                            valor_atual = df_gerencia.at[idx, col_op_sol]
                            if pd.isna(valor_atual) or str(valor_atual).strip() == '':
                                valor_novo = row_carteira[col_op_carteira]
                                df_gerencia.at[idx, col_op_sol] = valor_novo
                        except:
                            pass
                    
                    if col_qtd_sol and col_qtd_carteira in self.carteira_df.columns:
                        try:
                            valor_atual = df_gerencia.at[idx, col_qtd_sol]
                            if pd.isna(valor_atual) or str(valor_atual).strip() == '':
                                valor_novo = row_carteira[col_qtd_carteira]
                                df_gerencia.at[idx, col_qtd_sol] = valor_novo
                        except:
                            pass
                    
                    if col_data_rami_sol and col_data_carteira in self.carteira_df.columns:
                        try:
                            valor_atual = df_gerencia.at[idx, col_data_rami_sol]
                            if pd.isna(valor_atual) or str(valor_atual).strip() == '':
                                valor_novo = row_carteira[col_data_carteira]
                                df_gerencia.at[idx, col_data_rami_sol] = valor_novo
                        except:
                            pass
                    
                    if col_obs_sol and col_obs_carteira in self.carteira_df.columns:
                        try:
                            valor_atual = df_gerencia.at[idx, col_obs_sol]
                            if pd.isna(valor_atual) or str(valor_atual).strip() == '':
                                valor_novo = row_carteira[col_obs_carteira]
                                df_gerencia.at[idx, col_obs_sol] = valor_novo
                        except:
                            pass
            
            sheet_name = f"Ger_{gerencia_limpo[:28]}"  # Limita a 31 caracteres (máximo do Excel)
            df_gerencia.to_excel(writer, sheet_name=sheet_name, index=False, header=True, startrow=0)

if __name__ == "__main__":
    root = tk.Tk()
    app = LabelManagementApp(root)
    root.mainloop()
