import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import cv2
import os
from PIL import Image, ImageTk
import numpy as np
from datetime import timedelta

class VideoFrameExtractor:
    def __init__(self, root):
        self.root = root
        self.root.title("動画フレーム抽出ツール")
        self.root.geometry("600x900")
        
        # 変数の初期化
        self.video_path = None
        self.cap = None
        self.total_frames = 0
        self.fps = 0
        self.duration = 0
        self.current_frame = None
        self.preview_image = None
        
        self.setup_ui()
        
    def setup_ui(self):
        # メインフレーム
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # ファイル選択セクション
        file_frame = ttk.LabelFrame(main_frame, text="動画ファイル選択", padding="10")
        file_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Button(file_frame, text="動画ファイルを選択", command=self.select_video).grid(row=0, column=0, padx=(0, 10))
        self.file_label = ttk.Label(file_frame, text="ファイルが選択されていません")
        self.file_label.grid(row=0, column=1, sticky=(tk.W, tk.E))
        
        # 動画情報セクション
        info_frame = ttk.LabelFrame(main_frame, text="動画情報", padding="10")
        info_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.info_text = tk.Text(info_frame, height=4, width=70)
        self.info_text.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        # 抽出設定セクション
        settings_frame = ttk.LabelFrame(main_frame, text="抽出設定", padding="10")
        settings_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 時間設定
        ttk.Label(settings_frame, text="抽出時間 (秒):").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.time_var = tk.DoubleVar(value=0.0)
        time_spinbox = ttk.Spinbox(settings_frame, from_=0.0, to=999.9, increment=0.1, 
                                  textvariable=self.time_var, width=10)
        time_spinbox.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        
        # 最終フレーム取得チェックボックス
        self.final_frame_var = tk.BooleanVar()
        ttk.Checkbutton(settings_frame, text="最終フレームのみ取得", 
                       variable=self.final_frame_var).grid(row=0, column=2, padx=(0, 20))
        
        # 抽出ボタン
        ttk.Button(settings_frame, text="画像を抽出", 
                  command=self.extract_frame).grid(row=0, column=3)
        
        # 画像品質設定セクション
        quality_frame = ttk.LabelFrame(main_frame, text="画像品質設定", padding="10")
        quality_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # ファイル形式選択
        ttk.Label(quality_frame, text="ファイル形式:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.format_var = tk.StringVar(value="PNG")
        format_combo = ttk.Combobox(quality_frame, textvariable=self.format_var, 
                                   values=["PNG", "JPEG"], state="readonly", width=10)
        format_combo.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        format_combo.bind("<<ComboboxSelected>>", self.on_format_change)
        
        # JPEG品質設定
        ttk.Label(quality_frame, text="JPEG品質:").grid(row=0, column=2, sticky=tk.W, padx=(0, 10))
        self.jpeg_quality_var = tk.IntVar(value=95)
        jpeg_quality_scale = ttk.Scale(quality_frame, from_=1, to=100, orient=tk.HORIZONTAL,
                                      variable=self.jpeg_quality_var, length=150)
        jpeg_quality_scale.grid(row=0, column=3, sticky=tk.W, padx=(0, 10))
        self.jpeg_quality_label = ttk.Label(quality_frame, text="95")
        self.jpeg_quality_label.grid(row=0, column=4, sticky=tk.W)
        jpeg_quality_scale.config(command=self.on_jpeg_quality_change)
        
        # PNG圧縮レベル設定
        ttk.Label(quality_frame, text="PNG圧縮:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10))
        self.png_compression_var = tk.IntVar(value=6)
        png_compression_scale = ttk.Scale(quality_frame, from_=0, to=9, orient=tk.HORIZONTAL,
                                        variable=self.png_compression_var, length=150)
        png_compression_scale.grid(row=1, column=1, sticky=tk.W, padx=(0, 20))
        self.png_compression_label = ttk.Label(quality_frame, text="6")
        png_compression_scale.config(command=self.on_png_compression_change)
        
        # 初期状態設定
        self.update_quality_controls()
        
        # プレビューセクション
        preview_frame = ttk.LabelFrame(main_frame, text="プレビュー", padding="10")
        preview_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        self.preview_label = ttk.Label(preview_frame, text="プレビューが表示されます")
        self.preview_label.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 時間スライダー
        slider_frame = ttk.Frame(main_frame)
        slider_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(slider_frame, text="時間:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.time_slider = ttk.Scale(slider_frame, from_=0.0, to=100.0, orient=tk.HORIZONTAL, 
                                    command=self.on_slider_change)
        self.time_slider.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        self.time_slider.state(['disabled'])
        
        # 時間表示ラベル
        self.time_label = ttk.Label(slider_frame, text="0.0秒")
        self.time_label.grid(row=0, column=2, sticky=tk.W)
        
        # グリッドの重み設定
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        file_frame.columnconfigure(1, weight=1)
        info_frame.columnconfigure(0, weight=1)
        settings_frame.columnconfigure(1, weight=1)
        quality_frame.columnconfigure(3, weight=1)
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)
        slider_frame.columnconfigure(1, weight=1)
        
    def select_video(self):
        file_path = filedialog.askopenfilename(
            title="動画ファイルを選択",
            filetypes=[("動画ファイル", "*.mp4 *.avi *.mov *.mkv *.wmv"), ("すべてのファイル", "*.*")]
        )
        
        if file_path:
            self.video_path = file_path
            self.file_label.config(text=os.path.basename(file_path))
            self.load_video_info()
            
    def load_video_info(self):
        if not self.video_path:
            return
            
        try:
            self.cap = cv2.VideoCapture(self.video_path)
            if not self.cap.isOpened():
                messagebox.showerror("エラー", "動画ファイルを開けませんでした")
                return
                
            self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.fps = self.cap.get(cv2.CAP_PROP_FPS)
            self.duration = self.total_frames / self.fps if self.fps > 0 else 0
            
            # 情報表示
            info = f"ファイル: {os.path.basename(self.video_path)}\n"
            info += f"総フレーム数: {self.total_frames:,}\n"
            info += f"FPS: {self.fps:.2f}\n"
            info += f"再生時間: {timedelta(seconds=self.duration)}"
            
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(1.0, info)
            
            # スライダーの設定
            self.time_slider.config(to=self.duration)
            self.time_slider.state(['!disabled'])
            
            # 初期プレビュー表示
            self.show_frame_at_time(0.0)
            
        except Exception as e:
            messagebox.showerror("エラー", f"動画情報の読み込みに失敗しました: {str(e)}")
            
    def on_format_change(self, event=None):
        """ファイル形式が変更された時の処理"""
        self.update_quality_controls()
        
    def on_jpeg_quality_change(self, value):
        """JPEG品質が変更された時の処理"""
        self.jpeg_quality_label.config(text=str(int(float(value))))
        
    def on_png_compression_change(self, value):
        """PNG圧縮レベルが変更された時の処理"""
        self.png_compression_label.config(text=str(int(float(value))))
        
    def update_quality_controls(self):
        """品質設定コントロールの表示/非表示を更新"""
        if self.format_var.get() == "JPEG":
            # JPEG品質設定を有効化
            for widget in self.root.winfo_children():
                if "jpeg_quality" in str(widget):
                    widget.state(['!disabled'])
            # PNG圧縮設定を無効化
            for widget in self.root.winfo_children():
                if "png_compression" in str(widget):
                    widget.state(['disabled'])
        else:
            # PNG圧縮設定を有効化
            for widget in self.root.winfo_children():
                if "png_compression" in str(widget):
                    widget.state(['!disabled'])
            # JPEG品質設定を無効化
            for widget in self.root.winfo_children():
                if "jpeg_quality" in str(widget):
                    widget.state(['disabled'])
            
    def on_slider_change(self, value):
        time = float(value)
        self.time_var.set(time)
        self.time_label.config(text=f"{time:.1f}秒")
        self.show_frame_at_time(time)
        
    def show_frame_at_time(self, time):
        if not self.cap or not self.cap.isOpened():
            return
            
        try:
            frame_number = int(time * self.fps)
            frame_number = max(0, min(frame_number, self.total_frames - 1))
            
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
            ret, frame = self.cap.read()
            
            if ret:
                self.current_frame = frame
                self.update_preview(frame)
                
        except Exception as e:
            print(f"フレーム表示エラー: {str(e)}")
            
    def update_preview(self, frame):
        try:
            # フレームサイズを調整
            height, width = frame.shape[:2]
            max_size = 400
            
            if height > max_size or width > max_size:
                scale = max_size / max(height, width)
                new_width = int(width * scale)
                new_height = int(height * scale)
                frame = cv2.resize(frame, (new_width, new_height))
            
            # BGRからRGBに変換
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # PIL Imageに変換
            pil_image = Image.fromarray(frame_rgb)
            self.preview_image = ImageTk.PhotoImage(pil_image)
            
            # プレビューラベルを更新
            self.preview_label.config(image=self.preview_image, text="")
            
        except Exception as e:
            print(f"プレビュー更新エラー: {str(e)}")
            
    def extract_frame(self):
        if not self.video_path or not self.current_frame is not None:
            messagebox.showwarning("警告", "動画ファイルを選択してください")
            return
            
        try:
            # 元のファイル名を取得（拡張子なし）
            base_name = os.path.splitext(os.path.basename(self.video_path))[0]
            
            # 最終フレームのみ取得する場合
            if self.final_frame_var.get():
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.total_frames - 1)
                ret, final_frame = self.cap.read()
                if ret:
                    # 最終フレームの時間を計算
                    final_time = self.duration
                    final_filename = f"{base_name}_final_{final_time:.1f}s.png"
                    
                    # ファイル名を指定して保存
                    file_extension = ".jpg" if self.format_var.get() == "JPEG" else ".png"
                    final_filename = final_filename.replace(".png", file_extension)
                    
                    save_path = filedialog.asksaveasfilename(
                        title="最終フレームを保存",
                        defaultextension=file_extension,
                        filetypes=[("PNG画像", "*.png"), ("JPEG画像", "*.jpg"), ("すべてのファイル", "*.*")],
                        initialfile=final_filename
                    )
                    
                    if save_path:
                        self.save_image_with_quality(save_path, final_frame)
                        messagebox.showinfo("完了", f"最終フレームを保存しました:\n{os.path.basename(save_path)}")
                else:
                    messagebox.showerror("エラー", "最終フレームの取得に失敗しました")
            else:
                # 現在の時間のフレームを保存
                current_time = self.time_var.get()
                file_extension = ".jpg" if self.format_var.get() == "JPEG" else ".png"
                filename = f"{base_name}_{current_time:.1f}s{file_extension}"
                
                # ファイル名を指定して保存
                save_path = filedialog.asksaveasfilename(
                    title="画像を保存",
                    defaultextension=file_extension,
                    filetypes=[("PNG画像", "*.png"), ("JPEG画像", "*.jpg"), ("すべてのファイル", "*.*")],
                    initialfile=filename
                )
                
                if save_path:
                    self.save_image_with_quality(save_path, self.current_frame)
                    messagebox.showinfo("完了", f"画像を保存しました:\n{os.path.basename(save_path)}")
                
        except Exception as e:
            messagebox.showerror("エラー", f"画像の保存に失敗しました: {str(e)}")
            
    def save_image_with_quality(self, save_path, frame):
        """画像品質設定に基づいて画像を保存"""
        try:
            if save_path.lower().endswith('.jpg') or save_path.lower().endswith('.jpeg'):
                # JPEG形式で保存（品質設定）
                encode_params = [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality_var.get()]
                cv2.imwrite(save_path, frame, encode_params)
            else:
                # PNG形式で保存（圧縮レベル設定）
                encode_params = [cv2.IMWRITE_PNG_COMPRESSION, self.png_compression_var.get()]
                cv2.imwrite(save_path, frame, encode_params)
        except Exception as e:
            raise Exception(f"画像保存エラー: {str(e)}")
            
    def __del__(self):
        if self.cap:
            self.cap.release()

def main():
    root = tk.Tk()
    app = VideoFrameExtractor(root)
    root.mainloop()

if __name__ == "__main__":
    main()
