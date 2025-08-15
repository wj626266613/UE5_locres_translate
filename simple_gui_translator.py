#!/usr/bin/env python3
"""
简化版UE5 LocRes可视化翻译工具
该工具使用SQLite数据库保存字典,避免文件I/O卡死问题
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os
import time
import json
from locres_parser import LocResParser
from ai_translator import get_translator
from sqlite_dictionary_manager import SQLiteDictionaryManager


class SimpleLocResTranslatorGUI:
    def __init__(self):
        # 创建主窗口
        self.root = ctk.CTk()
        self.root.title("简化版UE5 LocRes翻译工具")
        self.root.geometry("1000x800")
        
        # 设置变量
        self.input_file = ctk.StringVar()
        self.output_file = ctk.StringVar()
        self.source_lang = ctk.StringVar(value="en")
        self.target_lang = ctk.StringVar(value="zh")
        self.api_key = ctk.StringVar()
        self.threads = ctk.IntVar(value=5)
        self.dict_file = ctk.StringVar()
        
        # 管理器
        self.translator = None
        self.dictionary_manager = None
        
        # 翻译状态
        self.is_translating = False
        
        # 创建界面
        self.create_widgets()

        # 加载配置
        self.load_config()
    
    def create_widgets(self):
        # 主框架
        main_frame = ctk.CTkFrame(self.root)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # 标题
        title_label = ctk.CTkLabel(main_frame, text="简化版UE5 LocRes翻译工具", 
                                   font=ctk.CTkFont(size=20, weight="bold"))
        title_label.pack(pady=(10, 20))
        
        # 文件选择区域
        file_frame = ctk.CTkFrame(main_frame)
        file_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(file_frame, text="文件设置", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        # 输入文件
        input_frame = ctk.CTkFrame(file_frame)
        input_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(input_frame, text="输入文件:").pack(side="left", padx=(0, 10))
        ctk.CTkEntry(input_frame, textvariable=self.input_file).pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(input_frame, text="浏览", command=self.browse_input).pack(side="left")
        
        # 输出文件
        output_frame = ctk.CTkFrame(file_frame)
        output_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(output_frame, text="输出文件:").pack(side="left", padx=(0, 10))
        ctk.CTkEntry(output_frame, textvariable=self.output_file).pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(output_frame, text="浏览", command=self.browse_output).pack(side="left")
        
        # 翻译设置区域
        settings_frame = ctk.CTkFrame(main_frame)
        settings_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(settings_frame, text="翻译设置", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        # 语言设置
        lang_frame = ctk.CTkFrame(settings_frame)
        lang_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(lang_frame, text="源语言:").pack(side="left", padx=(0, 10))
        ctk.CTkEntry(lang_frame, textvariable=self.source_lang, width=100).pack(side="left", padx=(0, 20))
        
        ctk.CTkLabel(lang_frame, text="目标语言:").pack(side="left", padx=(0, 10))
        ctk.CTkEntry(lang_frame, textvariable=self.target_lang, width=100).pack(side="left")
        
        # API密钥
        api_frame = ctk.CTkFrame(settings_frame)
        api_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(api_frame, text="API密钥:").pack(side="left", padx=(0, 10))
        ctk.CTkEntry(api_frame, textvariable=self.api_key, show="*").pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        # 线程数和字典文件
        thread_frame = ctk.CTkFrame(settings_frame)
        thread_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(thread_frame, text="线程数:").pack(side="left", padx=(0, 10))
        ctk.CTkEntry(thread_frame, textvariable=self.threads, width=100).pack(side="left", padx=(0, 20))
        
        ctk.CTkLabel(thread_frame, text="字典文件:").pack(side="left", padx=(0, 10))
        ctk.CTkEntry(thread_frame, textvariable=self.dict_file).pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(thread_frame, text="浏览", command=self.browse_dict, width=60).pack(side="left")
        
        # 进度条区域
        progress_frame = ctk.CTkFrame(main_frame)
        progress_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(progress_frame, text="翻译进度", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.pack(fill="x", padx=10, pady=5)
        self.progress_bar.set(0)
        
        self.progress_label = ctk.CTkLabel(progress_frame, text="准备就绪")
        self.progress_label.pack(padx=10, pady=5)
        
        # 日志区域
        log_frame = ctk.CTkFrame(main_frame)
        log_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        ctk.CTkLabel(log_frame, text="翻译日志", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        self.log_text = ctk.CTkTextbox(log_frame, height=150)
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # 按钮区域
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack(fill="x", padx=20, pady=10)
        
        self.start_button = ctk.CTkButton(button_frame, text="开始翻译", command=self.start_translation)
        self.start_button.pack(side="left", padx=10)
        
        self.stop_button = ctk.CTkButton(button_frame, text="停止翻译", command=self.stop_translation, state="disabled")
        self.stop_button.pack(side="left", padx=10)
        
        ctk.CTkButton(button_frame, text="清空日志", command=self.clear_log).pack(side="left", padx=10)
        
        # 状态栏
        self.status_label = ctk.CTkLabel(main_frame, text="就绪", anchor="w")
        self.status_label.pack(fill="x", padx=20, pady=(0, 10))
    
    def log(self, message):
        """添加日志信息"""
        print(f"[GUI] {message}")  # 控制台输出用于调试
        self.log_text.insert("end", f"{message}\n")
        self.log_text.see("end")
        self.root.update_idletasks()
        self.root.update()
    
    def browse_input(self):
        """浏览输入文件"""
        filename = filedialog.askopenfilename(
            title="选择输入LocRes文件",
            filetypes=[("LocRes文件", "*.locres"), ("所有文件", "*.*")]
        )
        if filename:
            self.input_file.set(filename)
            # 自动设置输出文件名
            if not self.output_file.get():
                base, ext = os.path.splitext(filename)
                self.output_file.set(f"{base}_{self.target_lang.get()}{ext}")
    
    def browse_output(self):
        """浏览输出文件"""
        filename = filedialog.asksaveasfilename(
            title="选择输出LocRes文件",
            defaultextension=".locres",
            filetypes=[("LocRes文件", "*.locres"), ("所有文件", "*.*")]
        )
        if filename:
            self.output_file.set(filename)
    def load_config(self):
        """加载配置"""
        try:
            if os.path.exists("gui_config.json"):
                with open("gui_config.json", "r", encoding="utf-8") as f:
                    config = json.load(f)
                    self.source_lang.set(config.get("source_lang", "en"))
                    self.target_lang.set(config.get("target_lang", "zh"))
                    self.threads.set(config.get("threads", 5))
                    self.api_key.set(config.get("api_key", ""))
                    self.dict_file.set(config.get("dict_file", ""))
              
        except Exception as e:
            self.log(f"加载配置失败: {e}")
    
    def save_config(self):
        """保存配置"""
        try:
            config = {
                "source_lang": self.source_lang.get(),
                "target_lang": self.target_lang.get(),
                "threads": self.threads.get(),
                "api_key": self.api_key.get(),
                "dict_file": self.dict_file.get(),
            }
            with open("gui_config.json", "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log(f"保存配置失败: {e}")
    


    
    def browse_dict(self):
        """浏览字典文件"""
        filename = filedialog.asksaveasfilename(
            title="选择字典数据库文件",
            defaultextension=".db",
            filetypes=[("SQLite数据库", "*.db"), ("所有文件", "*.*")]
        )
        if filename:
            self.dict_file.set(filename)
    
    def update_progress(self, current, total, message=""):
        """更新进度"""
        if total > 0:
            progress = current / total
            self.progress_bar.set(progress)
        self.progress_label.configure(text=f"{message} ({current}/{total})")
        self.root.update_idletasks()
        self.root.update()
    
    def start_translation(self):
        """开始翻译"""
        # 检查必要参数
        if not self.input_file.get():
            messagebox.showerror("错误", "请选择输入文件")
            return
        
        if not self.output_file.get():
            messagebox.showerror("错误", "请选择输出文件")
            return
        
        if not self.api_key.get():
            messagebox.showerror("错误", "请输入API密钥")
            return
        # 保存配置
        self.save_config()
        # 禁用开始按钮,启用停止按钮
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.is_translating = True
        
        # 在新线程中执行翻译
        thread = threading.Thread(target=self.translate_worker)
        thread.daemon = True
        thread.start()
    
    def stop_translation(self):
        """停止翻译"""
        self.is_translating = False
        self.log("正在停止翻译...")
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
    
    def translate_worker(self):
        """翻译工作线程"""
        try:
            self.log("=== 开始翻译过程 ===")
            
            # 初始化管理器
            self.log("初始化管理器...")
            self.status_label.configure(text="初始化管理器...")
            
            # 初始化字典管理器
            start_time = time.time()
            try:
                self.dictionary_manager = SQLiteDictionaryManager(self.dict_file.get() or "translation_dictionary.db")
                elapsed = time.time() - start_time
                self.log(f"字典管理器初始化完成,耗时: {elapsed:.2f}秒")
            except Exception as e:
                elapsed = time.time() - start_time
                error_msg = f"字典管理器初始化失败,耗时: {elapsed:.2f}秒, 错误: {str(e)}"
                self.log(error_msg)
                raise Exception(f"字典管理器初始化失败: {str(e)}")
            
            # 初始化翻译器
            self.log("初始化翻译器...")
            self.status_label.configure(text="初始化翻译器...")
            
            start_time = time.time()
            try:
                self.translator = get_translator("zhipu", api_key=self.api_key.get())
                elapsed = time.time() - start_time
                self.log(f"翻译器初始化完成,耗时: {elapsed:.2f}秒")
            except Exception as e:
                elapsed = time.time() - start_time
                error_msg = f"翻译器初始化失败,耗时: {elapsed:.2f}秒, 错误: {str(e)}"
                self.log(error_msg)
                raise Exception(f"翻译器初始化失败: {str(e)}")
            
            # 解析LocRes文件
            self.log(f"正在解析LocRes文件: {self.input_file.get()}")
            self.status_label.configure(text="正在解析文件...")
            
            locres = LocResParser()
            self.log("开始解析LocRes文件...")
            start_time = time.time()
            try:
                locres.parse(self.input_file.get())
                elapsed = time.time() - start_time
                self.log(f"LocRes文件解析完成,耗时: {elapsed:.2f}秒")
            except Exception as e:
                elapsed = time.time() - start_time
                error_msg = f"LocRes文件解析失败,耗时: {elapsed:.2f}秒, 错误: {str(e)}"
                self.log(error_msg)
                raise Exception(f"LocRes文件解析失败: {str(e)}")
            
            # 收集所有需要翻译的文本
            self.log("收集需要翻译的文本...")
            self.status_label.configure(text="收集文本...")
            
            all_strings = []
            string_keys = []
            namespace_count = 0
            entry_count = 0
            
            start_time = time.time()
            try:
                for namespace in locres:
                    namespace_count += 1
                    self.log(f"处理命名空间: {namespace.name if namespace.name else '<default>'}")
                    for entry in namespace:
                        entry_count += 1
                        all_strings.append(entry.translation)
                        string_keys.append((namespace.name, entry.key))
                        # 限制日志数量以避免过多输出
                        if entry_count <= 10 or entry_count % 100 == 0:
                            self.log(f"  条目 {entry_count}: {entry.key} = {entry.translation[:50]}{'...' if len(entry.translation) > 50 else ''}")
                
                total_strings = len(all_strings)
                elapsed = time.time() - start_time
                self.log(f"文本收集完成,耗时: {elapsed:.2f}秒")
                self.log(f"总共找到 {total_strings} 个字符串需要翻译 (命名空间数: {namespace_count})")
            except Exception as e:
                elapsed = time.time() - start_time
                error_msg = f"文本收集失败,耗时: {elapsed:.2f}秒, 错误: {str(e)}"
                self.log(error_msg)
                raise Exception(f"文本收集失败: {str(e)}")
            
            # 首先从字典中获取已有翻译
            self.status_label.configure(text="正在查询字典...")
            self.log("正在从字典查询已有翻译...")
            
            # 使用较小的批次处理以避免界面冻结
            translated_dict = {}
            untranslated_strings = []
            
            batch_size = 100
            self.log(f"开始分批查询字典 (总数量: {len(all_strings)}, 批次大小: {batch_size})")
            
            for i in range(0, len(all_strings), batch_size):
                if not self.is_translating:
                    self.log("翻译已停止")
                    return
                    
                batch = all_strings[i:i+batch_size]
                self.log(f"查询字典批次 {i//batch_size + 1}/{(len(all_strings)-1)//batch_size + 1} (数量: {len(batch)})")
                
                start_time = time.time()
                try:
                    batch_translated, batch_untranslated = self.dictionary_manager.batch_translate(
                        batch, self.source_lang.get(), self.target_lang.get())
                    elapsed = time.time() - start_time
                    self.log(f"字典查询批次完成,耗时: {elapsed:.2f}秒")
                except Exception as e:
                    elapsed = time.time() - start_time
                    error_msg = f"字典查询批次失败,耗时: {elapsed:.2f}秒, 错误: {str(e)}"
                    self.log(error_msg)
                    # 即使字典查询失败,也将所有文本标记为未翻译
                    batch_translated = {}
                    batch_untranslated = batch
                
                translated_dict.update(batch_translated)
                untranslated_strings.extend(batch_untranslated)
                
                # 更新进度显示
                processed = min(i + batch_size, len(all_strings))
                self.update_progress(processed, len(all_strings), "查询字典")
                self.log(f"批次完成: 已翻译 {len(batch_translated)}, 未翻译 {len(batch_untranslated)}")
                time.sleep(0.01)  # 短暂延迟以允许UI更新
            
            self.log(f"字典查询完成: 已翻译 {len(translated_dict)}, 未翻译 {len(untranslated_strings)}")
            
            # 更新LocRes对象(已翻译的字符串)
            completed_count = 0
            self.log("应用字典翻译结果...")
            self.status_label.configure(text="应用字典翻译...")
            
            for original_text, translated_text in translated_dict.items():
                # 找到对应的键
                for namespace_name, key in string_keys:
                    # 查找命名空间和条目
                    namespace = locres[namespace_name]
                    if namespace and namespace[key] and namespace[key].translation == original_text:
                        # 更新LocRes对象
                        namespace[key].translation = translated_text
                        break
                completed_count += 1
                if completed_count % 50 == 0 or completed_count == len(translated_dict):
                    self.update_progress(completed_count, len(translated_dict), "应用字典翻译")
                    self.log(f"应用字典翻译: {completed_count}/{len(translated_dict)}")
                if not self.is_translating:
                    self.log("翻译已停止")
                    return
            
            self.log("字典翻译应用完成")
            
            # 翻译剩余的字符串
            if untranslated_strings and self.is_translating:
                self.log(f"开始使用AI翻译剩余的 {len(untranslated_strings)} 个字符串...")
                self.status_label.configure(text="正在AI翻译...")
                
                # 分批翻译以避免超时
                batch_size = max(1, self.threads.get())
                self.log(f"AI翻译批次大小: {batch_size}")
                
                for i in range(0, len(untranslated_strings), batch_size):
                    if not self.is_translating:
                        self.log("翻译已停止")
                        return
                    
                    batch = untranslated_strings[i:i+batch_size]
                    self.log(f"AI翻译批次 {i//batch_size + 1}/{(len(untranslated_strings)-1)//batch_size + 1} (数量: {len(batch)})")
                    
                    # 批量翻译
                    start_time = time.time()
                    try:
                        results, errors = self.translator.batch_translate(
                            batch, self.source_lang.get(), self.target_lang.get(), self.threads.get())
                        elapsed = time.time() - start_time
                        self.log(f"AI翻译批次完成,耗时: {elapsed:.2f}秒")
                    except Exception as e:
                        elapsed = time.time() - start_time
                        error_msg = f"AI翻译批次失败,耗时: {elapsed:.2f}秒, 错误: {str(e)}"
                        self.log(error_msg)
                        # 如果AI翻译失败,将所有结果标记为错误
                        results = ["" for _ in batch]
                        errors = [str(e) for _ in batch]
                    
                    # 处理翻译结果并更新LocRes对象
                    for j, (original_text, translated_text, error) in enumerate(zip(batch, results, errors)):
                        if not self.is_translating:
                            self.log("翻译已停止")
                            return
                        
                        # 找到对应的键并更新LocRes对象
                        key_found = False
                        for namespace_name, key in string_keys:
                            namespace = locres[namespace_name]
                            if namespace and namespace[key] and namespace[key].translation == original_text:
                                key_found = True
                                if error:
                                    self.log(f"翻译失败 [{namespace_name}::{key}]: {error}")
                                else:
                                    # 更新LocRes对象
                                    namespace[key].translation = translated_text
                                    # 添加到字典
                                    try:
                                        self.dictionary_manager.add_translation(
                                            original_text, translated_text, 
                                            self.source_lang.get(), self.target_lang.get())
                                    except Exception as e:
                                        self.log(f"添加字典条目失败 [{namespace_name}::{key}]: {e}")
                                break
                        
                        if not key_found:
                            self.log(f"警告: 未找到字符串 '{original_text[:50]}{'...' if len(original_text) > 50 else ''}' 的键")
                        
                        completed_count += 1
                        if completed_count % 10 == 0 or completed_count == total_strings:
                            self.update_progress(completed_count, total_strings, "AI翻译中")
                            self.log(f"AI翻译进度: {completed_count}/{total_strings}")
                        time.sleep(0.01)  # 短暂延迟以允许UI更新
            
            if not self.is_translating:
                self.log("翻译已停止")
                return
            
            # 创建新的LocRes文件
            self.log(f"正在创建翻译后的LocRes文件: {self.output_file.get()}")
            self.status_label.configure(text="正在保存文件...")
            
            start_time = time.time()
            try:
                locres.create_locres(self.output_file.get())
                elapsed = time.time() - start_time
                self.log(f"LocRes文件创建完成,耗时: {elapsed:.2f}秒")
            except Exception as e:
                elapsed = time.time() - start_time
                error_msg = f"LocRes文件创建失败,耗时: {elapsed:.2f}秒, 错误: {str(e)}"
                self.log(error_msg)
                raise Exception(f"LocRes文件创建失败: {str(e)}")
            
            self.log(f"\n翻译完成!")
            self.log(f"总计: {total_strings} 个字符串")
            self.log(f"字典中已有翻译: {len(translated_dict)} 个字符串")
            self.log(f"AI新翻译: {len(untranslated_strings)} 个字符串")
            self.log(f"输出文件: {self.output_file.get()}")
            
            # 显示字典统计信息
            try:
                stats = self.dictionary_manager.get_dictionary_stats()
                self.log(f"字典统计信息: {stats}")
            except Exception as e:
                self.log(f"获取字典统计信息失败: {e}")
            
            self.status_label.configure(text="翻译完成")
            messagebox.showinfo("完成", "翻译已完成!")
            
        except Exception as e:
            error_msg = f"翻译过程中发生错误: {str(e)}"
            self.log(error_msg)
            self.status_label.configure(text="翻译出错")
            messagebox.showerror("错误", f"翻译过程中发生错误:\n{str(e)}")
        
        finally:
            # 关闭数据库连接
            if self.dictionary_manager:
                try:
                    self.dictionary_manager.close()
                except Exception as e:
                    self.log(f"关闭字典管理器失败: {e}")
            
            # 恢复按钮状态
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self.is_translating = False
            self.log("=== 翻译过程结束 ===")
    
    def clear_log(self):
        """清空日志"""
        self.log_text.delete("1.0", "end")
    
    def run(self):
        """运行GUI"""
        self.root.mainloop()


def main():
    app = SimpleLocResTranslatorGUI()
    app.run()


if __name__ == "__main__":
    main()