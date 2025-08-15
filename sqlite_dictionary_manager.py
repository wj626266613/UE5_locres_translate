#!/usr/bin/env python3
"""
SQLite字典管理器
该模块使用SQLite数据库保存和加载翻译字典，以避免文件I/O卡死问题
"""

import sqlite3
import threading
import time
import os


class SQLiteDictionaryManager:
    """
    基于SQLite的翻译字典管理器
    """
    
    def __init__(self, db_file="translation_dictionary.db"):
        self.db_file = db_file
        self.lock = threading.Lock()
        self.conn = None
        self._init_database()
        print(f"[SQLiteDictionaryManager] 初始化完成，数据库文件: {db_file}")
    
    def _init_database(self):
        """
        初始化数据库
        """
        print(f"[SQLiteDictionaryManager] 初始化数据库: {self.db_file}")
        try:
            # 确保目录存在
            db_dir = os.path.dirname(self.db_file)
            if db_dir and not os.path.exists(db_dir):
                print(f"[SQLiteDictionaryManager] 创建目录: {db_dir}")
                os.makedirs(db_dir)
            
            # 连接数据库
            self.conn = sqlite3.connect(self.db_file, check_same_thread=False)
            
            # 创建表
            with self.lock:
                cursor = self.conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS translations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        source_lang TEXT NOT NULL,
                        target_lang TEXT NOT NULL,
                        source_text TEXT NOT NULL,
                        target_text TEXT NOT NULL,
                        timestamp REAL NOT NULL,
                        UNIQUE(source_lang, target_lang, source_text)
                    )
                ''')
                
                # 创建索引以提高查询性能
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_langs_text ON translations 
                    (source_lang, target_lang, source_text)
                ''')
                
                self.conn.commit()
            
            print("[SQLiteDictionaryManager] 数据库初始化完成")
        except Exception as e:
            print(f"[SQLiteDictionaryManager] 数据库初始化失败: {e}")
            raise
    
    def add_translation(self, source_text, target_text, source_lang, target_lang):
        """
        添加翻译到字典
        """
        print(f"[SQLiteDictionaryManager] 添加翻译条目: {source_lang} -> {target_lang}")
        start_time = time.time()
        
        try:
            with self.lock:
                cursor = self.conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO translations 
                    (source_lang, target_lang, source_text, target_text, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (source_lang, target_lang, source_text, target_text, time.time()))
                
                self.conn.commit()
            
            elapsed = time.time() - start_time
            print(f"[SQLiteDictionaryManager] 翻译条目添加完成，耗时: {elapsed:.2f}秒")
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[SQLiteDictionaryManager] 翻译条目添加失败，耗时: {elapsed:.2f}秒, 错误: {e}")
            # 不抛出异常，避免中断主流程
    
    def get_translation(self, source_text, source_lang, target_lang):
        """
        从字典获取翻译
        """
        print(f"[SQLiteDictionaryManager] 查询翻译: {source_lang} -> {target_lang}")
        start_time = time.time()
        
        try:
            with self.lock:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT target_text FROM translations 
                    WHERE source_lang = ? AND target_lang = ? AND source_text = ?
                ''', (source_lang, target_lang, source_text))
                
                result = cursor.fetchone()
                elapsed = time.time() - start_time
                
                if result:
                    print(f"[SQLiteDictionaryManager] 找到翻译结果，耗时: {elapsed:.2f}秒")
                    return result[0]
                else:
                    print(f"[SQLiteDictionaryManager] 未找到翻译结果，耗时: {elapsed:.2f}秒")
                    return None
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[SQLiteDictionaryManager] 翻译查询失败，耗时: {elapsed:.2f}秒, 错误: {e}")
            return None
    
    def batch_translate(self, texts, source_lang, target_lang):
        """
        批量从字典获取翻译
        返回: (已翻译的文本字典, 未翻译的文本列表)
        """
        print(f"[SQLiteDictionaryManager] 开始批量翻译查询: {source_lang} -> {target_lang}, 文本数量: {len(texts)}")
        start_time = time.time()
        
        try:
            translated = {}
            untranslated = []
            
            with self.lock:
                cursor = self.conn.cursor()
                
                # 使用IN查询优化性能
                placeholders = ','.join(['?' for _ in texts])
                query = f'''
                    SELECT source_text, target_text FROM translations 
                    WHERE source_lang = ? AND target_lang = ? AND source_text IN ({placeholders})
                '''
                
                params = [source_lang, target_lang] + texts
                cursor.execute(query, params)
                
                # 收集已翻译的文本
                for row in cursor.fetchall():
                    translated[row[0]] = row[1]
                
                # 确定未翻译的文本
                untranslated = [text for text in texts if text not in translated]
            
            elapsed = time.time() - start_time
            print(f"[SQLiteDictionaryManager] 批量翻译查询完成，耗时: {elapsed:.2f}秒")
            print(f"[SQLiteDictionaryManager] 已翻译: {len(translated)}, 未翻译: {len(untranslated)}")
            return translated, untranslated
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[SQLiteDictionaryManager] 批量翻译查询失败，耗时: {elapsed:.2f}秒, 错误: {e}")
            # 如果查询失败，将所有文本标记为未翻译
            return {}, texts
    
    def get_dictionary_stats(self):
        """
        获取字典统计信息
        """
        print(f"[SQLiteDictionaryManager] 获取字典统计信息")
        start_time = time.time()
        
        try:
            with self.lock:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT source_lang, target_lang, COUNT(*) as count 
                    FROM translations 
                    GROUP BY source_lang, target_lang
                ''')
                
                stats = {}
                for row in cursor.fetchall():
                    lang_pair = f"{row[0]}-{row[1]}"
                    stats[lang_pair] = row[2]
            
            elapsed = time.time() - start_time
            print(f"[SQLiteDictionaryManager] 字典统计信息获取完成，耗时: {elapsed:.2f}秒: {stats}")
            return stats
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[SQLiteDictionaryManager] 字典统计信息获取失败，耗时: {elapsed:.2f}秒, 错误: {e}")
            return {}
    
    def close(self):
        """
        关闭数据库连接
        """
        print(f"[SQLiteDictionaryManager] 关闭数据库连接")
        try:
            if self.conn:
                self.conn.close()
                print("[SQLiteDictionaryManager] 数据库连接已关闭")
        except Exception as e:
            print(f"[SQLiteDictionaryManager] 关闭数据库连接失败: {e}")