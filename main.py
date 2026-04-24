# ai_editor_fix_final.py
"""
AI智能图片编辑器 - 修复版（文字/图像/人物元素精准匹配）
✅ 修复核心问题：文字黑块、颜色不匹配、字号不准、叠字
✅ 新增：精准颜色提取（K-means聚类）、字号二分匹配、inpaint背景重建
✅ 新增：Logo/水印/图案元素智能修改（色调匹配+泊松融合）
✅ 新增：多行文字支持、边缘羽化融合
✅ 完全保留原UI、原功能、原快捷键
✅ 修复：取色器和测量器失效（PPT风格悬浮放大镜 + 精确实时分析）
"""

import cv2
import numpy as np
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from PIL import Image, ImageTk, ImageDraw, ImageFont
import os
from datetime import datetime
from collections import Counter
import traceback

# 全局主题配置（完全保留原主题）
THEMES = {
    "dark": {
        "bg_main": "#2b2b2b",
        "bg_panel": "#3c3c3c",
        "bg_canvas": "#1e1e1e",
        "bg_text": "#2d2d2d",
        "fg_normal": "#ffffff",
        "fg_secondary": "#aaaaaa",
        "fg_highlight": "#4CAF50",
        "separator": "#555555",
        "btn_erase": "#4CAF50",
        "btn_modify": "#2196F3",
        "btn_default": "#4a4a4a",
        "check_bg": "#4a4a4a",
        "fg_normal_ck": "#ffffff",
        "check_select": "#4CAF50"
    },
    "light": {
        "bg_main": "#f5f5f5",
        "bg_panel": "#e0e0e0",
        "bg_canvas": "#ffffff",
        "bg_text": "#f0f0f0",
        "fg_normal": "#333333",
        "fg_secondary": "#666666",
        "fg_highlight": "#4CAF50",
        "separator": "#cccccc",
        "btn_erase": "#4CAF50",
        "btn_modify": "#2196F3",
        "btn_default": "#d0d0d0",
        "check_bg": "#ffffff",
        "fg_normal_ck": "#333333",
        "check_select": "#4CAF50"
    }
}

# 系统字体路径映射（常规 + 粗体）
FONT_PATHS = {
    # === 微软雅黑系列 ===
    "微软雅黑": "C:/Windows/Fonts/msyh.ttc",
    "微软雅黑 粗体": "C:/Windows/Fonts/msyhbd.ttc",
    "微软雅黑 细体": "C:/Windows/Fonts/msyhl.ttc",
    # === Windows 经典中文字体 ===
    "宋体": "C:/Windows/Fonts/simsun.ttc",
    "宋体 粗体": "C:/Windows/Fonts/simsunb.ttf",
    "黑体": "C:/Windows/Fonts/simhei.ttf",
    "楷体": "C:/Windows/Fonts/simkai.ttf",
    "仿宋": "C:/Windows/Fonts/simfang.ttf",
    "隶书": "C:/Windows/Fonts/SIMLI.TTF",
    "幼圆": "C:/Windows/Fonts/SIMYOU.TTF",
    # === 等线系列 ===
    "等线": "C:/Windows/Fonts/Deng.ttf",
    "等线 粗体": "C:/Windows/Fonts/Dengb.ttf",
    "等线 细体": "C:/Windows/Fonts/Dengl.ttf",
    # === 华文系列 ===
    "华文楷体": "C:/Windows/Fonts/STKAITI.TTF",
    "华文宋体": "C:/Windows/Fonts/STSONG.TTF",
    "华文仿宋": "C:/Windows/Fonts/STFANGSO.TTF",
    "华文中宋": "C:/Windows/Fonts/STZHONGS.TTF",
    "华文彩云": "C:/Windows/Fonts/STCAIYUN.TTF",
    "华文琥珀": "C:/Windows/Fonts/STHUPO.TTF",
    "华文隶书": "C:/Windows/Fonts/STLITI.TTF",
    "华文细黑": "C:/Windows/Fonts/STXIHEI.TTF",
    # === 方正系列 ===
    "方正舒体": "C:/Windows/Fonts/FZSTK.TTF",
    "方正姚体": "C:/Windows/Fonts/FZYTK.TTF",
    # === 其他中文字体 ===
    "细明体": "C:/Windows/Fonts/mingliub.ttc",
    "华展中黑": "C:/Windows/Fonts/HYZhongHeiTi-197.ttf",
    # === Noto 系列开源字体 ===
    "Noto Sans": "C:/Windows/Fonts/NotoSans-Regular.TTF",
    "Noto Sans 粗体": "C:/Windows/Fonts/NotoSans-Bold.TTF",
    # === 英文字体 ===
    "Arial": "C:/Windows/Fonts/arial.ttf",
    "Arial 粗体": "C:/Windows/Fonts/arialbd.ttf",
    "Times New Roman": "C:/Windows/Fonts/times.ttf",
    "Times New Roman 粗体": "C:/Windows/Fonts/timesbd.ttf",
    "Courier New": "C:/Windows/Fonts/cour.ttf",
    "Courier New 粗体": "C:/Windows/Fonts/courbd.ttf",
    "Georgia": "C:/Windows/Fonts/georgia.ttf",
    "Georgia 粗体": "C:/Windows/Fonts/georgiab.ttf",
    "Verdana": "C:/Windows/Fonts/verdana.ttf",
    "Verdana 粗体": "C:/Windows/Fonts/verdanab.ttf",
    "Calibri": "C:/Windows/Fonts/calibri.ttf",
    "Calibri 粗体": "C:/Windows/Fonts/calibrib.ttf",
    "Consolas": "C:/Windows/Fonts/consola.ttf",
    "Consolas 粗体": "C:/Windows/Fonts/consolab.ttf",
    "Impact": "C:/Windows/Fonts/impact.ttf",
    "Tahoma": "C:/Windows/Fonts/tahoma.ttf",
    "Tahoma 粗体": "C:/Windows/Fonts/tahomabd.ttf",
    "Comic Sans MS": "C:/Windows/Fonts/comic.ttf",
    "Comic Sans MS 粗体": "C:/Windows/Fonts/comicbd.ttf",
    "Segoe UI": "C:/Windows/Fonts/segoeui.ttf",
    "Segoe UI 粗体": "C:/Windows/Fonts/segoeuib.ttf",
}

# 字体下拉列表（展示用，按分类排序）
FONT_LIST = [
    # ── 微软雅黑系列 ──
    "微软雅黑", "微软雅黑 粗体", "微软雅黑 细体",
    # ── Windows 经典中文 ──
    "宋体", "宋体 粗体", "黑体", "楷体", "仿宋", "隶书", "幼圆",
    # ── 等线系列 ──
    "等线", "等线 粗体", "等线 细体",
    # ── 华文系列 ──
    "华文楷体", "华文宋体", "华文仿宋", "华华中宋",
    "华文彩云", "华文琥珀", "华文隶书", "华文细黑",
    # ── 方正系列 ──
    "方正舒体", "方正姚体",
    # ── 其他中文 ──
    "细明体", "华展中黑",
    # ── Noto 开源字体 ──
    "Noto Sans", "Noto Sans 粗体",
    # ── 英文字体 ──
    "Arial", "Arial 粗体",
    "Times New Roman", "Times New Roman 粗体",
    "Courier New", "Courier New 粗体",
    "Georgia", "Georgia 粗体",
    "Verdana", "Verdana 粗体",
    "Calibri", "Calibri 粗体",
    "Consolas", "Consolas 粗体",
    "Impact", "Tahoma", "Tahoma 粗体",
    "Comic Sans MS", "Comic Sans MS 粗体",
    "Segoe UI", "Segoe UI 粗体",
]


def get_font(font_name, size, bold=False):
    """加载系统字体，返回 ImageFont 对象。bold=True 时优先尝试粗体字体文件。"""
    if bold and "粗体" not in font_name:
        bold_name = font_name + " 粗体"
        bold_path = FONT_PATHS.get(bold_name)
        if bold_path and os.path.exists(bold_path):
            try:
                return ImageFont.truetype(bold_path, size)
            except:
                pass
    font_path = FONT_PATHS.get(font_name, "C:/Windows/Fonts/msyh.ttc")
    if os.path.exists(font_path):
        try:
            return ImageFont.truetype(font_path, size)
        except:
            pass
    return ImageFont.load_default()


def draw_text_bold(draw, position, text, font, fill, bold=False, offset=1, letter_spacing=0):
    """绘制文字，支持加粗和字间距。"""
    if letter_spacing <= 0 and not bold:
        draw.text(position, text, font=font, fill=fill)
        return
    x, y = position
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        if bold:
            # 更明显的粗体效果：多个方向偏移 + 中心偏移
            offsets = [
                (-offset, 0), (offset, 0), (0, -offset), (0, offset),  # 四方向
                (-offset, -offset), (offset, -offset), (-offset, offset), (offset, offset)  # 对角线
            ]
            for dx, dy in offsets:
                draw.text((x + dx, y + dy), ch, font=font, fill=fill)
        # 移动到下一个字符位置（字符宽度 + 字间距）
        ch_width = int(font.getlength(ch)) if hasattr(font, 'getlength') else font.getsize(ch)[0]
        x += ch_width + letter_spacing


def kmeans_dominant_color(img_bgr, k=3):
    """用K-means聚类提取图像主色调。返回 (B,G,R) 元组，过滤掉接近白色/黑色的干扰色。"""
    pixels = img_bgr.reshape(-1, 3).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = Counter(labels.flatten())
    for label_id, _ in counts.most_common():
        b, g, r = centers[label_id]
        brightness = (b + g + r) / 3.0
        if 20 < brightness < 235:
            return (int(b), int(g), int(r))
    b, g, r = centers[0]
    return (int(b), int(g), int(r))


def blend_images(foreground, background, mask):
    """基于mask对foreground和background进行Alpha混合。"""
    mask_f = mask.astype(np.float32) / 255.0
    mask_f = cv2.merge([mask_f, mask_f, mask_f])
    result = foreground.astype(np.float32) * mask_f + background.astype(np.float32) * (1 - mask_f)
    return np.clip(result, 0, 255).astype(np.uint8)


def poisson_blend(src_roi, dst_roi, center):
    """泊松融合：将 src_roi 融合到 dst_roi，center 为融合中心点（相对于 dst_roi）。"""
    try:
        h, w = dst_roi.shape[:2]
        src_resized = cv2.resize(src_roi, (w, h))
        mask = np.full((h, w), 255, dtype=np.uint8)
        result = cv2.seamlessClone(src_resized, dst_roi, mask, center, cv2.NORMAL_CLONE)
        return result
    except:
        return src_roi


# ============================================================
# 悬浮放大镜窗口（PPT风格取色/测量专用）
# ============================================================
class PPTMagnifier(tk.Toplevel):
    """
    PPT风格的悬浮放大镜窗口：
    - 15倍放大镜，显示鼠标位置周围 25x25 像素区域
    - 十字准心（白/黑双线）
    - 实时颜色显示（HEX + RGB）
    - 文字属性实时分析
    - ESC 退出
    - 窗口跟随鼠标，不阻挡画布点击
    """
    MAG_SIZE = 15          # 放大倍数
    GRAB_PX = 25           # 抓取区域（奇数，中心对齐）
    WIN_W = 300            # 窗口宽度
    WIN_H = 370            # 窗口高度（放大镜 + 信息面板）

    def __init__(self, parent, mode="color", target=None):
        super().__init__(parent)
        self.mode = mode          # "color" | "property"
        self.target = target      # "text" | "bg" | "font_size" | "bold" | "letter_spacing"
        self.picked = False       # 是否已取色/测量完成
        self.picked_color = None  # 颜色结果

        self.overrideredirect(True)       # 无边框
        self.attributes("-topmost", True)  # 始终最前
        self.attributes("-alpha", 0.96)   # 半透明
        self.configure(bg="#1e1e1e")

        # 窗口尺寸
        self.geometry(f"{self.WIN_W}x{self.WIN_H}")

        # 离线画布（不需要 track 事件）
        self.withdraw()

        # --- 放大镜画布 ---
        mag_frame = tk.Frame(self, bg="#111111", bd=2, relief=tk.RIDGE)
        mag_frame.pack(pady=(8, 0))
        self.mag_canvas = tk.Canvas(mag_frame, width=self.WIN_W - 16,
                                     height=self.WIN_W - 16,
                                     bg="#111111", highlightthickness=0)
        self.mag_canvas.pack()

        # --- 信息面板 ---
        info_frame = tk.Frame(self, bg="#1e1e1e")
        info_frame.pack(fill=tk.X, padx=8, pady=(4, 0))

        self.color_bar = tk.Frame(info_frame, bg="#000000", height=36)
        self.color_bar.pack(fill=tk.X, pady=(0, 4))
        self.color_bar.pack_propagate(False)

        lbl_style = {"font": ("Consolas", 11, "bold"), "bg": "#1e1e1e", "fg": "#ffffff"}
        self.hex_lbl = tk.Label(info_frame, text="#000000", **lbl_style, width=12)
        self.hex_lbl.pack(side=tk.LEFT)
        self.rgb_lbl = tk.Label(info_frame, text="RGB(0,0,0)", **lbl_style, width=16)
        self.rgb_lbl.pack(side=tk.LEFT, padx=(5, 0))

        # --- 底部提示 ---
        hint = ("🖱 点击图像取色   ESC 退出" if mode == "color"
                else "🖱 点击文字测量   ESC 退出")
        self.hint_lbl = tk.Label(self, text=hint,
                                  font=("微软雅黑", 9), bg="#1e1e1e", fg="#888888")
        self.hint_lbl.pack(pady=4)

        # 事件绑定（窗口内部也需要 ESC 退出）
        self.bind("<Escape>", lambda e: self.close())
        # 窗口内鼠标移动也要更新（窗口跟随时）
        self.bind("<Motion>", self._on_win_motion)

        # 当前鼠标在图像上的位置
        self._img_x = -1
        self._img_y = -1
        # 防止窗口闪动
        self.deiconify()

    def update_at(self, canvas_x, canvas_y, img_x, img_y, image_cv, orig_image=None):
        """
        鼠标在画布上移动时调用，更新放大镜内容。
        canvas_x/y: 画布坐标（已考虑缩放）
        img_x/y:   图像像素坐标（原始）
        image_cv:  当前显示的 RGB 缩放图像（用于放大镜显示）
        orig_image: 原始 BGR 图像（用于精确取色，可选）
        """
        self._img_x = img_x
        self._img_y = img_y

        if image_cv is None:
            return
        h, w = image_cv.shape[:2]
        # 缩放图上的对应坐标
        scaled_x = int(img_x * (w / (orig_image.shape[1] if orig_image is not None and orig_image.shape[1] > 0 else w)))
        scaled_y = int(img_y * (h / (orig_image.shape[0] if orig_image is not None and orig_image.shape[0] > 0 else h)))
        scaled_x = max(0, min(scaled_x, w - 1))
        scaled_y = max(0, min(scaled_y, h - 1))

        # 抓取 GRAB_PX × GRAB_PX 区域（缩放图上）
        r = self.GRAB_PX // 2
        x1 = max(0, scaled_x - r)
        y1 = max(0, scaled_y - r)
        x2 = min(w, scaled_x + r)
        y2 = min(h, scaled_y + r)
        grab = image_cv[y1:y2, x1:x2]

        # 放大到 WIN_W × WIN_W
        big = cv2.resize(grab, (self.WIN_W - 16, self.WIN_W - 16),
                          interpolation=cv2.INTER_NEAREST)
        # 画十字准心（中心）
        cx = (self.WIN_W - 16) // 2
        cy = (self.WIN_W - 16) // 2
        cv2.line(big, (cx - 8, cy), (cx + 8, cy), (255, 255, 255), 1)
        cv2.line(big, (cx, cy - 8), (cx, cy + 8), (255, 255, 255), 1)
        cv2.line(big, (cx - 4, cy), (cx + 4, cy), (0, 0, 0), 1)
        cv2.line(big, (cx, cy - 4), (cx, cy + 4), (0, 0, 0), 1)
        # 中心像素高亮框
        cv2.rectangle(big, (cx - 1, cy - 1), (cx + 1, cy + 1), (255, 255, 0), 1)

        # 转 RGB 显示（image_cv 已经是 RGB）
        self._mag_tk = ImageTk.PhotoImage(Image.fromarray(big))
        self.mag_canvas.delete("all")
        self.mag_canvas.create_image(0, 0, anchor=tk.NW, image=self._mag_tk)

        # 取中心像素颜色 —— 优先从原始图像取（最准确）
        if orig_image is not None:
            oh, ow = orig_image.shape[:2]
            if 0 <= img_x < ow and 0 <= img_y < oh:
                b, g, r = orig_image[img_y, img_x]
                # 转换为 Python int 避免 numpy 溢出
                r, g, b = int(r), int(g), int(b)
                hex_color = f"#{r:02x}{g:02x}{b:02x}"
                self.color_bar.config(bg=hex_color)
                self.hex_lbl.config(text=hex_color, fg="#ffffff" if (r + g + b) < 384 else "#000000")
                self.rgb_lbl.config(text=f"R{r} G{g} B{b}")
        else:
            # 回退到缩放图
            pixel = image_cv[scaled_y, scaled_x]
            if len(pixel.shape) == 0:
                r = g = b = int(pixel)
            else:
                r, g, b = int(pixel[0]), int(pixel[1]), int(pixel[2])
            hex_color = f"#{r:02x}{g:02x}{b:02x}"
            self.color_bar.config(bg=hex_color)
            self.hex_lbl.config(text=hex_color, fg="#ffffff" if (r + g + b) < 384 else "#000000")
            self.rgb_lbl.config(text=f"R{r} G{g} B{b}")

        # --- 实时属性分析 ---
        if self.mode == "property":
            self._update_property_analysis(image_cv, scaled_x, scaled_y, grab)

        # --- 窗口跟随鼠标 ---
        self._follow_mouse()

    def _update_property_analysis(self, img_cv, img_x, img_y, grab):
        """在属性模式下，实时分析文字属性并更新提示"""
        h, w = img_cv.shape[:2]
        # 用稍大一点的范围分析
        roi_r = 40
        x1 = max(0, img_x - roi_r)
        y1 = max(0, img_y - roi_r)
        x2 = min(w, img_x + roi_r)
        y2 = min(h, img_y + roi_r)
        roi = img_cv[y1:y2, x1:x2]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        target = self.target
        info = ""

        if target == "font_size":
            # 找最大轮廓（文字主体）
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                largest = max(contours, key=cv2.contourArea)
                _, _, _, ch = cv2.boundingRect(largest)
                est = max(8, min(120, int(ch * 0.82)))
                info = f"📏 字号 ≈ {est} px"
            else:
                info = "📏 字号 — 未检测到文字"

        elif target == "bold":
            white_ratio = np.sum(binary > 0) / max(1, binary.size)
            is_bold = white_ratio > 0.28
            info = f"⚖️ {'粗体' if is_bold else '常规'} (密度:{white_ratio:.0%})"

        elif target == "letter_spacing":
            h_proj = np.sum(binary > 0, axis=0)
            gaps = np.where(h_proj == 0)[0]
            if len(gaps) > 2:
                gap_lengths = np.diff(gaps)
                good = gap_lengths[gap_lengths > 1]
                if len(good) > 0:
                    avg_gap = np.median(good)
                    est = min(20, max(0, int(avg_gap * 0.5)))
                    info = f"↔ 字间距 ≈ {est} px"
                else:
                    info = "↔ 字间距 ≈ 0 px"
            else:
                info = "↔ 字间距 ≈ 0 px"

        if info:
            self.hint_lbl.config(text=info, fg="#4CAF50")

    def _follow_mouse(self):
        """让窗口跟随鼠标（在主屏幕内）"""
        try:
            gw = self.winfo_width()
            gh = self.winfo_height()
            sx = self.winfo_screenwidth()
            sy = self.winfo_screenheight()
            mx = self.winfo_pointerx()
            my = self.winfo_pointery()
            nx = mx + 15
            ny = my + 15
            # 防止超出屏幕
            if nx + gw > sx:
                nx = mx - gw - 15
            if ny + gh > sy:
                ny = my - gh - 15
            self.geometry(f"+{int(nx)}+{int(ny)}")
        except:
            pass

    def _on_win_motion(self, e):
        """鼠标在窗口内移动时，将窗口移开避免遮挡（不隐藏，否则无法再显示）"""
        try:
            mx = self.winfo_pointerx()
            my = self.winfo_pointery()
            nx = mx + 30
            ny = my + 30
            gw = self.winfo_width()
            gh = self.winfo_height()
            sx = self.winfo_screenwidth()
            sy = self.winfo_screenheight()
            if nx + gw > sx:
                nx = mx - gw - 30
            if ny + gh > sy:
                ny = my - gh - 30
            self.geometry(f"+{int(nx)}+{int(ny)}")
        except:
            pass

    def do_pick(self, img_x, img_y, image_cv):
        """
        用户点击画布时调用，返回是否成功取色。
        成功返回 (True, hex_color)，失败返回 (False, None)
        """
        if image_cv is None:
            return False, None
        h, w = image_cv.shape[:2]
        if not (0 <= img_x < w and 0 <= img_y < h):
            return False, None

        b, g, r = image_cv[img_y, img_x]
        hex_color = f"#{r:02x}{g:02x}{b:02x}"

        if self.mode == "color":
            self.picked = True
            self.picked_color = hex_color
            self.close()
            return True, hex_color

        elif self.mode == "property":
            result = self._analyze_property_at(image_cv, img_x, img_y)
            self.picked = True
            self.picked_color = result
            self.close()
            return True, result

        return False, None

    def _analyze_property_at(self, img_cv, img_x, img_y):
        """在属性模式下，精确分析指定位置的文字属性"""
        h, w = img_cv.shape[:2]
        roi_r = 50
        x1 = max(0, img_x - roi_r)
        y1 = max(0, img_y - roi_r)
        x2 = min(w, img_x + roi_r)
        y2 = min(h, img_y + roi_r)
        roi = img_cv[y1:y2, x1:x2]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        target = self.target

        if target == "font_size":
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                largest = max(contours, key=cv2.contourArea)
                _, _, _, ch = cv2.boundingRect(largest)
                # 调整系数：从 0.82 改为 0.65，解决测量值偏大的问题
                est = max(8, min(120, int(ch * 0.65)))
                return {"font_size": est}
            return {"font_size": 36}

        elif target == "bold":
            white_ratio = np.sum(binary > 0) / max(1, binary.size)
            is_bold = white_ratio > 0.28
            return {"bold": is_bold}

        elif target == "letter_spacing":
            # 改进的字间距测量：找字符间的低谷区域
            h_proj = np.sum(binary > 0, axis=0)
            # 归一化
            if h_proj.max() > 0:
                h_proj_norm = h_proj / h_proj.max()
            else:
                return {"letter_spacing": 0}
            # 找投影值低于阈值的区域（字符间隔）
            threshold = 0.15  # 低于最大值的15%认为是间隔
            gaps = np.where(h_proj_norm < threshold)[0]
            if len(gaps) > 2:
                gap_lengths = np.diff(gaps)
                # 过滤掉字符内部的间隙（太小）和边缘（太大）
                good = gap_lengths[(gap_lengths > 2) & (gap_lengths < 50)]
                if len(good) > 0:
                    avg_gap = np.median(good)
                    # 转换为字间距值（0-20范围）
                    est = min(20, max(0, int(avg_gap * 0.8)))
                    return {"letter_spacing": est}
            return {"letter_spacing": 0}

        return {}

    def close(self):
        """安全关闭放大镜窗口"""
        try:
            self.picked = True
            self.withdraw()
            self.destroy()
        except:
            pass


class AICompleteEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("AI智能图片编辑器 - 抠图/修改/保存/打印")
        self.root.geometry("1600x1000")

        # 主题
        self.current_theme = tk.StringVar(value="dark")
        self.theme_config = THEMES["dark"]

        # 文本修改记忆参数
        self.text_style_memory = {
            "font_name": None, "font_size": None, "bold": False,
            "letter_spacing": 0, "text_color": None, "bg_color": None,
            "ai_auto_color": True, "ai_feather": True, "ai_match_bg": True,
        }

        # 图像数据
        self.current_image = None
        self.original_image = None
        self.mask = None
        self.selected_element = None
        self.current_file_path = None
        self.edit_history = []

        # 选区数据
        self.selection_start = None
        self.selection_rect = None
        self.current_mode = "erase"

        # AI分析数据（必须在取色器变量之前初始化）
        self.ai_detected_type = "文字"
        self.ai_text_color = "#000000"
        self.ai_bg_color = "#FFFFFF"
        self.ai_font_size = 36
        self.ai_font_name = "微软雅黑"
        self.ai_hue_range = (0, 180)
        self.ai_sat_range = (0, 255)
        self.ai_val_range = (0, 255)

        # 取色器 / 属性测量器状态
        self.picker_active = False          # 取色或测量模式激活
        self.picker_mode = None              # "color" | "property"
        self.picker_target = None            # "text" | "bg" | "font_size" | "bold" | "letter_spacing"
        self.magnifier = None                # PPTMagnifier 实例
        self.picker_dialog_ref = None        # 打开取色/测量模式的对话框引用（不阻塞）

        # 文字颜色 / 背景颜色变量（对话框引用，必须预先创建）
        self.text_color_var = tk.StringVar(value=self.ai_text_color)
        self.bg_color_var = tk.StringVar(value=self.ai_bg_color)

        # 文字样式变量（必须在对话框打开前创建，避免 shadow）
        self.font_name_var = tk.StringVar(value=self.ai_font_name)
        self.font_size_var = tk.IntVar(value=self.ai_font_size)
        self.bold_var = tk.BooleanVar(value=False)
        self.letter_spacing_var = tk.IntVar(value=0)
        self.new_text_var = tk.StringVar(value="部门")

        self.setup_ui()
        self.apply_theme()
        pass

    # ==========================================================
    # UI 部分
    # ==========================================================
    def setup_ui(self):
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left_panel = self.create_left_toolbar(main_frame)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        center_panel = self.create_image_area(main_frame)
        center_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        right_panel = self.create_right_panel(main_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y)

        self.create_status_bar()
        self.create_menu_bar()

    def create_menu_bar(self):
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="打开图片", command=self.open_image, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="保存", command=self.save_image, accelerator="Ctrl+S")
        file_menu.add_command(label="另存为", command=self.save_as_image)
        file_menu.add_command(label="导出为PNG", command=lambda: self.export_image("png"))
        file_menu.add_command(label="导出为JPG", command=lambda: self.export_image("jpg"))
        file_menu.add_command(label="导出为TIFF", command=lambda: self.export_image("tiff"))
        file_menu.add_command(label="导出为BMP", command=lambda: self.export_image("bmp"))
        file_menu.add_separator()
        file_menu.add_command(label="打印", command=self.print_image)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="文件", menu=file_menu)

        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="撤销", command=self.undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="重置", command=self.reset, accelerator="Ctrl+R")
        edit_menu.add_separator()
        edit_menu.add_command(label="复制", command=self.copy_image)
        edit_menu.add_command(label="粘贴", command=self.paste_image)
        menubar.add_cascade(label="编辑", menu=edit_menu)

        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_radiobutton(label="暗色主题", variable=self.current_theme, value="dark", command=self.apply_theme)
        view_menu.add_radiobutton(label="亮色主题", variable=self.current_theme, value="light", command=self.apply_theme)
        view_menu.add_separator()
        view_menu.add_command(label="重置布局", command=self.reset_layout)
        menubar.add_cascade(label="视图", menu=view_menu)

        func_menu = tk.Menu(menubar, tearoff=0)
        func_menu.add_command(label="智能抠图/消除", command=self.switch_to_erase_mode)
        func_menu.add_command(label="智能修改元素", command=self.switch_to_modify_mode)
        func_menu.add_separator()
        func_menu.add_command(label="批量处理", command=self.open_batch_dialog)
        menubar.add_cascade(label="功能", menu=func_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="使用说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)

        self.root.config(menu=menubar)
        self.root.bind("<Control-o>", lambda e: self.open_image())
        self.root.bind("<Control-s>", lambda e: self.save_image())
        self.root.bind("<Control-z>", lambda e: self.undo())
        self.root.bind("<Control-r>", lambda e: self.reset())

    def apply_theme(self):
        self.theme_config = THEMES[self.current_theme.get()]
        self.root.configure(bg=self.theme_config["bg_main"])
        for widget in self.root.winfo_children():
            self.update_widget_theme(widget)
        self.mode_erase_btn.config(
            bg=self.theme_config["btn_erase"] if self.current_mode == "erase" else self.theme_config["btn_default"]
        )
        self.mode_modify_btn.config(
            bg=self.theme_config["btn_modify"] if self.current_mode == "modify" else self.theme_config["btn_default"]
        )
        if self.current_image is not None:
            self.display_image(self.current_image)

    def update_widget_theme(self, widget):
        try:
            cls = widget.winfo_class()
            if cls in ['Frame', 'Tk', 'Toplevel', 'LabelFrame']:
                widget.configure(bg=self.theme_config["bg_main"])
            elif cls == 'Label':
                widget.configure(bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"])
            elif cls == 'Button':
                if widget['bg'] not in ["#4CAF50", "#2196F3", "#f44336", "#9C27B0", "#00BCD4", "#ff9800", "#607d8b"]:
                    widget.configure(bg=self.theme_config["btn_default"], fg=self.theme_config["fg_normal"])
            elif cls == 'Text':
                widget.configure(bg=self.theme_config["bg_text"], fg=self.theme_config["fg_normal"])
            elif cls == 'Listbox':
                widget.configure(bg=self.theme_config["bg_text"], fg=self.theme_config["fg_normal"])
            elif cls == 'Canvas':
                widget.configure(bg=self.theme_config["bg_canvas"])
            elif cls == 'Checkbutton':
                widget.configure(
                    bg=self.theme_config["bg_main"],
                    fg=self.theme_config["fg_normal_ck"],
                    selectcolor=self.theme_config["check_select"],
                    activebackground=self.theme_config["bg_main"],
                    activeforeground=self.theme_config["fg_normal"]
                )
            for child in widget.winfo_children():
                self.update_widget_theme(child)
        except:
            pass

    def create_left_toolbar(self, parent):
        panel = tk.Frame(parent, width=320, relief=tk.RAISED, bd=1)
        panel.pack_propagate(False)

        title = tk.Label(panel, text="AI智能图片编辑器", font=("微软雅黑", 16, "bold"))
        title.pack(pady=15)
        self._add_sep(panel)

        # 功能模式
        mode_frame = tk.LabelFrame(panel, text="功能模式", font=("微软雅黑", 12))
        mode_frame.pack(fill=tk.X, padx=10, pady=10)
        btn_erase = tk.Button(mode_frame, text="✨ 智能抠图/消除", font=("微软雅黑", 11),
                              fg='white', relief=tk.FLAT, height=2, command=self.switch_to_erase_mode)
        btn_erase.pack(fill=tk.X, padx=10, pady=5)
        btn_modify = tk.Button(mode_frame, text="✏️ 智能修改元素", font=("微软雅黑", 11),
                               fg='white', relief=tk.FLAT, height=2, command=self.switch_to_modify_mode)
        btn_modify.pack(fill=tk.X, padx=10, pady=5)
        self.mode_erase_btn = btn_erase
        self.mode_modify_btn = btn_modify

        self._add_sep(panel)

        # 抠图/消除工具
        self.erase_frame = tk.LabelFrame(panel, text="抠图/消除工具", font=("微软雅黑", 12))
        tools_frame = tk.Frame(self.erase_frame)
        tools_frame.pack(pady=10)
        self.select_mode = tk.StringVar(value="框选")
        self._create_tool_btn(tools_frame, "框选", "⬜", 0, 0)
        self._create_tool_btn(tools_frame, "圈选", "⚪", 0, 1)
        self._create_tool_btn(tools_frame, "涂抹", "✏️", 1, 0)

        size_frame = tk.Frame(self.erase_frame)
        size_frame.pack(fill=tk.X, pady=10, padx=10)
        tk.Label(size_frame, text="画笔大小:").pack(side=tk.LEFT)
        self.brush_size = tk.IntVar(value=20)
        tk.Scale(size_frame, from_=5, to=100, variable=self.brush_size, orient=tk.HORIZONTAL).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=10)

        param_frame = tk.Frame(self.erase_frame)
        param_frame.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(param_frame, text="修复半径:").pack(side=tk.LEFT)
        self.radius = tk.IntVar(value=5)
        tk.Scale(param_frame, from_=1, to=20, variable=self.radius, orient=tk.HORIZONTAL).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=10)

        tk.Button(self.erase_frame, text="🎯 开始消除", font=("微软雅黑", 12, "bold"),
                  bg='#4CAF50', fg='white', relief=tk.FLAT, height=2, command=self.start_erase).pack(
            fill=tk.X, padx=10, pady=10)

        # 修改工具
        self.modify_frame = tk.LabelFrame(panel, text="修改工具", font=("微软雅黑", 12))
        type_frame = tk.Frame(self.modify_frame)
        type_frame.pack(fill=tk.X, pady=10, padx=10)
        tk.Label(type_frame, text="元素类型:").pack(side=tk.LEFT)
        self.element_type_var = tk.StringVar(value="文字")
        type_combo = ttk.Combobox(type_frame, textvariable=self.element_type_var,
                                   values=["文字", "Logo", "水印", "图案"], state="readonly")
        type_combo.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)

        tk.Button(self.modify_frame, text="🔍 AI智能分析元素", font=("微软雅黑", 10),
                  bg='#2196F3', fg='white', relief=tk.FLAT, command=self.auto_analyze_element).pack(
            fill=tk.X, padx=10, pady=5)

        self.analyze_result = tk.Text(self.modify_frame, height=7, font=("微软雅黑", 9), relief=tk.FLAT)
        self.analyze_result.pack(fill=tk.X, padx=10, pady=5)

        tk.Button(self.modify_frame, text="✏️ 修改选中元素", font=("微软雅黑", 12, "bold"),
                  bg='#2196F3', fg='white', relief=tk.FLAT, height=2,
                  command=self.open_modify_dialog).pack(fill=tk.X, padx=10, pady=10)

        self.erase_frame.pack(fill=tk.X, padx=10, pady=10)
        self.modify_frame.pack_forget()

        self._add_sep(panel)

        # 通用按钮
        common_frame = tk.Frame(panel)
        common_frame.pack(fill=tk.X, padx=10, pady=10)
        tk.Button(common_frame, text="🔄 重置", font=("微软雅黑", 11), bg='#ff9800', fg='white', relief=tk.FLAT,
                  command=self.reset).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(common_frame, text="↩️ 撤销", font=("微软雅黑", 11), bg='#9e9e9e', fg='white', relief=tk.FLAT,
                  command=self.undo).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        self._add_sep(panel)

        # 输出功能
        output_frame = tk.LabelFrame(panel, text="输出功能", font=("微软雅黑", 12))
        output_frame.pack(fill=tk.X, padx=10, pady=10)
        tk.Button(output_frame, text="💾 保存", font=("微软雅黑", 11), bg='#4CAF50', fg='white', relief=tk.FLAT,
                  command=self.save_image).pack(fill=tk.X, padx=10, pady=5)
        tk.Button(output_frame, text="📎 导出为", font=("微软雅黑", 11), bg='#00BCD4', fg='white', relief=tk.FLAT,
                  command=self.export_menu).pack(fill=tk.X, padx=10, pady=5)
        tk.Button(output_frame, text="🖨️ 打印", font=("微软雅黑", 11), bg='#9C27B0', fg='white', relief=tk.FLAT,
                  command=self.print_image).pack(fill=tk.X, padx=10, pady=5)

        return panel

    def create_image_area(self, parent):
        panel = tk.Frame(parent, relief=tk.SUNKEN, bd=2)
        toolbar = tk.Frame(panel, height=40)
        toolbar.pack(fill=tk.X)
        toolbar.pack_propagate(False)
        for text, cmd in [("🔍 +", self.zoom_in), ("🔍 -", self.zoom_out),
                          ("适应窗口", self.fit_to_window), ("100%", self.original_size)]:
            tk.Button(toolbar, text=text, font=("微软雅黑", 9), relief=tk.FLAT, command=cmd).pack(
                side=tk.LEFT, padx=5, pady=5)
        tk.Label(toolbar, text="|").pack(side=tk.LEFT, padx=10)
        self.zoom_label = tk.Label(toolbar, text="100%")
        self.zoom_label.pack(side=tk.LEFT, padx=5)

        canvas_frame = tk.Frame(panel)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        h_scroll = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL)
        v_scroll = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL)
        self.canvas = tk.Canvas(canvas_frame, xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set, highlightthickness=0)
        h_scroll.config(command=self.canvas.xview)
        v_scroll.config(command=self.canvas.yview)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.image_on_canvas = self.canvas.create_image(0, 0, anchor=tk.NW, image=None)

        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_move)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<Motion>", self.on_mouse_hover)

        self.display_tk_image = None
        self.image_scale = 1.0
        self.original_image_size = (0, 0)
        return panel

    def create_right_panel(self, parent):
        panel = tk.Frame(parent, width=300)
        panel.pack_propagate(False)

        info_frame = tk.LabelFrame(panel, text="图片信息", font=("微软雅黑", 12))
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        self.info_text = tk.Text(info_frame, height=6, font=("微软雅黑", 10), relief=tk.FLAT)
        self.info_text.pack(fill=tk.X, padx=5, pady=5)

        history_frame = tk.LabelFrame(panel, text="操作历史", font=("微软雅黑", 12))
        history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.history_list = tk.Listbox(history_frame, font=("微软雅黑", 9), relief=tk.FLAT, height=8)
        self.history_list.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        preview_frame = tk.LabelFrame(panel, text="预览", font=("微软雅黑", 12))
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.preview_label = tk.Label(preview_frame, text="等待操作...")
        self.preview_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        return panel

    def create_status_bar(self):
        status_bar = tk.Frame(self.root, height=35)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_var = tk.StringVar(value="就绪 - 请打开图片")
        tk.Label(status_bar, textvariable=self.status_var, anchor=tk.W, font=("微软雅黑", 9)).pack(side=tk.LEFT, padx=10, pady=5)
        self.coord_var = tk.StringVar(value="坐标: - , -")
        tk.Label(status_bar, textvariable=self.coord_var, font=("微软雅黑", 9)).pack(side=tk.RIGHT, padx=10, pady=5)

    def _create_tool_btn(self, parent, text, icon, row, col):
        btn = tk.Button(parent, text=f"{icon} {text}", font=("微软雅黑", 10), fg='white',
                        relief=tk.FLAT, width=10, command=lambda: self.select_mode.set(text))
        btn.grid(row=row, column=col, padx=5, pady=5, sticky='ew')
        parent.grid_columnconfigure(col, weight=1)
        return btn

    def _add_sep(self, parent):
        sep = tk.Frame(parent, height=2, bg=self.theme_config["separator"])
        sep.pack(fill=tk.X, padx=10, pady=10)

    def switch_to_erase_mode(self):
        self.current_mode = "erase"
        self.mode_erase_btn.config(bg=self.theme_config["btn_erase"])
        self.mode_modify_btn.config(bg=self.theme_config["btn_default"])
        self.erase_frame.pack(fill=tk.X, padx=10, pady=10)
        self.modify_frame.pack_forget()
        self.status_var.set("抠图/消除模式")

    def switch_to_modify_mode(self):
        self.current_mode = "modify"
        self.mode_modify_btn.config(bg=self.theme_config["btn_modify"])
        self.mode_erase_btn.config(bg=self.theme_config["btn_default"])
        self.modify_frame.pack(fill=tk.X, padx=10, pady=10)
        self.erase_frame.pack_forget()
        self.status_var.set("修改模式（文字/Logo/水印/图案）")

    # ==========================================================
    # 图像操作基础
    # ==========================================================
    def open_image(self, event=None):
        file_path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("所有图片", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.webp"),
                       ("JPEG", "*.jpg *.jpeg"), ("PNG", "*.png"),
                       ("TIFF", "*.tiff *.tif"), ("BMP", "*.bmp"), ("WebP", "*.webp")]
        )
        if not file_path:
            return
        try:
            pil_img = Image.open(file_path).convert("RGB")
            cv_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            self.current_image = cv_img
            self.original_image = cv_img.copy()
            self.mask = np.zeros(cv_img.shape[:2], dtype=np.uint8)
            self.current_file_path = file_path
            self.save_history()
            self.original_image_size = (cv_img.shape[1], cv_img.shape[0])
            self.fit_to_window()
            self.status_var.set(f"已加载：{Path(file_path).name}")
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(tk.END, f"文件名: {Path(file_path).name}\n")
            self.info_text.insert(tk.END, f"尺寸: {cv_img.shape[1]} x {cv_img.shape[0]}\n")
            self.info_text.insert(tk.END, f"大小: {os.path.getsize(file_path) / 1024:.1f} KB\n")
        except Exception as e:
            messagebox.showerror("错误", f"打开图片失败: {str(e)}")

    def display_image(self, img):
        if img is None:
            return
        try:
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            h, w = rgb.shape[:2]
            nw, nh = int(w * self.image_scale), int(h * self.image_scale)
            rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
            self.display_tk_image = ImageTk.PhotoImage(Image.fromarray(rgb))
            self.canvas.itemconfig(self.image_on_canvas, image=self.display_tk_image)
            self.canvas.config(scrollregion=(0, 0, nw, nh))
            self.zoom_label.config(text=f"{int(self.image_scale * 100)}%")
        except:
            pass

    def fit_to_window(self, event=None):
        if self.current_image is None:
            return
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        iw, ih = self.original_image_size
        if cw < 20:
            return
        s = min(cw / iw, ch / ih) * 0.95
        self.image_scale = s
        self.display_image(self.current_image)

    def zoom_in(self, event=None):
        if self.current_image:
            self.image_scale = min(self.image_scale * 1.2, 5)
            self.display_image(self.current_image)

    def zoom_out(self, event=None):
        if self.current_image:
            self.image_scale = max(self.image_scale * 0.8, 0.1)
            self.display_image(self.current_image)

    def original_size(self, event=None):
        if self.current_image:
            self.image_scale = 1.0
            self.display_image(self.current_image)

    def on_mouse_hover(self, e):
        if self.current_image is None:
            return
        ix = int(self.canvas.canvasx(e.x) / self.image_scale)
        iy = int(self.canvas.canvasy(e.y) / self.image_scale)
        h, w = self.current_image.shape[:2]
        if 0 <= ix < w and 0 <= iy < h:
            b, g, r = self.current_image[iy, ix]
            hex_color = f"#{r:02x}{g:02x}{b:02x}"
            if self.picker_active:
                mode_label = "取色" if self.picker_mode == "color" else "测量"
                target_name = {"text": "文字色", "bg": "背景色",
                               "font_size": "字号", "bold": "粗细", "letter_spacing": "字间距"}.get(
                    self.picker_target, self.picker_target or "")
                self.coord_var.set(f"{mode_label}中 [{target_name}]: {hex_color} (点击确认)")
                # 更新放大镜（用显示图像的缩放版本 + 原始图像精确取色）
                scaled_img = self._get_scaled_display_image()
                if self.magnifier and scaled_img is not None:
                    self.magnifier.update_at(e.x, e.y, ix, iy, scaled_img, orig_image=self.current_image)
            else:
                self.coord_var.set(f"坐标: {ix},{iy} | 颜色: {hex_color}")
        else:
            self.coord_var.set(f"坐标: {ix},{iy}")

    def _get_scaled_display_image(self):
        """获取当前显示在画布上的缩放图像（用于取色器）"""
        if self.current_image is None:
            return None
        try:
            rgb = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2RGB)
            nw, nh = int(rgb.shape[1] * self.image_scale), int(rgb.shape[0] * self.image_scale)
            return cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
        except:
            return self.current_image

    def on_mouse_down(self, e):
        if self.current_image is None:
            return
        ix = int(self.canvas.canvasx(e.x) / self.image_scale)
        iy = int(self.canvas.canvasy(e.y) / self.image_scale)

        # 取色 / 测量模式：点击确认
        if self.picker_active:
            self._handle_picker_click(ix, iy)
            return

        self.selection_start = (ix, iy)

    def _handle_picker_click(self, ix, iy):
        """处理取色器/测量器的点击事件。ix/iy 是原始图像像素坐标。"""
        if self.current_image is None:
            return
        h, w = self.current_image.shape[:2]
        if not (0 <= ix < w and 0 <= iy < h):
            return

        # 直接从原始图像取色（最准确）
        b, g, r = self.current_image[iy, ix]
        hex_color = f"#{r:02x}{g:02x}{b:02x}"

        if self.picker_mode == "color":
            self._apply_picked_color(hex_color)
            self._exit_picker_mode()
            self.status_var.set(f"✅ 取色完成: {hex_color}")
        elif self.picker_mode == "property":
            # 从原始图像分析属性
            result = self._analyze_property_at_orig(ix, iy)
            self._apply_measured_property(result)
            self._exit_picker_mode()
            # 显示测量结果
            target_names = {"font_size": "字号", "bold": "粗细", "letter_spacing": "字间距"}
            prop_names = {"font_size": "font_size", "bold": "bold", "letter_spacing": "letter_spacing"}
            target = self.picker_target
            if target and result and prop_names.get(target) in result:
                val = result[prop_names[target]]
                if target == "bold":
                    self.status_var.set(f"✅ {target_names[target]}测量完成: {'粗体' if val else '常规'}")
                else:
                    self.status_var.set(f"✅ {target_names[target]}测量完成: {val}")
            else:
                self.status_var.set(f"⚠️ 无法测量{target_names.get(target,'')}")

    def on_mouse_move(self, e):
        if self.current_image is None or self.selection_start is None:
            return
        if self.select_mode.get() != "框选":
            return
        ix = int(self.canvas.canvasx(e.x) / self.image_scale)
        iy = int(self.canvas.canvasy(e.y) / self.image_scale)
        prev = self.current_image.copy()
        cv2.rectangle(prev, self.selection_start, (ix, iy), (0, 255, 0), 2)
        self.display_image(prev)

    def on_mouse_up(self, e):
        if self.current_image is None or self.selection_start is None:
            self.selection_start = None
            return
        x1, y1 = self.selection_start
        x2 = int(self.canvas.canvasx(e.x) / self.image_scale)
        y2 = int(self.canvas.canvasy(e.y) / self.image_scale)
        x1, x2 = sorted([x1, x2])
        y1, y2 = sorted([y1, y2])
        x1 = max(0, x1)
        y1 = max(0, y1)
        x2 = min(self.current_image.shape[1], x2)
        y2 = min(self.current_image.shape[0], y2)
        self.selection_rect = (x1, y1, x2, y2)

        if x2 > x1 and y2 > y1:
            self.selected_element = self.current_image[y1:y2, x1:x2].copy()
            if self.current_mode == "modify":
                self.auto_analyze_element()

        prev = self.current_image.copy()
        cv2.rectangle(prev, (x1, y1), (x2, y2), (0, 255, 0), 2)
        self.display_image(prev)
        self.selection_start = None

    def save_history(self):
        if self.current_image is not None:
            self.edit_history.append(self.current_image.copy())
            if len(self.edit_history) > 20:
                self.edit_history.pop(0)

    def undo(self, event=None):
        if len(self.edit_history) > 1:
            self.edit_history.pop()
            self.current_image = self.edit_history[-1].copy()
            self.display_image(self.current_image)
            self.status_var.set("已撤销")
        else:
            messagebox.showinfo("提示", "无撤销操作")

    def reset(self, event=None):
        if self.original_image is not None:
            self.current_image = self.original_image.copy()
            self.display_image(self.current_image)
            self.status_var.set("已重置")

    def start_erase(self):
        if self.current_image is None or self.selection_rect is None:
            messagebox.showwarning("提示", "请先框选要消除的区域")
            return
        x1, y1, x2, y2 = self.selection_rect
        self.save_history()
        m = np.zeros(self.current_image.shape[:2], dtype=np.uint8)
        m[y1:y2, x1:x2] = 255
        res = cv2.inpaint(self.current_image, m, self.radius.get(), cv2.INPAINT_TELEA)
        self.current_image = res
        self.display_image(res)
        self.update_preview(res[y1:y2, x1:x2])
        self.status_var.set("消除完成")

    def update_preview(self, img):
        try:
            h, w = img.shape[:2]
            max_size = 220
            scale = min(max_size / w, max_size / h) if w > 0 and h > 0 else 1
            nw, nh = int(w * scale), int(h * scale)
            if nw < 1 or nh < 1:
                return
            simg = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
            simg = cv2.cvtColor(simg, cv2.COLOR_BGR2RGB)
            pimg = ImageTk.PhotoImage(Image.fromarray(simg))
            self.preview_label.config(image=pimg, text="")
            self.preview_label.image = pimg
        except:
            self.preview_label.config(text="预览正常")

    def add_history(self, msg):
        t = datetime.now().strftime("%H:%M:%S")
        self.history_list.insert(tk.END, f"[{t}] {msg}")
        self.history_list.see(tk.END)

    # ==========================================================
    # 取色器 / 属性测量器（核心修复）
    # ==========================================================

    def _enter_color_picker_mode(self, target):
        """
        进入取色模式（PPT风格悬浮放大镜）。
        target = "text" 或 "bg"，取色后写入对应颜色变量。
        不阻塞对话框，只激活画布上的取色层。
        """
        self.picker_active = True
        self.picker_mode = "color"
        self.picker_target = target
        self.canvas.config(cursor="crosshair")

        target_name = {"text": "文字颜色", "bg": "背景颜色"}.get(target, target)
        self.status_var.set(f"🖱 取色模式 [{target_name}] - 在图像上点击取色，ESC取消")
        self.coord_var.set(f"取色中 [{target_name}] ... (点击图像或按 ESC)")

        # 打开悬浮放大镜（PPT风格）
        self._open_magnifier("color", target)

    def _enter_property_picker_mode(self, target):
        """
        进入属性测量模式（带放大镜辅助选择，但测量真实大小）。
        target = "font_size" | "bold" | "letter_spacing"
        放大镜帮助看清细节，测量结果自动换算为真实字体大小。
        """
        self.picker_active = True
        self.picker_mode = "property"
        self.picker_target = target
        self.canvas.config(cursor="crosshair")

        target_names = {"font_size": "字号", "bold": "粗细", "letter_spacing": "字间距"}
        self.status_var.set(f"✏️ 测量模式 [{target_names.get(target,'')}] - 放大镜辅助，点击测量真实大小，ESC取消")
        self.coord_var.set(f"测量中 [{target_names.get(target,'')}] ... (点击图像或按 ESC)")

        # 打开悬浮放大镜辅助选择
        self._open_magnifier("property", target)

    def _open_magnifier(self, mode, target):
        """打开悬浮放大镜窗口"""
        # 先关闭旧的
        self._close_magnifier()
        self.magnifier = PPTMagnifier(self.root, mode=mode, target=target)

    def _close_magnifier(self):
        """关闭悬浮放大镜窗口"""
        if self.magnifier:
            try:
                self.magnifier.close()
            except:
                pass
            self.magnifier = None

    def _exit_picker_mode(self):
        """退出取色/测量模式"""
        self.picker_active = False
        self.picker_mode = None
        self.picker_target = None
        self.canvas.config(cursor="")
        self._close_magnifier()
        if self.current_image is not None:
            self.coord_var.set("就绪")
        self.status_var.set("就绪")

    def _analyze_property_at_orig(self, img_x, img_y):
        """从原始图像分析文字属性（比缩放图更准确）"""
        img_cv = self.current_image
        if img_cv is None:
            return {}
        h, w = img_cv.shape[:2]
        roi_r = 50
        x1 = max(0, img_x - roi_r)
        y1 = max(0, img_y - roi_r)
        x2 = min(w, img_x + roi_r)
        y2 = min(h, img_y + roi_r)
        roi = img_cv[y1:y2, x1:x2]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        target = self.picker_target

        if target == "font_size":
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                largest = max(contours, key=cv2.contourArea)
                _, _, _, ch = cv2.boundingRect(largest)
                # 调整系数：从 0.82 改为 0.65，解决测量值偏大的问题
                est = max(8, min(120, int(ch * 0.65)))
                return {"font_size": est}
            return {"font_size": 36}

        elif target == "bold":
            white_ratio = np.sum(binary > 0) / max(1, binary.size)
            is_bold = white_ratio > 0.28
            return {"bold": is_bold}

        elif target == "letter_spacing":
            # 改进的字间距测量：找字符间的低谷区域
            h_proj = np.sum(binary > 0, axis=0)
            # 归一化
            if h_proj.max() > 0:
                h_proj_norm = h_proj / h_proj.max()
            else:
                return {"letter_spacing": 0}
            # 找投影值低于阈值的区域（字符间隔）
            threshold = 0.15  # 低于最大值的15%认为是间隔
            gaps = np.where(h_proj_norm < threshold)[0]
            if len(gaps) > 2:
                gap_lengths = np.diff(gaps)
                # 过滤掉字符内部的间隙（太小）和边缘（太大）
                good = gap_lengths[(gap_lengths > 2) & (gap_lengths < 50)]
                if len(good) > 0:
                    avg_gap = np.median(good)
                    # 转换为字间距值（0-20范围）
                    est = min(20, max(0, int(avg_gap * 0.8)))
                    return {"letter_spacing": est}
            return {"letter_spacing": 0}

        return {}

    def _analyze_property_in_selection(self, target):
        """从已选择的区域分析文字属性（更准确）"""
        if self.current_image is None or self.selection_rect is None:
            return {}

        x1, y1, x2, y2 = self.selection_rect
        # 确保坐标有效
        h, w = self.current_image.shape[:2]
        x1, x2 = max(0, x1), min(w, x2)
        y1, y2 = max(0, y1), min(h, y2)

        if x2 <= x1 or y2 <= y1:
            return {}

        roi = self.current_image[y1:y2, x1:x2]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        if target == "font_size":
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                # 取所有轮廓高度的中位数（更稳定）
                heights = []
                for cnt in contours:
                    _, _, _, ch = cv2.boundingRect(cnt)
                    if ch > 5:  # 过滤噪声
                        heights.append(ch)
                if heights:
                    median_h = np.median(heights)
                    est = max(8, min(120, int(median_h * 0.85)))
                    return {"font_size": int(est)}
            return {"font_size": 36}

        elif target == "bold":
            # 计算白色像素比例（文字区域）
            white_ratio = np.sum(binary > 0) / max(1, binary.size)
            # 阈值调整：0.3 以上认为是粗体
            is_bold = white_ratio > 0.30
            return {"bold": bool(is_bold)}

        elif target == "letter_spacing":
            h_proj = np.sum(binary > 0, axis=0)
            gaps = np.where(h_proj == 0)[0]
            if len(gaps) > 2:
                gap_lengths = np.diff(gaps)
                good = gap_lengths[gap_lengths > 1]
                if len(good) > 0:
                    avg_gap = np.median(good)
                    est = min(20, max(0, int(avg_gap * 0.5)))
                    return {"letter_spacing": int(est)}
            return {"letter_spacing": 0}

        return {}

    def _apply_picked_color(self, hex_color):
        """取色成功后应用颜色到目标变量"""
        if self.picker_target == "text":
            self.text_color_var.set(hex_color)
            self.color_preview_lbl.config(bg=hex_color)
            self.color_hex_lbl.config(text=hex_color)
            self._update_text_preview()
            self.status_var.set(f"✅ 文字颜色已取: {hex_color}")
        elif self.picker_target == "bg":
            self.bg_color_var.set(hex_color)
            self.bg_preview_lbl.config(bg=hex_color)
            self.bg_hex_lbl.config(text=hex_color)
            self._update_text_preview()
            self.status_var.set(f"✅ 背景颜色已取: {hex_color}")

    def _apply_measured_property(self, result):
        """测量成功后应用测量结果到对应变量"""
        if isinstance(result, dict):
            if "font_size" in result:
                self.font_size_var.set(int(result["font_size"]))
                self._update_text_preview()
                self.status_var.set(f"✅ 字号已测量: {result['font_size']} px")
            elif "bold" in result:
                # 转换 numpy.bool_ 为 Python bool
                self.bold_var.set(bool(result["bold"]))
                self._update_text_preview()
                self.status_var.set(f"✅ 粗细已测量: {'粗体' if result['bold'] else '常规'}")
            elif "letter_spacing" in result:
                self.letter_spacing_var.set(int(result["letter_spacing"]))
                self._update_letter_spacing_label()
                self._update_text_preview()
                self.status_var.set(f"✅ 字间距已测量: {result['letter_spacing']} px")

    # ==========================================================
    # AI精准分析所有元素类型（保留原实现）
    # ==========================================================
    def auto_analyze_element(self):
        """对框选区域进行AI精准分析，识别元素类型并提取关键属性"""
        if self.selected_element is None:
            self.analyze_result.delete(1.0, tk.END)
            self.analyze_result.insert(tk.END, "请先框选要分析的元素区域")
            return

        try:
            roi = self.selected_element
            h, w = roi.shape[:2]
            hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            h_channel, s_channel, v_channel = cv2.split(hsv)

            text_score = 0
            contrast = np.std(gray)
            if contrast > 60:
                text_score += 2
            gray_unique = len(np.unique(gray // 16))
            if gray_unique < 12:
                text_score += 1
            aspect = w / h if h > 0 else 1
            if 1.5 < aspect < 10:
                text_score += 1
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / (w * h)
            if 0.05 < edge_density < 0.5:
                text_score += 1

            logo_score = 0
            sat_mean = np.mean(s_channel)
            if sat_mean > 50:
                logo_score += 2
            unique_colors = len(np.unique(roi.reshape(-1, 3) // 16, axis=0))
            if unique_colors > 15:
                logo_score += 1
            if 0.3 < edge_density < 0.8:
                logo_score += 1

            watermark_score = 0
            v_mean = np.mean(v_channel)
            if v_mean > 180:
                watermark_score += 2
            if sat_mean < 30:
                watermark_score += 1
            unique_colors_w = len(np.unique(roi.reshape(-1, 3) // 32, axis=0))
            if unique_colors_w < 30:
                watermark_score += 1

            pattern_score = 0
            if 0.2 < edge_density < 0.7:
                pattern_score += 2
            if 5 < unique_colors < 50:
                pattern_score += 1

            scores = {"文字": text_score, "Logo": logo_score, "水印": watermark_score, "图案": pattern_score}
            self.ai_detected_type = max(scores, key=scores.get)
            user_choice = self.element_type_var.get()
            if user_choice in scores:
                self.ai_detected_type = user_choice

            self._analyze_by_type(roi, gray, hsv, w, h)

            self.analyze_result.delete(1.0, tk.END)
            self.analyze_result.insert(tk.END, f"✅ AI分析完成：\n")
            self.analyze_result.insert(tk.END, f"检测类型: {self.ai_detected_type}\n")
            self.analyze_result.insert(tk.END, f"区域尺寸: {w}x{h} 像素\n")
            self.analyze_result.insert(tk.END, f"背景色: {self.ai_bg_color}\n")
            if self.ai_detected_type == "文字":
                self.analyze_result.insert(tk.END, f"文字颜色: {self.ai_text_color}\n")
                self.analyze_result.insert(tk.END, f"推荐字号: {self.ai_font_size}\n")
                self.analyze_result.insert(tk.END, f"推荐字体: {self.ai_font_name}\n")
            elif self.ai_detected_type in ("Logo", "图案"):
                h_min, h_max = self.ai_hue_range
                s_min, s_max = self.ai_sat_range
                self.analyze_result.insert(tk.END, f"色调范围: H[{h_min}-{h_max}]\n")
                self.analyze_result.insert(tk.END, f"饱和度: S[{s_min}-{s_max}]\n")
            elif self.ai_detected_type == "水印":
                self.analyze_result.insert(tk.END, f"水印特征: 低饱和度高明度\n")

            self.status_var.set(f"AI分析完成：{self.ai_detected_type}，可进行修改")
            self.add_history(f"AI分析元素：{self.ai_detected_type} {w}x{h}")

        except Exception as e:
            self.analyze_result.delete(1.0, tk.END)
            self.analyze_result.insert(tk.END, f"分析异常: {str(e)[:40]}\n")
            self.analyze_result.insert(tk.END, "请框选更小区域重试")
            self.ai_detected_type = "文字"
            self.ai_text_color = "#000000"
            self.ai_font_size = 36
            self.ai_font_name = "微软雅黑"
            traceback.print_exc()

    def _analyze_by_type(self, roi, gray, hsv, w, h):
        """根据元素类型精准提取属性"""
        h_s, s_s, v_s = cv2.split(hsv)
        roi_rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
        bg_bgr = kmeans_dominant_color(roi, k=3)
        self.ai_bg_color = f"#{bg_bgr[2]:02x}{bg_bgr[1]:02x}{bg_bgr[0]:02x}"

        if self.ai_detected_type == "文字":
            _, text_mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            kernel = np.ones((3, 3), np.uint8)
            text_mask = cv2.morphologyEx(text_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
            text_mask = cv2.dilate(text_mask, kernel, iterations=1)

            row_profile = np.sum(text_mask > 0, axis=1)
            nonzero_rows = np.where(row_profile > text_mask.shape[1] * 0.05)[0]
            if len(nonzero_rows) > 3:
                text_top = nonzero_rows[0]
                text_bottom = nonzero_rows[-1]
                text_pixel_height = text_bottom - text_top + 1
            else:
                text_pixel_height = h

            col_profile = np.sum(text_mask > 0, axis=0)
            nonzero_cols = np.where(col_profile > text_mask.shape[0] * 0.05)[0]
            if len(nonzero_cols) > 3:
                text_pixel_width = nonzero_cols[-1] - nonzero_cols[0] + 1
            else:
                text_pixel_width = w

            text_roi = text_mask[
                max(0, text_top - 2):min(h, text_bottom + 3),
                max(0, nonzero_cols[0] - 2 if len(nonzero_cols) > 0 else 0):min(w, nonzero_cols[-1] + 3 if len(nonzero_cols) > 0 else w)
            ]
            text_h_t, text_w_t = text_roi.shape[:2]

            v_text = v_s[max(0, text_top):min(h, text_bottom),
                         max(0, nonzero_cols[0] if len(nonzero_cols) > 0 else 0):min(w, nonzero_cols[-1] + 1 if len(nonzero_cols) > 0 else w)]
            stroke_variation = float(np.std(v_text)) if v_text.size > 0 else 0.0
            aspect_actual = text_pixel_width / max(1, text_pixel_height)

            is_high_stroke = (stroke_variation / 255.0) > 0.12 and text_pixel_height > 20

            mid_v = v_text[text_h_t // 4:3 * text_h_t // 4, :] if text_h_t > 4 else v_text
            left_v = v_text[:, :max(1, text_w_t // 4)] if text_w_t > 4 else v_text[:, :]
            right_v = v_text[:, -max(1, text_w_t // 4):] if text_w_t > 4 else v_text[:, -1:]
            lr_diff = float(abs(np.mean(left_v) - np.mean(right_v))) / 255.0
            is_hook_stroke = lr_diff > 0.08 and is_high_stroke

            is_heavy_uniform = (stroke_variation / 255.0) > 0.06 and (stroke_variation / 255.0) < 0.15
            is_light = (stroke_variation / 255.0) < 0.08

            if is_hook_stroke and text_pixel_height > 20:
                self.ai_font_name = "楷体"
                cap_ratio = 0.68
            elif is_high_stroke and is_heavy_uniform:
                self.ai_font_name = "黑体"
                cap_ratio = 0.75
            elif is_light and text_pixel_height > 18:
                self.ai_font_name = "宋体"
                cap_ratio = 0.68
            elif aspect_actual > 2.5:
                self.ai_font_name = "微软雅黑"
                cap_ratio = 0.72
            else:
                self.ai_font_name = "微软雅黑"
                cap_ratio = 0.72

            min_h = 8
            if text_pixel_height >= min_h:
                estimated_size = int(round(text_pixel_height / cap_ratio))
                self.ai_font_size = max(8, min(120, estimated_size))
            else:
                self.ai_font_size = max(8, min(72, int(text_pixel_height * 1.4)))

            self._estimated_char_width = int(round(text_pixel_height * cap_ratio))

            centers_bgr = kmeans_dominant_color(roi, k=4)
            bg_brightness = (float(bg_bgr[0]) + float(bg_bgr[1]) + float(bg_bgr[2])) / 3.0
            r, g, b = int(centers_bgr[2]), int(centers_bgr[1]), int(centers_bgr[0])
            text_brightness = (float(r) + float(g) + float(b)) / 3.0
            if abs(text_brightness - bg_brightness) > 25:
                self.ai_text_color = f"#{r:02x}{g:02x}{b:02x}"
            else:
                self.ai_text_color = "#000000" if bg_brightness > 128 else "#FFFFFF"

            self.ai_hue_range = (int(np.min(h_s)), int(np.max(h_s)))
            self.ai_sat_range = (int(np.min(s_s)), int(np.max(s_s)))
            self.ai_val_range = (int(np.min(v_s)), int(np.max(v_s)))

        elif self.ai_detected_type in ("Logo", "图案"):
            self.ai_hue_range = (int(np.min(h_s)), int(np.max(h_s)))
            self.ai_sat_range = (int(np.min(s_s)), int(np.max(s_s)))
            self.ai_val_range = (int(np.min(v_s)), int(np.max(v_s)))
            self.ai_text_color = self.ai_bg_color

        elif self.ai_detected_type == "水印":
            _, bright_mask = cv2.threshold(v_s, 180, 255, cv2.THRESH_BINARY)
            if np.sum(bright_mask > 0) > 0:
                water_bgr = kmeans_dominant_color(roi, k=3)
                self.ai_text_color = f"#{water_bgr[2]:02x}{water_bgr[1]:02x}{water_bgr[0]:02x}"
            else:
                self.ai_text_color = "#CCCCCC"
            self.ai_hue_range = (0, 180)
            self.ai_sat_range = (0, 30)
            self.ai_val_range = (180, 255)

    # ==========================================================
    # 元素修改对话框
    # ==========================================================
    def open_modify_dialog(self):
        """根据元素类型打开对应的修改对话框"""
        if self.selected_element is None or self.selection_rect is None:
            messagebox.showwarning("提示", "请先框选要修改的元素区域")
            return

        elem_type = self.element_type_var.get()
        if elem_type == "文字":
            self._open_text_dialog()
        elif elem_type == "Logo":
            self._open_logo_dialog()
        elif elem_type == "水印":
            self._open_watermark_dialog()
        elif elem_type == "图案":
            self._open_pattern_dialog()

    # ---------- 文字修改对话框 ----------
    def _open_text_dialog(self):
        """文字修改对话框 - 支持取色器和测量器的悬浮放大镜"""
        d = tk.Toplevel(self.root)
        d.title("AI智能文字修改")
        d.geometry("720x880")
        d.transient(self.root)
        # 注意：不使用 grab_set()，以便用户可以点击主画布进行取色/测量
        d.configure(bg=self.theme_config["bg_main"])
        d.resizable(True, True)
        d.minsize(650, 700)

        outer = tk.Frame(d, bg=self.theme_config["bg_main"])
        outer.pack(fill=tk.BOTH, expand=True)

        scroll_canvas = tk.Canvas(outer, bg=self.theme_config["bg_canvas"], highlightthickness=0)
        scr_v = tk.Scrollbar(outer, orient=tk.VERTICAL, command=scroll_canvas.yview)
        scroll_canvas.configure(yscrollcommand=scr_v.set)
        scr_v.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        content = tk.Frame(scroll_canvas, bg=self.theme_config["bg_main"])
        scroll_canvas.create_window((0, 0), window=content, anchor=tk.NW)

        def on_config(e):
            scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))

        content.bind("<<LayoutChanged>>", on_config)
        content.after(100, on_config, None)

        tk.Label(content, text="AI智能文字修改",
                 font=("微软雅黑", 18, "bold"),
                 bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"]).pack(pady=(10, 5))

        # 提示信息
        tip_lbl = tk.Label(content,
            text="💡 取色器/测量器：在主画布图像上点击即可取色/测量，无需在对话框内操作",
            font=("微软雅黑", 9), bg=self.theme_config["bg_main"], fg="#4CAF50", anchor=tk.W)
        tip_lbl.pack(fill=tk.X, padx=20, pady=(0, 5))

        tk.Label(content, text="新文字内容:",
                 bg=self.theme_config["bg_main"],
                 fg=self.theme_config["fg_normal"], font=("微软雅黑", 11),
                 anchor=tk.W).pack(fill=tk.X, padx=20)
        # 使用实例变量（已在 __init__ 中创建），避免 shadow - 只更新值
        self.text_color_var.set(self.ai_text_color)
        self.bg_color_var.set(self.ai_bg_color)
        self.new_text_var.set("部门")
        te = tk.Entry(content, textvariable=self.new_text_var,
                      font=("微软雅黑", 15),
                      bg=self.theme_config["bg_text"], fg=self.theme_config["fg_normal"],
                      relief=tk.FLAT, insertbackground=self.theme_config["fg_normal"])
        te.pack(fill=tk.X, padx=20, pady=(5, 10))
        te.focus()
        te.select_range(0, tk.END)

        # 样式设置框
        sf = tk.LabelFrame(content, text="样式设置（AI已自动匹配，可手动调整）",
                         font=("微软雅黑", 11),
                         bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"])
        sf.pack(fill=tk.X, padx=20, pady=8)

        # 字体
        r1 = tk.Frame(sf, bg=self.theme_config["bg_main"])
        r1.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(r1, text="字体:", bg=self.theme_config["bg_main"], width=7,
                 fg=self.theme_config["fg_normal"]).pack(side=tk.LEFT)
        # 使用实例变量，避免 shadow
        self.font_name_var.set(self.ai_font_name)
        cb = ttk.Combobox(r1, textvariable=self.font_name_var,
                          values=FONT_LIST, state="readonly")
        cb.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)

        # 使用实例变量，避免 shadow
        self.bold_var.set(False)
        tk.Checkbutton(r1, text="粗体", variable=self.bold_var,
                        bg=self.theme_config["bg_main"],
                        fg=self.theme_config["fg_normal_ck"],
                        selectcolor=self.theme_config["check_select"]).pack(side=tk.LEFT, padx=5)
        tk.Button(r1, text="✏️ 测量", bg='#FF9800', fg='white', width=7,
                  relief=tk.RAISED, command=lambda: self._enter_property_picker_mode("bold")).pack(side=tk.LEFT, padx=4)

        # 字号
        r2 = tk.Frame(sf, bg=self.theme_config["bg_main"])
        r2.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(r2, text="字号:", bg=self.theme_config["bg_main"], width=7,
                 fg=self.theme_config["fg_normal"]).pack(side=tk.LEFT)
        # 使用实例变量，避免 shadow
        self.font_size_var.set(self.ai_font_size)
        tk.Scale(r2, from_=8, to=120, variable=self.font_size_var,
                 orient=tk.HORIZONTAL, bg=self.theme_config["bg_main"],
                 fg=self.theme_config["fg_normal"]).pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        tk.Button(r2, text="✏️ 测量", bg='#FF9800', fg='white', width=7,
                  relief=tk.RAISED, command=lambda: self._enter_property_picker_mode("font_size")).pack(side=tk.LEFT, padx=4)

        # 字间距
        r2b = tk.Frame(sf, bg=self.theme_config["bg_main"])
        r2b.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(r2b, text="字间距:", bg=self.theme_config["bg_main"], width=7,
                 fg=self.theme_config["fg_normal"]).pack(side=tk.LEFT)
        ls_init = self.text_style_memory["letter_spacing"] or 0
        # 使用实例变量，避免 shadow
        self.letter_spacing_var.set(ls_init)

        # 微调按钮区域
        ls_ctrl = tk.Frame(r2b, bg=self.theme_config["bg_main"])
        ls_ctrl.pack(side=tk.LEFT, padx=2)
        tk.Button(ls_ctrl, text="−", bg='#607d8b', fg='white', width=2,
                  relief=tk.RAISED, command=lambda: self._adjust_letter_spacing(-1)).pack(side=tk.LEFT)
        tk.Button(ls_ctrl, text="+", bg='#607d8b', fg='white', width=2,
                  relief=tk.RAISED, command=lambda: self._adjust_letter_spacing(1)).pack(side=tk.LEFT, padx=2)

        tk.Scale(r2b, from_=0, to=20, variable=self.letter_spacing_var,
                 orient=tk.HORIZONTAL, bg=self.theme_config["bg_main"],
                 fg=self.theme_config["fg_normal"]).pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        tk.Button(r2b, text="✏️ 测量", bg='#FF9800', fg='white', width=7,
                  relief=tk.RAISED, command=lambda: self._enter_property_picker_mode("letter_spacing")).pack(side=tk.LEFT, padx=4)
        self.letter_spacing_lbl = tk.Label(r2b, text=f"{ls_init} px",
                 bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"])
        self.letter_spacing_lbl.pack(side=tk.LEFT)
        self.letter_spacing_var.trace('w', lambda *a: self._update_letter_spacing_label())

        # 文字颜色
        r3 = tk.Frame(sf, bg=self.theme_config["bg_main"])
        r3.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(r3, text="颜色:", bg=self.theme_config["bg_main"], width=7,
                 fg=self.theme_config["fg_normal"]).pack(side=tk.LEFT)
        tk.Button(r3, text="🎨 选择颜色", bg='#2196F3', fg='white',
                  relief=tk.RAISED, command=self._choose_color_text).pack(side=tk.LEFT, padx=4)
        tk.Button(r3, text="💧 取色器", bg='#9C27B0', fg='white',
                  relief=tk.RAISED, command=lambda: self._enter_color_picker_mode("text")).pack(side=tk.LEFT, padx=4)
        self.color_preview_lbl = tk.Label(r3, text="  ", bg=self.ai_text_color,
                                        width=4, relief=tk.RAISED)
        self.color_preview_lbl.pack(side=tk.LEFT)
        self.color_hex_lbl = tk.Label(r3, text=self.ai_text_color,
                                       bg=self.theme_config["bg_main"], font=("Consolas", 9),
                                       fg=self.theme_config["fg_normal"])
        self.color_hex_lbl.pack(side=tk.LEFT, padx=5)

        # 背景色
        r4 = tk.Frame(sf, bg=self.theme_config["bg_main"])
        r4.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(r4, text="背景:", bg=self.theme_config["bg_main"], width=7,
                 fg=self.theme_config["fg_normal"]).pack(side=tk.LEFT)
        tk.Button(r4, text="🎨 选择背景", bg='#607d8b', fg='white',
                  relief=tk.RAISED, command=self._choose_bg_color).pack(side=tk.LEFT, padx=4)
        tk.Button(r4, text="💧 取色器", bg='#9C27B0', fg='white',
                  relief=tk.RAISED, command=lambda: self._enter_color_picker_mode("bg")).pack(side=tk.LEFT, padx=4)
        self.bg_preview_lbl = tk.Label(r4, text="  ", bg=self.ai_bg_color, width=4, relief=tk.RAISED)
        self.bg_preview_lbl.pack(side=tk.LEFT)
        self.bg_hex_lbl = tk.Label(r4, text=self.ai_bg_color,
                                     bg=self.theme_config["bg_main"], font=("Consolas", 9),
                                     fg=self.theme_config["fg_normal"])
        self.bg_hex_lbl.pack(side=tk.LEFT, padx=5)

        # 智能融合选项
        ai_opts = tk.LabelFrame(content,
                             text="智能融合选项（调整可打链接）",
                             font=("微软雅黑", 10),
                             bg=self.theme_config["bg_main"],
                             fg=self.theme_config["fg_normal"])
        ai_opts.pack(fill=tk.X, padx=20, pady=6)

        ai_auto = self.text_style_memory['ai_auto_color']
        self.ai_auto_color_var = tk.BooleanVar(value=ai_auto)
        ai_feather = self.text_style_memory['ai_feather']
        self.ai_feather_var = tk.BooleanVar(value=ai_feather)
        ai_match_bg = self.text_style_memory['ai_match_bg']
        self.ai_match_bg_var = tk.BooleanVar(value=ai_match_bg)

        tk.Checkbutton(ai_opts,
                         text="第一方案着色：AI自动匹配文字颜色（推荐）",
                         variable=self.ai_auto_color_var,
                         bg=self.theme_config["bg_main"],
                         fg=self.theme_config["fg_normal_ck"],
                         selectcolor=self.theme_config["check_select"],
                         command=self._on_auto_color_toggle).pack(anchor=tk.W, padx=10, pady=2)

        tk.Checkbutton(ai_opts,
                         text="第二方案应合：边缘羽化融合（无生硬边界）",
                         variable=self.ai_feather_var,
                         bg=self.theme_config["bg_main"],
                         fg=self.theme_config["fg_normal_ck"],
                         selectcolor=self.theme_config["check_select"]).pack(anchor=tk.W, padx=10, pady=2)

        tk.Checkbutton(ai_opts,
                         text="第三方案背景：匹配背景纹理（inpaint背景重建）",
                         variable=self.ai_match_bg_var,
                         bg=self.theme_config["bg_main"],
                         fg=self.theme_config["fg_normal_ck"],
                         selectcolor=self.theme_config["check_select"]).pack(anchor=tk.W, padx=10, pady=2)

        # 实时预览区
        pv = tk.LabelFrame(content, text="实时预览",
                          font=("微软雅黑", 11),
                          bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"])
        pv.pack(fill=tk.BOTH, padx=20, pady=8)
        self.live_preview_lbl = tk.Label(pv, bg=self.theme_config["bg_text"],
                                         fg=self.theme_config["fg_normal"])
        self.live_preview_lbl.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 绑定实时更新
        te.bind('<KeyRelease>', lambda e: self._update_text_preview())
        self.font_size_var.trace('w', lambda *a: self._update_text_preview())
        self.font_name_var.trace('w', lambda *a: self._update_text_preview())
        self.bold_var.trace('w', lambda *a: self._update_text_preview())
        self.letter_spacing_var.trace('w', lambda *a: self._update_text_preview())
        self.text_color_var.trace('w', lambda *a: self._update_text_preview())
        self.bg_color_var.trace('w', lambda *a: self._update_text_preview())
        self._update_text_preview()
        content.event_generate("<<LayoutChanged>>")

        def on_key(e):
            content.after(50, self._update_text_preview)
        te.bind('<KeyRelease>', on_key)

        # ESC 键：退出取色/测量模式
        def on_dialog_esc(e):
            if self.picker_active:
                self._exit_picker_mode()
        d.bind('<Escape>', on_dialog_esc)
        # 主窗口 ESC 也退出
        self.root.bind('<Escape>', lambda e: self._exit_picker_mode() if self.picker_active else None)

        # 按钮框
        btn_outer = tk.Frame(d, bg=self.theme_config["bg_main"])
        btn_outer.pack(fill=tk.X, pady=8, padx=20, side=tk.BOTTOM)

        def do_apply():
            self._exit_picker_mode()
            self._apply_text_modify_final(d)

        tk.Button(btn_outer, text="✅ 确认修改（AI精准融合）",
                 font=("微软雅黑", 14, "bold"),
                 bg='#4CAF50', fg='white', relief=tk.RAISED, height=2,
                 command=do_apply).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        tk.Button(btn_outer, text="❌ 取消",
                 font=("微软雅黑", 13),
                 bg='#f44336', fg='white', relief=tk.RAISED, height=2,
                 command=lambda: [self._exit_picker_mode(), d.destroy()]).pack(side=tk.LEFT, fill=tk.X, expand=True)

        def scroll_refresh(*a):
            content.update_idletasks()
            scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))
        content.bind("<<LayoutChanged>>", scroll_refresh)
        content.after(200, scroll_refresh)

        self.picker_dialog_ref = d

    def _choose_color_text(self):
        c = colorchooser.askcolor(title="选择文字颜色", initialcolor=self.text_color_var.get())
        if c[0]:
            self.text_color_var.set(c[1])
            self.color_preview_lbl.config(bg=c[1])
            self.color_hex_lbl.config(text=c[1])
            self._update_text_preview()

    def _choose_bg_color(self):
        c = colorchooser.askcolor(title="选择背景色", initialcolor=self.bg_color_var.get())
        if c[0]:
            self.bg_color_var.set(c[1])
            self.bg_preview_lbl.config(bg=c[1])
            self.bg_hex_lbl.config(text=c[1])
            self._update_text_preview()

    def _on_auto_color_toggle(self):
        """AI自动颜色开关：开启时从AI分析结果恢复颜色"""
        if self.ai_auto_color_var.get():
            self.text_color_var.set(self.ai_text_color)
            self.bg_color_var.set(self.ai_bg_color)
            self.color_preview_lbl.config(bg=self.ai_text_color)
            self.bg_preview_lbl.config(bg=self.ai_bg_color)
            self.color_hex_lbl.config(text=self.ai_text_color)
            self.bg_hex_lbl.config(text=self.ai_bg_color)
        self._update_text_preview()

    def _update_letter_spacing_label(self):
        """更新字间距数值显示"""
        try:
            val = self.letter_spacing_var.get()
            self.letter_spacing_lbl.config(text=f"{val} px")
        except:
            pass

    def _adjust_letter_spacing(self, delta):
        """微调字间距 +/- 1"""
        try:
            current = self.letter_spacing_var.get()
            new_val = max(0, min(20, current + delta))
            self.letter_spacing_var.set(new_val)
        except:
            pass

    def _update_text_preview(self):
        """更新文字预览"""
        # 检查控件是否还存在（对话框可能已关闭）
        try:
            self.live_preview_lbl.winfo_exists()
        except (tk.TclError, AttributeError):
            return

        try:
            text = self.new_text_var.get() or "预览"
            font_name = self.font_name_var.get()
            font_size = self.font_size_var.get()
            bold = self.bold_var.get()
            text_color = self.text_color_var.get()
            bg_color = self.bg_color_var.get()

            pw, ph = 650, 140
            canvas = Image.new('RGB', (pw, ph), bg_color)
            draw = ImageDraw.Draw(canvas)
            font = get_font(font_name, font_size, bold=bold)

            bbox = draw.textbbox((0, 0), text, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            x = max(0, (pw - tw) // 2)
            y = max(0, (ph - th) // 2)
            letter_spacing = getattr(self, 'letter_spacing_var', tk.IntVar(value=0)).get()
            draw_text_bold(draw, (x, y), text, font, fill=text_color, bold=bold, letter_spacing=letter_spacing)

            img_tk = ImageTk.PhotoImage(canvas)
            self.live_preview_lbl.config(image=img_tk, text="")
            self.live_preview_lbl.image = img_tk
        except Exception as e:
            try:
                self.live_preview_lbl.config(text=f"预览异常: {str(e)[:30]}", image="")
            except tk.TclError:
                pass  # 控件已销毁，忽略

    def _apply_text_modify_final(self, dialog):
        """文字修改：AI inpaint 背景重建"""
        if self.selection_rect is None:
            messagebox.showwarning('提示', '请先框选要修改的区域')
            return
        if self.current_image is None:
            messagebox.showerror('错误', '没有加载图片')
            return

        x1, y1, x2, y2 = self.selection_rect
        text = self.new_text_var.get().strip()
        if not text:
            messagebox.showwarning('提示', '请输入新文字内容')
            return
        w_roi = x2 - x1
        h_roi = y2 - y1
        if w_roi <= 0 or h_roi <= 0:
            messagebox.showerror('错误', '选区无效')
            return

        self.save_history()
        roi = self.current_image[y1:y2, x1:x2].copy()
        roi_gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

        if self.ai_match_bg_var.get():
            try:
                _, text_mask = cv2.threshold(
                    roi_gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
                kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
                text_mask = cv2.morphologyEx(text_mask, cv2.MORPH_CLOSE, kernel, iterations=1)
                text_mask = cv2.dilate(text_mask, kernel, iterations=1)
                clean_bg = cv2.inpaint(roi, text_mask, radius=3, flags=cv2.INPAINT_TELEA)
            except:
                fill = np.mean(roi, axis=(0, 1)).astype(np.uint8)
                clean_bg = np.full_like(roi, fill)
        else:
            bg_hex = self.bg_color_var.get()
            try:
                r = int(bg_hex[1:3], 16)
                g = int(bg_hex[3:5], 16)
                b = int(bg_hex[5:7], 16)
            except:
                r, g, b = 255, 255, 255
            clean_bg = np.full_like(roi, (b, g, r))

        if self.ai_auto_color_var.get():
            text_color_rgb = self._hex_to_rgb(self.ai_text_color)
        else:
            text_hex = self.text_color_var.get()
            try:
                r = int(text_hex[1:3], 16)
                g = int(text_hex[3:5], 16)
                b = int(text_hex[5:7], 16)
                text_color_rgb = (r, g, b)
            except:
                text_color_rgb = (0, 0, 0)

        pil_bg = Image.fromarray(cv2.cvtColor(clean_bg, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_bg)
        font_size = self.font_size_var.get()
        bold = self.bold_var.get()
        letter_spacing = getattr(self, 'letter_spacing_var', tk.IntVar(value=0)).get()
        font = get_font(self.font_name_var.get(), font_size, bold=bold)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        text_x = max(0, (w_roi - tw) // 2)
        text_y = max(0, (h_roi - th) // 2)
        draw_text_bold(draw, (text_x, text_y), text, font, fill=text_color_rgb, bold=bold, letter_spacing=letter_spacing)
        text_layer = cv2.cvtColor(np.array(pil_bg), cv2.COLOR_RGB2BGR)

        if self.ai_feather_var.get():
            mask_pil = Image.new('L', (w_roi, h_roi), 0)
            mask_draw = ImageDraw.Draw(mask_pil)
            draw_text_bold(mask_draw, (text_x, text_y), text, font, fill=255, bold=bold)
            text_mask = np.array(mask_pil).astype(np.float32) / 255.0
            feathered = cv2.GaussianBlur(text_mask, (5, 5), sigmaX=1.5, sigmaY=1.5)
            feathered = np.clip(feathered, 0, 1)
            feathered = np.stack([feathered] * 3, axis=-1)
            clean_f = clean_bg.astype(np.float32)
            text_f = text_layer.astype(np.float32)
            final_roi = (clean_f * (1 - feathered) + text_f * feathered).astype(np.uint8)
        else:
            final_roi = text_layer

        self.current_image[y1:y2, x1:x2] = final_roi
        self.display_image(self.current_image)

        try:
            pv_h, pv_w = final_roi.shape[:2]
            if pv_w > 0 and pv_h > 0:
                scale = min(380.0 / pv_w, 160.0 / pv_h)
                pw = max(1, int(pv_w * scale))
                ph = max(1, int(pv_h * scale))
                pv_img = cv2.resize(final_roi, (pw, ph), interpolation=cv2.INTER_LANCZOS4)
                pv_rgb = cv2.cvtColor(pv_img, cv2.COLOR_BGR2RGB)
                pv_tk = ImageTk.PhotoImage(Image.fromarray(pv_rgb))
                self.live_preview_lbl.config(image=pv_tk, text='')
                self.live_preview_lbl.image = pv_tk
        except:
            pass

        self.status_var.set('文字修改完成：' + text)
        self.add_history('修改文字：' + text)

        self.text_style_memory["font_name"] = self.font_name_var.get()
        self.text_style_memory["font_size"] = self.font_size_var.get()
        self.text_style_memory["bold"] = self.bold_var.get()
        self.text_style_memory["letter_spacing"] = self.letter_spacing_var.get()
        self.text_style_memory["text_color"] = self.text_color_var.get()
        self.text_style_memory["bg_color"] = self.bg_color_var.get()
        self.text_style_memory["ai_auto_color"] = self.ai_auto_color_var.get()
        self.text_style_memory["ai_feather"] = self.ai_feather_var.get()
        self.text_style_memory["ai_match_bg"] = self.ai_match_bg_var.get()

        dialog.destroy()
        messagebox.showinfo('修改完成',
            '文字修改成功！\n\n内容：' + text + '\n字号：' + str(font_size) + '\n\n请检查主界面显示效果。\n如需调整，请点「撤销」后重试。')

    def _hex_to_rgb(self, hex_color):
        r = int(hex_color[1:3], 16)
        g = int(hex_color[3:5], 16)
        b = int(hex_color[5:7], 16)
        return (r, g, b)

    # ---------- Logo 修改对话框 ----------
    def _open_logo_dialog(self):
        d = tk.Toplevel(self.root)
        d.title("AI智能Logo修改")
        d.geometry("700x750")
        d.transient(self.root)
        d.grab_set()
        d.configure(bg=self.theme_config["bg_main"])
        d.resizable(True, True)
        d.minsize(650, 700)

        mf = tk.Frame(d, bg=self.theme_config["bg_main"])
        mf.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        tk.Label(mf, text="AI智能Logo/图像修改", font=("微软雅黑", 18, "bold"),
                 bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"]).pack(pady=(0, 10))

        tk.Label(mf, text="新Logo图片路径:", bg=self.theme_config["bg_main"],
                 fg=self.theme_config["fg_normal"], font=("微软雅黑", 11), anchor=tk.W).pack(fill=tk.X)
        path_frame = tk.Frame(mf, bg=self.theme_config["bg_main"])
        path_frame.pack(fill=tk.X, pady=5)
        self.logo_path_var = tk.StringVar()
        tk.Entry(path_frame, textvariable=self.logo_path_var, font=("微软雅黑", 10),
                 bg=self.theme_config["bg_text"], fg=self.theme_config["fg_normal"],
                 relief=tk.FLAT).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(path_frame, text="浏览", bg='#2196F3', fg='white', relief=tk.RAISED,
                  command=self._browse_logo).pack(side=tk.LEFT, padx=(5, 0))

        prev_logo_frame = tk.LabelFrame(mf, text="新Logo预览",
                                       font=("微软雅黑", 11), bg=self.theme_config["bg_main"],
                                       fg=self.theme_config["fg_normal"])
        prev_logo_frame.pack(fill=tk.BOTH, expand=True, pady=8)
        prev_logo_frame.config(height=250)
        prev_logo_frame.pack_propagate(False)
        self.logo_preview_lbl = tk.Label(prev_logo_frame, bg=self.theme_config["bg_text"],
                                         text="请选择新Logo图片")
        self.logo_preview_lbl.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        blend_frame = tk.LabelFrame(mf, text="融合设置",
                                   font=("微软雅黑", 11), bg=self.theme_config["bg_main"],
                                   fg=self.theme_config["fg_normal"])
        blend_frame.pack(fill=tk.X, pady=8)

        self.logo_match_color_var = tk.BooleanVar(value=True)
        tk.Checkbutton(blend_frame, text="自动匹配原色调（色调转换）",
                        variable=self.logo_match_color_var,
                        bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal_ck"],
                        selectcolor=self.theme_config["check_select"]).pack(anchor=tk.W, padx=10, pady=2)

        self.logo_poisson_var = tk.BooleanVar(value=True)
        tk.Checkbutton(blend_frame, text="泊松融合（边缘无缝）",
                        variable=self.logo_poisson_var,
                        bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal_ck"],
                        selectcolor=self.theme_config["check_select"]).pack(anchor=tk.W, padx=10, pady=2)

        self.logo_feather_var = tk.BooleanVar(value=True)
        tk.Checkbutton(blend_frame, text="边缘羽化（过渡自然）",
                        variable=self.logo_feather_var,
                        bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal_ck"],
                        selectcolor=self.theme_config["check_select"]).pack(anchor=tk.W, padx=10, pady=2)

        btn_frame = tk.Frame(mf, bg=self.theme_config["bg_main"], height=70)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        btn_frame.pack_propagate(False)
        tk.Button(btn_frame, text="✅ 确认替换（AI智能融合）", font=("微软雅黑", 13, "bold"),
                  bg='#4CAF50', fg='white', relief=tk.RAISED, height=2,
                  command=lambda: self._apply_logo_modify(d)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(btn_frame, text="❌ 取消", font=("微软雅黑", 12),
                  bg='#f44336', fg='white', relief=tk.RAISED, height=2,
                  command=d.destroy).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

    def _browse_logo(self):
        path = filedialog.askopenfilename(title="选择Logo图片",
                                          filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp")])
        if path:
            self.logo_path_var.set(path)
            try:
                img = Image.open(path).convert("RGB")
                h, w = img.size[1], img.size[0]
                max_s = 300
                scale = min(max_s / w, max_s / h, 1.0)
                nw, nh = int(w * scale), int(h * scale)
                img = img.resize((nw, nh), Image.LANCZOS)
                img_tk = ImageTk.PhotoImage(img)
                self.logo_preview_lbl.config(image=img_tk, text="")
                self.logo_preview_lbl.image = img_tk
            except:
                self.logo_preview_lbl.config(text="图片加载失败")

    def _apply_logo_modify(self, dialog):
        """Logo替换：色调匹配 + 泊松融合"""
        if not self.selection_rect or not self.logo_path_var.get():
            messagebox.showwarning("提示", "请选择新Logo图片")
            return

        try:
            self.save_history()
            x1, y1, x2, y2 = self.selection_rect
            w_roi, h_roi = x2 - x1, y2 - y1

            new_logo = cv2.cvtColor(np.array(Image.open(self.logo_path_var.get()).convert("RGB")),
                                     cv2.COLOR_RGB2BGR)
            new_logo = cv2.resize(new_logo, (w_roi, h_roi), interpolation=cv2.INTER_LANCZOS4)

            if self.logo_match_color_var.get():
                roi = self.current_image[y1:y2, x1:x2]
                src_hsv = cv2.cvtColor(new_logo, cv2.COLOR_BGR2HSV)
                dst_hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
                src_hsv[:, :, 0] = dst_hsv[:, :, 0]
                new_logo = cv2.cvtColor(src_hsv, cv2.COLOR_HSV2BGR)

            if self.logo_poisson_var.get():
                try:
                    dst = self.current_image.copy()
                    mask = np.full((h_roi, w_roi), 255, dtype=np.uint8)
                    center = (x1 + w_roi // 2, y1 + h_roi // 2)
                    result = cv2.seamlessClone(new_logo, dst, mask, center, cv2.NORMAL_CLONE)
                    self.current_image = result[y1:y2, x1:x2] if False else result
                    self.current_image[y1:y2, x1:x2] = result[y1:y2, x1:x2]
                except:
                    self.current_image[y1:y2, x1:x2] = new_logo
            else:
                self.current_image[y1:y2, x1:x2] = new_logo

            if self.logo_feather_var.get():
                feather_pixels = 5
                top = self.current_image[y1:y1 + feather_pixels, x1:x2]
                bottom = self.current_image[y2 - feather_pixels:y2, x1:x2]
                alpha_top = np.linspace(0, 1, feather_pixels)[:, None, None]
                alpha_bottom = np.linspace(1, 0, feather_pixels)[:, None, None]
                feather_top = (top.astype(np.float32) * alpha_top +
                              self.original_image[y1:y1 + feather_pixels, x1:x2].astype(np.float32) * (1 - alpha_top)).astype(np.uint8)
                feather_bottom = (bottom.astype(np.float32) * alpha_bottom +
                                 self.original_image[y2 - feather_pixels:y2, x1:x2].astype(np.float32) * (1 - alpha_bottom)).astype(np.uint8)
                self.current_image[y1:y1 + feather_pixels, x1:x2] = feather_top
                self.current_image[y2 - feather_pixels:y2, x1:x2] = feather_bottom

            self.display_image(self.current_image)
            self.update_preview(self.current_image[y1:y2, x1:x2])
            dialog.destroy()
            self.status_var.set("Logo替换完成")
            self.add_history("Logo替换")
            messagebox.showinfo("修改完成", "✅ Logo替换成功！\n已使用AI色调匹配与泊松融合")
        except Exception as e:
            messagebox.showerror("错误", f"替换失败: {str(e)}")

    # ---------- 水印修改对话框 ----------
    def _open_watermark_dialog(self):
        d = tk.Toplevel(self.root)
        d.title("AI智能水印修改")
        d.geometry("700x700")
        d.transient(self.root)
        d.grab_set()
        d.configure(bg=self.theme_config["bg_main"])

        mf = tk.Frame(d, bg=self.theme_config["bg_main"])
        mf.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        tk.Label(mf, text="AI智能水印修改", font=("微软雅黑", 18, "bold"),
                 bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"]).pack(pady=(0, 10))

        tk.Label(mf, text="新水印文字:", bg=self.theme_config["bg_main"],
                 fg=self.theme_config["fg_normal"], font=("微软雅黑", 11), anchor=tk.W).pack(fill=tk.X)
        self.watermark_text_var = tk.StringVar(value="样张 SAMPLE")
        tk.Entry(mf, textvariable=self.watermark_text_var, font=("微软雅黑", 13),
                 bg=self.theme_config["bg_text"], fg=self.theme_config["fg_normal"],
                 relief=tk.FLAT).pack(fill=tk.X, pady=5)

        tk.Label(mf, text="透明度:", bg=self.theme_config["bg_main"],
                 fg=self.theme_config["fg_normal"], font=("微软雅黑", 11), anchor=tk.W).pack(fill=tk.X)
        self.watermark_alpha_var = tk.DoubleVar(value=0.25)
        tk.Scale(mf, from_=0.05, to=0.8, variable=self.watermark_alpha_var, orient=tk.HORIZONTAL,
                 bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"]).pack(fill=tk.X, pady=5)

        tk.Label(mf, text="倾斜角度:", bg=self.theme_config["bg_main"],
                 fg=self.theme_config["fg_normal"], font=("微软雅黑", 11), anchor=tk.W).pack(fill=tk.X)
        self.watermark_angle_var = tk.IntVar(value=-30)
        tk.Scale(mf, from_=-60, to=60, variable=self.watermark_angle_var, orient=tk.HORIZONTAL,
                 bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"]).pack(fill=tk.X, pady=5)

        btn_frame = tk.Frame(mf, bg=self.theme_config["bg_main"], height=70)
        btn_frame.pack(fill=tk.X, pady=15)
        btn_frame.pack_propagate(False)
        tk.Button(btn_frame, text="✅ 确认修改", font=("微软雅黑", 13, "bold"),
                  bg='#4CAF50', fg='white', relief=tk.RAISED, height=2,
                  command=lambda: self._apply_watermark_modify(d)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(btn_frame, text="❌ 取消", font=("微软雅黑", 12),
                  bg='#f44336', fg='white', relief=tk.RAISED, height=2,
                  command=d.destroy).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

    def _apply_watermark_modify(self, dialog):
        """水印添加/修改"""
        if not self.selection_rect:
            messagebox.showwarning("提示", "请框选水印区域")
            return
        x1, y1, x2, y2 = self.selection_rect
        w_roi, h_roi = x2 - x1, y2 - y1
        text = self.watermark_text_var.get().strip() or "SAMPLE"
        alpha = self.watermark_alpha_var.get()
        angle = self.watermark_angle_var.get()

        self.save_history()
        roi = self.current_image[y1:y2, x1:x2].copy()

        pil_canvas = Image.new('RGBA', (w_roi, h_roi), (0, 0, 0, 0))
        draw = ImageDraw.Draw(pil_canvas)
        font = get_font("微软雅黑", max(16, h_roi // 4))

        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        x = (w_roi - tw) // 2
        y = (h_roi - th) // 2

        wm_color = self._hex_to_rgb(self.ai_text_color) if hasattr(self, 'ai_text_color') else (200, 200, 200)
        draw.text((x, y), text, font=font, fill=(*wm_color, int(255 * alpha)))

        if angle != 0:
            pil_canvas = pil_canvas.rotate(angle, expand=True, fillcolor=(0, 0, 0, 0))
            if pil_canvas.size[0] > w_roi or pil_canvas.size[1] > h_roi:
                pil_canvas = pil_canvas.resize((w_roi, h_roi), Image.LANCZOS)

        wm_array = np.array(pil_canvas)
        if wm_array.shape[2] == 4:
            alpha_mask = wm_array[:, :, 3] / 255.0
            wm_bgr = cv2.cvtColor(wm_array[:, :, :3], cv2.COLOR_RGB2BGR)
            alpha_mask_3 = np.stack([alpha_mask] * 3, axis=-1)
            result = (roi.astype(np.float32) * (1 - alpha_mask_3) +
                      wm_bgr.astype(np.float32) * alpha_mask_3).astype(np.uint8)
        else:
            result = roi

        self.current_image[y1:y2, x1:x2] = result
        self.display_image(self.current_image)
        dialog.destroy()
        self.status_var.set("水印修改完成")
        self.add_history(f"修改水印：{text}")
        messagebox.showinfo("完成", "✅ 水印修改成功！")

    # ---------- 图案修改对话框 ----------
    def _open_pattern_dialog(self):
        d = tk.Toplevel(self.root)
        d.title("AI智能图案修改")
        d.geometry("700x700")
        d.transient(self.root)
        d.grab_set()
        d.configure(bg=self.theme_config["bg_main"])

        mf = tk.Frame(d, bg=self.theme_config["bg_main"])
        mf.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        tk.Label(mf, text="AI智能图案修改", font=("微软雅黑", 18, "bold"),
                 bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal"]).pack(pady=(0, 10))

        tk.Label(mf, text="新图案图片路径:", bg=self.theme_config["bg_main"],
                 fg=self.theme_config["fg_normal"], font=("微软雅黑", 11), anchor=tk.W).pack(fill=tk.X)
        path_frame = tk.Frame(mf, bg=self.theme_config["bg_main"])
        path_frame.pack(fill=tk.X, pady=5)
        self.pattern_path_var = tk.StringVar()
        tk.Entry(path_frame, textvariable=self.pattern_path_var, font=("微软雅黑", 10),
                 bg=self.theme_config["bg_text"], fg=self.theme_config["fg_normal"], relief=tk.FLAT).pack(
            side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(path_frame, text="浏览", bg='#2196F3', fg='white', relief=tk.RAISED,
                  command=self._browse_pattern).pack(side=tk.LEFT, padx=(5, 0))

        prev_pat_frame = tk.LabelFrame(mf, text="新图案预览",
                                      font=("微软雅黑", 11), bg=self.theme_config["bg_main"],
                                      fg=self.theme_config["fg_normal"])
        prev_pat_frame.pack(fill=tk.BOTH, expand=True, pady=8)
        prev_pat_frame.config(height=250)
        prev_pat_frame.pack_propagate(False)
        self.pattern_preview_lbl = tk.Label(prev_pat_frame, bg=self.theme_config["bg_text"],
                                           text="请选择新图案图片")
        self.pattern_preview_lbl.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        blend_frame = tk.LabelFrame(mf, text="融合选项",
                                    font=("微软雅黑", 11), bg=self.theme_config["bg_main"],
                                    fg=self.theme_config["fg_normal"])
        blend_frame.pack(fill=tk.X, pady=8)

        self.pattern_match_hue_var = tk.BooleanVar(value=True)
        tk.Checkbutton(blend_frame, text="自动匹配原图色调", variable=self.pattern_match_hue_var,
                        bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal_ck"],
                        selectcolor=self.theme_config["check_select"]).pack(anchor=tk.W, padx=10, pady=2)

        self.pattern_feather_var = tk.BooleanVar(value=True)
        tk.Checkbutton(blend_frame, text="边缘羽化过渡", variable=self.pattern_feather_var,
                        bg=self.theme_config["bg_main"], fg=self.theme_config["fg_normal_ck"],
                        selectcolor=self.theme_config["check_select"]).pack(anchor=tk.W, padx=10, pady=2)

        btn_frame = tk.Frame(mf, bg=self.theme_config["bg_main"], height=70)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        btn_frame.pack_propagate(False)
        tk.Button(btn_frame, text="✅ 确认替换", font=("微软雅黑", 13, "bold"),
                  bg='#4CAF50', fg='white', relief=tk.RAISED, height=2,
                  command=lambda: self._apply_pattern_modify(d)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(btn_frame, text="❌ 取消", font=("微软雅黑", 12),
                  bg='#f44336', fg='white', relief=tk.RAISED, height=2,
                  command=d.destroy).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

    def _browse_pattern(self):
        path = filedialog.askopenfilename(title="选择图案图片",
                                          filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp")])
        if path:
            self.pattern_path_var.set(path)
            try:
                img = Image.open(path).convert("RGB")
                h, w = img.size[1], img.size[0]
                max_s = 300
                scale = min(max_s / w, max_s / h, 1.0)
                nw, nh = int(w * scale), int(h * scale)
                img = img.resize((nw, nh), Image.LANCZOS)
                img_tk = ImageTk.PhotoImage(img)
                self.pattern_preview_lbl.config(image=img_tk, text="")
                self.pattern_preview_lbl.image = img_tk
            except:
                self.pattern_preview_lbl.config(text="图片加载失败")

    def _apply_pattern_modify(self, dialog):
        """图案替换"""
        if not self.selection_rect or not self.pattern_path_var.get():
            messagebox.showwarning("提示", "请选择新图案图片")
            return
        x1, y1, x2, y2 = self.selection_rect
        w_roi, h_roi = x2 - x1, y2 - y1

        try:
            self.save_history()
            new_pattern = cv2.cvtColor(np.array(Image.open(self.pattern_path_var.get()).convert("RGB")),
                                        cv2.COLOR_RGB2BGR)
            new_pattern = cv2.resize(new_pattern, (w_roi, h_roi), interpolation=cv2.INTER_LANCZOS4)

            if self.pattern_match_hue_var.get():
                roi = self.current_image[y1:y2, x1:x2]
                src_hsv = cv2.cvtColor(new_pattern, cv2.COLOR_BGR2HSV)
                dst_hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
                src_hsv[:, :, 0] = dst_hsv[:, :, 0]
                src_hsv[:, :, 1] = np.clip(dst_hsv[:, :, 1], 0, 255)
                new_pattern = cv2.cvtColor(src_hsv, cv2.COLOR_HSV2BGR)

            if self.pattern_feather_var.get():
                try:
                    mask = np.full((h_roi, w_roi), 255, dtype=np.uint8)
                    center = (x1 + w_roi // 2, y1 + h_roi // 2)
                    dst = self.current_image.copy()
                    result = cv2.seamlessClone(new_pattern, dst, mask, center, cv2.NORMAL_CLONE)
                    self.current_image = result
                except:
                    self.current_image[y1:y2, x1:x2] = new_pattern
            else:
                self.current_image[y1:y2, x1:x2] = new_pattern

            self.display_image(self.current_image)
            dialog.destroy()
            self.status_var.set("图案替换完成")
            self.add_history("图案替换")
            messagebox.showinfo("完成", "✅ 图案替换成功！")
        except Exception as e:
            messagebox.showerror("错误", f"替换失败: {str(e)}")

    # ==========================================================
    # 其他功能
    # ==========================================================
    def save_image(self, event=None):
        if self.current_image is None:
            messagebox.showwarning("提示", "无图片可保存")
            return
        if self.current_file_path:
            cv2.imwrite(self.current_file_path, self.current_image)
            self.status_var.set("已保存")
        else:
            self.save_as_image()

    def save_as_image(self, event=None):
        p = filedialog.asksaveasfilename(defaultextension=".png",
                                        filetypes=[("PNG", "*.png"), ("JPG", "*.jpg"),
                                                   ("TIFF", "*.tiff"), ("BMP", "*.bmp")])
        if p:
            cv2.imwrite(p, self.current_image)
            self.current_file_path = p
            self.status_var.set("已保存")
            messagebox.showinfo("成功", "已保存")

    def export_image(self, fmt):
        p = filedialog.asksaveasfilename(defaultextension=f".{fmt}")
        if p:
            cv2.imwrite(p, self.current_image)
            messagebox.showinfo("成功", "导出完成")

    def export_menu(self):
        t = tk.Toplevel(self.root)
        t.title("导出")
        t.geometry("300x300")
        t.configure(bg=self.theme_config["bg_main"])
        for fmt in ["PNG", "JPG", "TIFF", "BMP"]:
            tk.Button(t, text=fmt, command=lambda f=fmt.lower():
                     [self.export_image(f), t.destroy()],
                      bg=self.theme_config["btn_default"],
                      fg=self.theme_config["fg_normal"]).pack(fill=tk.X, pady=5)

    def print_image(self):
        messagebox.showinfo("提示", "打印功能开发中")
    def copy_image(self):
        messagebox.showinfo("提示", "复制功能开发中")
    def paste_image(self):
        messagebox.showinfo("提示", "粘贴功能开发中")
    def reset_layout(self):
        self.root.geometry("1600x1000")
    def open_batch_dialog(self):
        messagebox.showinfo("提示", "批量处理功能开发中")
    def show_help(self):
        messagebox.showinfo("帮助",
            "使用方法：\n\n1. 打开图片\n2. 选择模式：抠图/消除 或 修改元素\n3. 框选目标区域\n4. 点击对应功能按钮\n5. 保存/导出结果\n\n文字修改：先用AI分析，自动匹配颜色字号\nLogo/水印/图案：支持AI色调匹配与泊松融合\n\n取色器/测量器：点击主画布图像即可，无需在对话框内操作")
    def show_about(self):
        messagebox.showinfo("关于",
            "AI智能图片编辑器\n修复版\n\n文字/Logo/水印/图案 精准匹配\ninpaint背景重建 + 泊松融合")


def main():
    root = tk.Tk()
    app = AICompleteEditor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
