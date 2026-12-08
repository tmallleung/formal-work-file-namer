import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import re
import os
import datetime
import pyperclip
import json
import csv
import sys

PATTERN = re.compile(r"^(\d{8})_([^_]+)_(.*)_v(\d+)$")
CONFIG_FILE = "namer_config.json"

DEFAULT_CONFIG = {
    "last_dir": "",
    "project_list": [],
    "tag_list": ["送审计", "班子汇报", "内部校核"]
}


class FileNamerApp:
    def __init__(self, root, drop_file_path=None):
        self.root = root
        self.root.title("正式工作文件命名")
        self.root.geometry("640x520")
        self.root.resizable(True, True)

        self.config = self.load_config()

        self.dir_path = tk.StringVar(value=self.config.get("last_dir", ""))
        self.date_str = tk.StringVar(value=datetime.date.today().strftime("%Y%m%d"))
        self.project_code = tk.StringVar()
        self.content_desc = tk.StringVar()
        self.tag_selected = tk.StringVar(value="")
        self.result_name = tk.StringVar()
        self.mode = tk.StringVar(value="copy")
        self.add_stamp = tk.BooleanVar(value=False)

        self.target_file_path = None

        if drop_file_path and os.path.isfile(drop_file_path):
            self.target_file_path = drop_file_path
            self.dir_path.set(os.path.dirname(drop_file_path))

        self.project_cb = None
        self.tag_cb = None
        self.history_list = None
        self.hist_data = []

        self.build_ui()
        if self.target_file_path:
            messagebox.showinfo("已载入文件", "待重命名文件：\n" + self.target_file_path)

    def load_config(self):
        if not os.path.exists(CONFIG_FILE):
            return DEFAULT_CONFIG
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return DEFAULT_CONFIG

    def save_config(self):
        self.config["last_dir"] = self.dir_path.get()
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    def clean_text(self, text):
        text = text.strip()
        bad_chars = r'[ \/:*?"<>|@#￥%&（）()\[\]{}]'
        text = re.sub(bad_chars, "_", text)
        text = re.sub(r"_+", "_", text)
        return text

    def select_dir(self):
        path = filedialog.askdirectory()
        if path:
            self.dir_path.set(path)

    def pick_target_file(self):
        fp = filedialog.askopenfilename(initialdir=self.dir_path.get(), title="选择待重命名文件")
        if fp:
            self.target_file_path = fp
            self.dir_path.set(os.path.dirname(fp))
            messagebox.showinfo("载入文件", "待重命名文件：\n" + self.target_file_path)

    def build_ui(self):
        row = 0
        ttk.Label(self.root, text="目标文件夹：").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        ttk.Entry(self.root, textvariable=self.dir_path, width=36).grid(row=row, column=1, padx=8, pady=4)
        ttk.Button(self.root, text="选择目录", command=self.select_dir).grid(row=row, column=2, padx=4, pady=4)

        row += 1
        ttk.Label(self.root, text="日期 YYYYMMDD：").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        ttk.Entry(self.root, textvariable=self.date_str, width=16).grid(row=row, column=1, sticky="w", padx=8, pady=4)
        ttk.Button(self.root, text="今天", command=self.fill_today).grid(row=row, column=2, padx=4, pady=4)

        row += 1
        ttk.Label(self.root, text="项目代号：").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.project_cb = ttk.Combobox(self.root, textvariable=self.project_code, width=34)
        self.project_cb["values"] = self.config["project_list"]
        self.project_cb.grid(row=row, column=1, padx=8, pady=4)
        ttk.Button(self.root, text="管理项目", command=self.manage_project).grid(row=row, column=2, padx=4, pady=4)

        row += 1
        ttk.Label(self.root, text="内容说明：").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        ttk.Entry(self.root, textvariable=self.content_desc, width=34).grid(row=row, column=1, padx=8, pady=4)

        row += 1
        ttk.Label(self.root, text="分支标签：").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.tag_cb = ttk.Combobox(self.root, textvariable=self.tag_selected, width=34)
        self.tag_cb["values"] = self.config["tag_list"]
        self.tag_cb.grid(row=row, column=1, padx=8, pady=4)
        ttk.Button(self.root, text="管理标签", command=self.manage_tag).grid(row=row, column=2, padx=4, pady=4)

        row += 1
        ttk.Checkbutton(self.root, text="追加 -【盖章扫描件】", variable=self.add_stamp).grid(row=row, column=0, columnspan=3, padx=8, pady=4, sticky="w")

        row += 1
        ttk.Button(self.root, text="手动选择待改名文件", command=self.pick_target_file).grid(row=row, column=0, columnspan=3, padx=8, pady=4, sticky="w")

        row += 1
        ttk.Radiobutton(self.root, text="仅生成复制", variable=self.mode, value="copy").grid(row=row, column=0, padx=8, pady=4)
        ttk.Radiobutton(self.root, text="直接重命名载入文件", variable=self.mode, value="rename").grid(row=row, column=1, padx=8, pady=4)

        row += 1
        ttk.Button(self.root, text="扫描并生成名称", command=self.generate_name).grid(row=row, column=0, columnspan=3, pady=6)
        ttk.Button(self.root, text="生成作废名称", command=self.generate_deprecated).grid(row=row, column=0, columnspan=3, pady=2)

        row += 1
        ttk.Label(self.root, text="预览（主文件名）：").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        ttk.Entry(self.root, textvariable=self.result_name, width=48).grid(row=row, column=1, columnspan=2, padx=8, pady=4)

        row += 1
        ttk.Label(self.root, text="匹配历史列表：").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.history_list = tk.Listbox(self.root, width=70, height=8)
        self.history_list.grid(row=row, column=1, columnspan=2, padx=8, pady=4)

        row += 1
        ttk.Button(self.root, text="复制到剪贴板", command=self.copy_clip).grid(row=row, column=0, padx=4, pady=6)
        ttk.Button(self.root, text="执行重命名", command=self.do_rename).grid(row=row, column=1, padx=4, pady=6)
        ttk.Button(self.root, text="导出清单CSV", command=self.export_csv).grid(row=row, column=2, padx=4, pady=6)

    def fill_today(self):
        self.date_str.set(datetime.date.today().strftime("%Y%m%d"))

    def manage_project(self):
        popup = tk.Toplevel(self.root)
        popup.title("项目代号管理")
        lb = tk.Listbox(popup, width=40, height=10)
        lb.pack(padx=8, pady=8)
        for item in self.config["project_list"]:
            lb.insert(tk.END, item)

        def add():
            new = simpledialog.askstring("新增项目", "输入项目代号：")
            if new and new.strip() not in self.config["project_list"]:
                self.config["project_list"].append(new.strip())
                lb.insert(tk.END, new.strip())
                self.project_cb["values"] = self.config["project_list"]
                self.save_config()

        def delete():
            sel = lb.curselection()
            if sel:
                idx = sel[0]
                del self.config["project_list"][idx]
                lb.delete(idx)
                self.project_cb["values"] = self.config["project_list"]
                self.save_config()

        f = ttk.Frame(popup)
        f.pack(pady=4)
        ttk.Button(f, text="新增", command=add).pack(side="left", padx=4)
        ttk.Button(f, text="删除选中", command=delete).pack(side="left", padx=4)

    def manage_tag(self):
        popup = tk.Toplevel(self.root)
        popup.title("分支标签管理")
        lb = tk.Listbox(popup, width=40, height=10)
        lb.pack(padx=8, pady=8)
        for item in self.config["tag_list"]:
            lb.insert(tk.END, item)

        def add():
            new = simpledialog.askstring("新增标签", "输入标签文字：")
            if new and new.strip() not in self.config["tag_list"]:
                self.config["tag_list"].append(new.strip())
                lb.insert(tk.END, new.strip())
                self.tag_cb["values"] = self.config["tag_list"]
                self.save_config()

        def delete():
            sel = lb.curselection()
            if sel:
                idx = sel[0]
                del self.config["tag_list"][idx]
                lb.delete(idx)
                self.tag_cb["values"] = self.config["tag_list"]
                self.save_config()

        f = ttk.Frame(popup)
        f.pack(pady=4)
        ttk.Button(f, text="新增", command=add).pack(side="left", padx=4)
        ttk.Button(f, text="删除选中", command=delete).pack(side="left", padx=4)

    def build_content_part(self):
        parts = []
        raw_content = self.clean_text(self.content_desc.get())
        tag = self.clean_text(self.tag_selected.get())
        if raw_content:
            parts.append(raw_content)
        if tag:
            parts.append(tag)
        if self.add_stamp.get():
            parts.append("-【盖章扫描件】")
        return "_".join(parts)

    def get_next_version(self, target_project, target_content):
        folder = self.dir_path.get()
        if not os.path.isdir(folder):
            return 1, []
        max_v = 0
        matched_files = []
        for fname in os.listdir(folder):
            m = PATTERN.match(fname)
            if not m:
                continue
            _, proj, cont, v_str = m.groups()
            if proj == target_project and cont == target_content:
                v = int(v_str)
                matched_files.append((fname, v))
                if v > max_v:
                    max_v = v
        return max_v + 1, matched_files

    def generate_name(self):
        d = self.date_str.get().strip()
        proj = self.clean_text(self.project_code.get())
        content_full = self.build_content_part()

        if not (d and proj and content_full):
            messagebox.showwarning("提示", "日期、项目代号、内容说明不能为空")
            return
        if not re.fullmatch(r"\d{8}", d):
            messagebox.showerror("错误", "日期格式必须是 8 位数字 YYYYMMDD")
            return

        next_v, matched = self.get_next_version(proj, content_full)
        self.hist_data = matched
        self.history_list.delete(0, tk.END)
        for fn, v in matched:
            self.history_list.insert(tk.END, fn)
        if matched:
            self.history_list.insert(tk.END, "---- 当前最大版本：v" + str(max(v for _, v in matched)) + " ----")

        candidate = d + "_" + proj + "_" + content_full + "_v" + str(next_v)
        folder = self.dir_path.get()
        if os.path.isdir(folder) and candidate in os.listdir(folder):
            messagebox.showwarning("冲突预警", "当前目录已经存在同名文件！")
        self.result_name.set(candidate)

    def generate_deprecated(self):
        base = self.result_name.get().strip()
        if not base:
            messagebox.showwarning("提示", "请先正常生成名称")
            return
        self.result_name.set(base + "_作废")

    def copy_clip(self):
        txt = self.result_name.get()
        if not txt:
            messagebox.showwarning("提示", "请先生成文件名")
            return
        pyperclip.copy(txt)
        messagebox.showinfo("成功", "已复制到剪贴板")

    def do_rename(self):
        if not self.target_file_path or not os.path.isfile(self.target_file_path):
            messagebox.showerror("错误", "没有载入待重命名文件！可拖文件到exe图标，或手动选择文件")
            return
        new_base = self.result_name.get().strip()
        if not new_base:
            messagebox.showwarning("提示", "先预览生成文件名")
            return
        ext = os.path.splitext(self.target_file_path)[1]
        new_name = new_base + ext
        target_dir = os.path.dirname(self.target_file_path)
        new_full_path = os.path.join(target_dir, new_name)

        if os.path.exists(new_full_path):
            messagebox.showerror("冲突", "同名文件已经存在，禁止覆盖")
            return
        ok = messagebox.askyesno("确认重命名", "原文件：\n" + os.path.basename(self.target_file_path) + "\n新名称：\n" + new_name)
        if ok:
            try:
                os.rename(self.target_file_path, new_full_path)
                self.target_file_path = new_full_path
                messagebox.showinfo("完成", "重命名成功")
            except Exception as e:
                messagebox.showerror("失败", "重命名失败：" + str(e))

    def export_csv(self):
        folder = self.dir_path.get()
        if not os.path.isdir(folder):
            messagebox.showerror("错误", "先选择目录")
            return
        save_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV文件", "*.csv")])
        if not save_path:
            return
        rows = []
        for fname in os.listdir(folder):
            m = PATTERN.match(fname)
            if m:
                date, proj, cont, v = m.groups()
                rows.append({"文件名": fname, "日期": date, "项目代号": proj, "内容段": cont, "版本": v})
        with open(save_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["文件名", "日期", "项目代号", "内容段", "版本"])
            writer.writeheader()
            writer.writerows(rows)
        messagebox.showinfo("导出成功", "台账保存：" + save_path)

    def on_close(self):
        self.save_config()
        self.root.destroy()


def main():
    try:
        drop_fp = None
        if len(sys.argv) > 1:
            paths = sys.argv[1:]
            if len(paths) > 1:
                messagebox.showwarning("多文件提示", "只接收第一个文件，其余忽略")
            if os.path.isfile(paths[0]):
                drop_fp = paths[0]
        root = tk.Tk()
        app = FileNamerApp(root, drop_file_path=drop_fp)
        root.protocol("WM_DELETE_WINDOW", app.on_close)
        root.mainloop()
    except Exception:
        import traceback
        traceback.print_exc()
        input("\n程序异常，按回车关闭...")


if __name__ == "__main__":
    main()
