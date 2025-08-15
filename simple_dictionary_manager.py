#!/usr/bin/env python3
"""
简化版字典管理器
该模块用于保存和加载翻译字典,以便复用翻译结果
"""

import json
import os
import threading
import time


class SimpleDictionaryManager:
    """
    简化版翻译字典管理器
    """
    
    def __init__(self, dict_file="translation_dictionary.json"):
        self.dict_file = dict_file
        self.lock = threading.Lock()
        self.dictionary = {}  # 不从文件加载,避免IO问题
        print(f"[SimpleDictionaryManager] 初始化完成,字典文件: {dict_file}")
    
    def _save_dictionary(self):
        """
        保存字典数据 - 最简化版本
        """
        print(f"[SimpleDictionaryManager] 开始保存字典到文件: {self.dict_file}")
        start_time = time.time()
        try:
            # 确保目录存在
            dict_dir = os.path.dirname(self.dict_file)
            if dict_dir and not os.path.exists(dict_dir):
                print(f"[SimpleDictionaryManager] 创建目录: {dict_dir}")
                os.makedirs(dict_dir)
            
            # 直接写入文件
            with self.lock:
                with open(self.dict_file, 'w', encoding='utf-8') as f:
                    json.dump(self.dictionary, f, ensure_ascii=False, indent=2)
            
            elapsed = time.time() - start_time
            print(f"[SimpleDictionaryManager] 字典保存完成,耗时: {elapsed:.2f}秒")
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[SimpleDictionaryManager] 字典保存失败,耗时: {elapsed:.2f}秒, 错误: {e}")
            # 不抛出异常,避免中断主流程
    
    def add_translation(self, source_text, target_text, source_lang, target_lang):
        """
        添加翻译到字典
        """
        key = f"{source_lang}-{target_lang}"
        print(f"[SimpleDictionaryManager] 添加翻译条目: {source_lang} -> {target_lang}")
        
        with self.lock:
            if key not in self.dictionary:
                self.dictionary[key] = {}
            
            self.dictionary[key][source_text] = target_text
            # 尝试保存字典,但不强制要求成功
            try:
                self._save_dictionary()
            except:
                print("[SimpleDictionaryManager] 字典保存失败,但继续执行")
    
    def get_translation(self, source_text, source_lang, target_lang):
        """
        从字典获取翻译
        """
        key = f"{source_lang}-{target_lang}"
        print(f"[SimpleDictionaryManager] 查询翻译: {source_lang} -> {target_lang}")
        
        if key in self.dictionary and source_text in self.dictionary[key]:
            result = self.dictionary[key][source_text]
            print(f"[SimpleDictionaryManager] 找到翻译结果")
            return result
        print("[SimpleDictionaryManager] 未找到翻译结果")
        return None
    
    def batch_translate(self, texts, source_lang, target_lang):
        """
        批量从字典获取翻译
        返回: (已翻译的文本字典, 未翻译的文本列表)
        """
        print(f"[SimpleDictionaryManager] 开始批量翻译查询: {source_lang} -> {target_lang}, 文本数量: {len(texts)}")
        start_time = time.time()
        
        translated = {}
        untranslated = []
        
        key = f"{source_lang}-{target_lang}"
        print(f"[SimpleDictionaryManager] 查询语言对: {key}")
        
        # 优化查找过程
        if key in self.dictionary:
            lang_dict = self.dictionary[key]
            print(f"[SimpleDictionaryManager] 语言对包含 {len(lang_dict)} 个条目")
            
            for i, text in enumerate(texts):
                if i % 100 == 0:
                    print(f"[SimpleDictionaryManager] 处理进度: {i}/{len(texts)}")
                    
                if text in lang_dict:
                    translated[text] = lang_dict[text]
                else:
                    untranslated.append(text)
        else:
            untranslated = texts
        
        elapsed = time.time() - start_time
        print(f"[SimpleDictionaryManager] 批量翻译查询完成,耗时: {elapsed:.2f}秒")
        print(f"[SimpleDictionaryManager] 已翻译: {len(translated)}, 未翻译: {len(untranslated)}")
        return translated, untranslated
    
    def get_dictionary_stats(self):
        """
        获取字典统计信息
        """
        stats = {}
        for lang_pair, translations in self.dictionary.items():
            stats[lang_pair] = len(translations)
        print(f"[SimpleDictionaryManager] 字典统计信息: {stats}")
        return stats