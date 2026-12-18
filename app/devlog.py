"""DevLog para sm64coopdx.

O exe NÃO tem mecânicas dentro dele. Tudo vem do repositório (site):
  data/mechanics.json -> descrição, limites e presets das variáveis
  data/manifest.json  -> lista de arquivos do mod a sincronizar
  mod/*.lua           -> o mod (mecânicas) copiado para a pasta mods do jogo
Edite esses arquivos no GitHub; o exe só baixa e usa.
"""
import json
import os
import re
import subprocess
import sys
import time
import tkinter as tk
import urllib.request
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

DEFAULT_BASE = "https://raw.githubusercontent.com/Rikcat012359/coopdx-devlog/main/"
APPDATA = os.environ.get("APPDATA", os.path.expanduser("~"))
GAME_DIR = os.path.join(APPDATA, "sm64coopdx")
SAV_DIR = os.path.join(GAME_DIR, "sav")
CACHE_DIR = os.path.join(APPDATA, "DevLog", "cache")
POLL_MS = 300

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))


def load_config():
    """devlog_config.json (opcional, ao lado do exe): {"base_url": "..."}"""
    try:
        with open(os.path.join(APP_DIR, "devlog_config.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


BASE_URL = load_config().get("base_url", DEFAULT_BASE)
if not BASE_URL.endswith("/"):
    BASE_URL += "/"


def fetch(rel_path):
    """Baixa do site; se falhar, usa a cópia em cache. Retorna (texto, origem)."""
    cache_path = os.path.join(CACHE_DIR, rel_path.replace("/", os.sep))
    try:
        req = urllib.request.Request(BASE_URL + rel_path + "?t=%d" % int(time.time()),
                                     headers={"User-Agent": "DevLog"})
        with urllib.request.urlopen(req, timeout=8) as r:
            text = r.read().decode("utf-8")
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return text, "site"
    except Exception:
        try:
            with open(cache_path, encoding="utf-8") as f:
                return f.read(), "cache"
        except OSError:
            return None, "erro"


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def get_key(text, key):
    pat = re.compile(r'^\s*"?%s"?\s*=\s*"?(.*?)"?\s*$' % re.escape(key), re.M)
    m = pat.search(text)
    return m.group(1) if m else None


def set_key(path, key, value):
    text = read_text(path) or ""
    lines = text.splitlines()
    pat = re.compile(r'^\s*"?%s"?\s*=' % re.escape(key))
    for i, ln in enumerate(lines):
        if pat.match(ln):
            lines[i] = "%s=%s" % (key, value)
            break
    else:
        lines.append("%s=%s" % (key, value))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, path)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DevLog - sm64coopdx")
        self.geometry("820x640")
        self.sav_path = None
        self.values = {}
        self.meta = {}
        self.presets = {}
        self.seq = int(time.time() * 1000)

        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Label(top, text=".sav:").pack(side="left")
        self.cb = ttk.Combobox(top, width=26, state="readonly")
        self.cb.pack(side="left", padx=4)
        self.cb.bind("<<ComboboxSelected>>", self.pick_sav)
        ttk.Button(top, text="Procurar", command=self.scan).pack(side="left")
        ttk.Button(top, text="Recarregar do site", command=self.load_site).pack(side="left", padx=4)
        ttk.Button(top, text="Sincronizar mod", command=self.sync_mod).pack(side="left")
        ttk.Button(top, text="Abrir jogo", command=self.launch).pack(side="left", padx=4)
        ttk.Button(top, text="Arquivo bruto", command=self.show_raw).pack(side="left")

        pr = ttk.Frame(self)
        pr.pack(fill="x", padx=8)
        ttk.Label(pr, text="Preset:").pack(side="left")
        self.pcb = ttk.Combobox(pr, width=26, state="readonly")
        self.pcb.pack(side="left", padx=4)
        ttk.Button(pr, text="Aplicar", command=self.apply_preset).pack(side="left")

        self.status = ttk.Label(self, text="Iniciando...")
        self.status.pack(fill="x", padx=8, pady=2)

        self.tree = ttk.Treeview(self, columns=("nome", "valor", "desc"), show="headings", height=14)
        for c, t, w in (("nome", "Variável", 150), ("valor", "Valor", 100), ("desc", "Descrição (duplo clique p/ alterar)", 430)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w)
        self.tree.pack(fill="both", expand=True, padx=8, pady=6)
        self.tree.bind("<Double-1>", self.edit)

        ttk.Label(self, text="Devlog (suas alterações):").pack(anchor="w", padx=8)
        self.log = tk.Text(self, height=8)
        self.log.pack(fill="x", padx=8, pady=4)
        ttk.Button(self, text="Salvar devlog em .txt", command=self.save_log).pack(pady=4)

        self.load_site()
        self.scan()
        self.after(POLL_MS, self.poll)

    # ---------- site ----------
    def load_site(self):
        text, src = fetch("data/mechanics.json")
        if text is None:
            self.status.config(text="Sem acesso ao site e sem cache. Usando só os dados do jogo.")
            return
        try:
            data = json.loads(text)
        except ValueError:
            messagebox.showerror("Erro", "data/mechanics.json do site está com JSON inválido.")
            return
        self.meta = data.get("variables", {})
        self.presets = data.get("presets", {})
        self.pcb["values"] = list(self.presets.keys())
        self.status.config(text="Mecânicas carregadas (%s): %d variáveis, %d presets" % (src, len(self.meta), len(self.presets)))
        self.tree.delete(*self.tree.get_children())

    def sync_mod(self):
        text, src = fetch("data/manifest.json")
        if text is None:
            messagebox.showerror("Erro", "Não consegui baixar o manifest.")
            return
        man = json.loads(text)
        dest = os.path.join(GAME_DIR, "mods", man.get("mod_name", "devlog-bridge"))
        os.makedirs(dest, exist_ok=True)
        done = []
        for name in man.get("files", []):
            body, s = fetch("mod/" + name)
            if body is None:
                messagebox.showerror("Erro", "Falhou ao baixar mod/" + name)
                return
            with open(os.path.join(dest, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(body)
            done.append(name)
        messagebox.showinfo("Sincronizado", "Copiado para:\n%s\n\n%s\n\nReinicie o jogo para valer." % (dest, ", ".join(done)))

    # ---------- arquivo .sav ----------
    def scan(self):
        files = []
        if os.path.isdir(SAV_DIR):
            files = [f for f in os.listdir(SAV_DIR) if f.lower().endswith(".sav")]
        self.cb["values"] = files
        for f in files:
            t = read_text(os.path.join(SAV_DIR, f)) or ""
            if get_key(t, "state") is not None:
                self.cb.set(f)
                self.pick_sav()
                return

    def pick_sav(self, _e=None):
        self.sav_path = os.path.join(SAV_DIR, self.cb.get())

    def show_raw(self):
        if not self.sav_path:
            return
        w = tk.Toplevel(self)
        w.title(self.sav_path)
        t = tk.Text(w, width=90, height=25)
        t.pack(fill="both", expand=True)
        t.insert("1.0", read_text(self.sav_path) or "(vazio)")

    def launch(self):
        exe = filedialog.askopenfilename(title="sm64coopdx.exe", filetypes=[("exe", "*.exe")])
        if exe:
            subprocess.Popen([exe], cwd=os.path.dirname(exe))

    # ---------- leitura ----------
    def poll(self):
        if not self.sav_path:
            self.scan()
        else:
            text = read_text(self.sav_path)
            state = get_key(text, "state") if text else None
            if state:
                self.values = dict(p.split("=", 1) for p in state.split(";") if "=" in p)
                self.refresh()
        self.after(POLL_MS, self.poll)

    def refresh(self):
        rows = {self.tree.set(i, "nome"): i for i in self.tree.get_children()}
        for name, val in self.values.items():
            if name in rows:
                self.tree.set(rows[name], "valor", val)
            else:
                desc = self.meta.get(name, {}).get("desc", "")
                self.tree.insert("", "end", values=(name, val, desc))

    # ---------- escrita ----------
    def queue_cmds(self, pairs):
        """pairs = [(nome, valor)]; empilha no campo 'cmd' sem sobrescrever pendentes."""
        if not self.sav_path:
            return
        text = read_text(self.sav_path) or ""
        pending = get_key(text, "cmd") or ""
        items = [pending] if pending else []
        for name, val in pairs:
            self.seq += 1
            items.append("%d|%s|%s" % (self.seq, name, val))
        set_key(self.sav_path, "cmd", "~".join(items))

    def note(self, line):
        line = "[%s] %s" % (datetime.now().strftime("%H:%M:%S"), line)
        self.log.insert("end", line + "\n")
        self.log.see("end")

    def edit(self, _e):
        sel = self.tree.selection()
        if not sel:
            return
        name = self.tree.set(sel[0], "nome")
        old = self.tree.set(sel[0], "valor")
        meta = self.meta.get(name, {})
        lim = ""
        if "min" in meta or "max" in meta:
            lim = "  [%s .. %s]" % (meta.get("min", "-"), meta.get("max", "-"))
        new = simpledialog.askstring("Alterar", "%s (atual: %s)%s\nNovo valor:" % (name, old, lim), parent=self)
        if new is None:
            return
        try:
            v = float(new)
        except ValueError:
            messagebox.showerror("Erro", "Use apenas números.")
            return
        if ("min" in meta and v < meta["min"]) or ("max" in meta and v > meta["max"]):
            messagebox.showerror("Erro", "Fora do limite definido no site.")
            return
        self.queue_cmds([(name, new)])
        self.note("%s: %s -> %s" % (name, old, new))

    def apply_preset(self):
        p = self.presets.get(self.pcb.get())
        if not p:
            return
        self.queue_cmds(list(p.items()))
        self.note("preset '%s': %s" % (self.pcb.get(), ", ".join("%s=%s" % kv for kv in p.items())))

    def save_log(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="devlog.txt")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.log.get("1.0", "end"))


if __name__ == "__main__":
    App().mainloop()
