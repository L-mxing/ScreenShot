import tkinter as tk
from collections.abc import Sequence
from datetime import datetime
from tkinter import ttk

from screenshot_tool import transform_pos


class ScreenshotApp:
    """
    截图工具的**界面层** —— 依赖 tkinter。
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("截图工具")
        self.root.geometry("340x588")
        self.root.resizable(False, False)

        # ---------- 状态变量 ----------
        self.var_x1 = tk.StringVar(value="")
        self.var_y1 = tk.StringVar(value="")
        self.var_x2 = tk.StringVar(value="")
        self.var_y2 = tk.StringVar(value="")

        # 坐标转换输出标签变量
        self.var_size = tk.StringVar(value="坐标转换：-- （请输入坐标）")

        # 状态栏变量
        self.var_status = tk.StringVar(value="就绪")
        self.var_topmost = tk.BooleanVar(value=False)  # 窗口顶置变量

        self._build_ui()

        # ---------- 坐标变化时实时刷新尺寸提示 ----------
        # 保存 (var, mode, cbname)，cbname 是 trace_remove 的唯一凭证。
        self._coord_traces = []
        for var in (self.var_x1, self.var_y1, self.var_x2, self.var_y2):
            cbname = var.trace_add("write", self._on_coord_changed)
            self._coord_traces.append((var, "write", cbname))

        # 初始化一次，让提示与变量初值一致。
        self._update_size()
        self._center()

    # ================= 界面构建 =================
    def _build_ui(self):
        """界面构建"""
        pad = dict(padx=5, pady=0)
        main_w = ttk.Frame(self.root, padding=12)
        main_w.pack(fill='both', expand=True)

        # 1. ------------- 截图区域 --------------
        region_frame = ttk.LabelFrame(main_w, text="截图区域（屏幕坐标 / 像素）", padding=10)
        region_frame.pack(fill='x', pady=(0, 6))

        # 输入坐标校验
        coord_vcmd = (self.root.register(self._validate_coord), "%P")

        # 1.1 创建坐标输入框函数
        def coord_entry(var):
            return ttk.Entry(
                region_frame, textvariable=var, width=5,
                validate="key", validatecommand=coord_vcmd
            )

        e_x1, e_y1 = coord_entry(self.var_x1), coord_entry(self.var_y1)
        e_x2, e_y2 = coord_entry(self.var_x2), coord_entry(self.var_y2)

        # 输入框布局
        e_x1.grid(row=1, column=0, **pad)
        e_y1.grid(row=1, column=1, **pad)
        e_x2.grid(row=1, column=2, **pad)
        e_y2.grid(row=1, column=3, **pad)

        # 方向键在四个坐标框之间跳（顺序必须和界面从左到右一致）
        self._bind_coord_navigation([e_x1, e_y1, e_x2, e_y2])

        # 1.2 坐标标签
        ttk.Label(region_frame, text="X1").grid(row=0, column=0, **pad)
        ttk.Label(region_frame, text="Y1").grid(row=0, column=1, **pad)
        ttk.Label(region_frame, text="X2").grid(row=0, column=2, **pad)
        ttk.Label(region_frame, text="Y2").grid(row=0, column=3, **pad)

        # 1.3 拾取坐标和选区截图按钮
        ttk.Button(region_frame, text="拾取坐标").grid(row=0, column=4, **pad)
        ttk.Button(region_frame, text="选区截图").grid(row=1, column=4, **pad)

        # 1.4 坐标转换输出显示标签
        size_lbl = ttk.Label(region_frame, textvariable=self.var_size, foreground="#555555", anchor="w")
        size_lbl.grid(row=2, column=0, columnspan=5, sticky='w', padx=5, pady=(8, 0))

        # 2. ---------- 保存区 ----------
        save_frame = ttk.LabelFrame(main_w, text="保存区", padding=10)
        save_frame.pack(fill='x', pady=(6, 0))
        save_frame.columnconfigure(1, weight=1)

        # 2.1 保存目录
        path_1 = ttk.Label(save_frame, text="保存目录")
        path_2 = ttk.Entry(save_frame)
        path_3 = ttk.Button(save_frame, text="选择目录")

        path_1.grid(row=0, column=0, sticky="w", pady=(0, 4))
        path_2.grid(row=0, column=1, sticky="ew", padx=6, pady=(0, 4))
        path_3.grid(row=0, column=2, pady=(0, 4))

        # 2.2 文件名
        file_1 = ttk.Label(save_frame, text="文件名")
        file_2 = ttk.Entry(save_frame)
        file_3 = ttk.Label(save_frame, text="默认 .png", foreground="#888888")

        file_1.grid(row=1, column=0, sticky="w")
        file_2.grid(row=1, column=1, sticky="ew", padx=6)
        file_3.grid(row=1, column=2, sticky="w")

        # 3. ------------- 截图 + 打开文件 + 清空日志 -------------
        btn_frame = ttk.Frame(main_w, padding=10)
        btn_frame.pack(fill='x', pady=(0, 8))

        btn_1 = ttk.Button(btn_frame, text="截图")
        btn_2 = ttk.Button(btn_frame, text="打开文件")
        btn_3 = ttk.Button(btn_frame, text="清空日志")

        btn_1.pack(side="left", fill='x', expand=True, padx=(0, 6))
        btn_2.pack(side="left", padx=(0, 6))
        btn_3.pack(side="left")

        # 4. ------------- 模版匹配 -------------
        match_frame = ttk.LabelFrame(main_w, text="模版匹配", padding=10)
        match_frame.pack(fill='x', pady=(8, 0))
        match_frame.columnconfigure(0, weight=1)

        match_1 = ttk.Entry(match_frame)
        match_2 = ttk.Button(match_frame, text="选择模板", width=8)
        match_3 = ttk.Button(match_frame, text="查看匹配分数")

        match_1.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        match_2.grid(row=0, column=1)
        match_3.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))

        # 5. ------------- 日志区 -------------
        log_frame = ttk.LabelFrame(main_w, text="日志区", padding=10)
        log_frame.pack(fill='both', expand=True)
        log_frame.columnconfigure(0, weight=1)

        self.txt_log = tk.Text(
            log_frame,
            height=7, width=38,
            state="disabled",
            wrap="word",
        )
        self.txt_log.grid(row=0, column=0, sticky="nsew")

        # 状态栏
        status_row = ttk.Frame(main_w, padding=10)
        status_row.pack(fill='x', expand=True)
        status_row.columnconfigure(0, weight=1)

        ttk.Label(
            status_row,
            textvariable=self.var_status,
            foreground="#0a7a4a"
        ).grid(row=0, column=0, sticky="w")

        ttk.Checkbutton(
            status_row,
            text="窗口顶置",
            variable=self.var_topmost,
            command=self._toggle_topmost
        ).grid(row=0, column=1, sticky="e")

    # ========================= 校验区 ========================
    @staticmethod
    def _validate_coord(proposed: str) -> bool:
        """Entry 输入校验：

        - proposed == ""：允许用户把输入框全删掉（清空）。
        - proposed.isascii()：防止用户输入全角数字（比如中文输入法下的 １２３４），因为后面的 int() 解析可能会崩溃或行为异常。
        - proposed.isdigit()：必须是纯数字。
        - len(proposed) <= 4: 限制最大长度为 4（对应 0~9999）。

        返回 False 时 Tk 直接拒绝这次输入（键盘输入和粘贴都拦）。
        注意：本函数绝不能抛异常，否则 Tk 会永久关闭该控件的校验。
        """
        return proposed == "" or (
                proposed.isascii() and proposed.isdigit() and len(proposed) <= 4
        )

    def _read_coords(self, allow_empty: bool = False):
        """读取并校验坐标。

        - allow_empty=False：任意一项为空 → ValueError（提交时用）
        - allow_empty=True ：任意一项为空 → 返回 None（实时预览用）

        合法时返回 (x1, y1, x2, y2)，否则抛 ValueError。
        """
        vars_ = (self.var_x1, self.var_y1, self.var_x2, self.var_y2)
        raw = [v.get().strip() for v in vars_]

        if any(s == "" for s in raw):
            if allow_empty:
                return None
            raise ValueError("坐标不能为空")
        try:
            return tuple(int(float(s)) for s in raw)
        except (ValueError, OverflowError):  # inf / nan 抛的是 OverflowError
            raise ValueError("坐标需为数字") from None

    # ========================= 校验区 ========================

    # ================= 坐标追踪 =================
    def _on_coord_changed(self, *_):
        """坐标变量 trace 回调。

        Tk 会以 (varname, index, mode) 三个位置参数调用，
        这里用 *_ 全部吞掉，不关心具体内容。
        """
        self._update_size()

    # =============== 更新坐标转换标签 ===============
    def _update_size(self):
        """
        坐标转换

        - 调用 transform_pos 函数得到转换后的坐标
        - 坐标格式：{"left": left, "top": top, "width": width, "height": height}
        """
        try:
            coords = self._read_coords(allow_empty=True)
        except ValueError as e:
            self.var_size.set(f"坐标转换：{e}")
            return
        if coords is None:
            self.var_size.set("坐标转换：-- （请输入坐标）")
            return

        x1, y1, x2, y2 = coords
        region = transform_pos(x1, y1, x2, y2)
        self.var_size.set(
            f"坐标转换：x0: {region['left']}, y0: {region['top']}, 宽: {region['width']}, 高: {region['height']}"
        )

    # ================= 内部工具 =================
    def _center(self):
        """把窗口摆到任意分辨率屏幕偏上的位置：水平居中，垂直大约在上三分之一处。"""
        self.root.update_idletasks()  # 更新窗口大小
        w, h = self.root.winfo_width(), self.root.winfo_height()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"+{(sw - w) // 2}+{max((sh - h) // 3, 0)}")

    def _log(self, msg: str):
        """往日志区写一行，行首带时间戳（方便对照每次操作发生的时刻）。"""
        stamp = datetime.now().strftime("[%H:%M:%S]")
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", f"{stamp} {msg}\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _clear_log(self):
        """清空日志区。

        Text 平时是 disabled（防止用户误敲），所以改内容前后要自己开关一遍。
        """
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.configure(state="disabled")

    def _toggle_topmost(self):
        """窗口置顶"""
        try:
            self.root.attributes("-topmost", self.var_topmost.get())
            self._log(f"窗口置顶已{'开启' if self.var_topmost.get() else '关闭'}")
        except tk.TclError as exc:
            self._log(f"✗ 置顶设置失败：{exc}")

    @staticmethod
    def _bind_coord_navigation(entries: Sequence[tk.Entry]) -> None:
        """让方向键能在四个坐标框之间跳。 ..."""
        count = len(entries)

        def jump(index: int) -> str:
            target = entries[index % count]
            target.focus_set()
            target.selection_range(0, "end")
            return "break"

        for i, entry in enumerate(entries):
            entry.bind("<Down>", lambda _e, j=i: jump(j + 1))
            entry.bind("<Up>", lambda _e, j=i: jump(j - 1))
            entry.bind("<Right>", lambda e, j=i: (
                jump(j + 1)
                if e.widget.index("insert") >= len(e.widget.get())
                else None
            ))
            entry.bind("<Left>", lambda e, j=i: (
                jump(j - 1)
                if e.widget.index("insert") <= 0
                else None
            ))


def main():
    root = tk.Tk()
    app = ScreenshotApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
