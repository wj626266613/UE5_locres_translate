#!/usr/bin/env python3
"""
进度管理器
该模块用于记录翻译进度，支持断点续传和失败重试
"""

import json
import os
import threading
import time


class ProgressManager:
    """
    翻译进度管理器
    """
    
    def __init__(self, progress_file="translation_progress.json"):
        self.progress_file = progress_file
        self.lock = threading.Lock()
        self.progress_data = {}  # 不从文件加载，避免IO问题
        print(f"[ProgressManager] 初始化完成，进度文件: {progress_file}")
    
    def _save_progress(self):
        """
        保存进度数据 - 简化版本
        """
        print(f"[ProgressManager] 开始保存进度到文件: {self.progress_file}")
        start_time = time.time()
        try:
            # 确保目录存在
            progress_dir = os.path.dirname(self.progress_file)
            if progress_dir and not os.path.exists(progress_dir):
                print(f"[ProgressManager] 创建目录: {progress_dir}")
                os.makedirs(progress_dir)
            
            # 直接写入文件，不使用临时文件
            print(f"[ProgressManager] 直接写入文件: {self.progress_file}")
            with self.lock:
                with open(self.progress_file, 'w', encoding='utf-8') as f:
                    json.dump(self.progress_data, f, ensure_ascii=False, indent=2)
                
            elapsed = time.time() - start_time
            print(f"[ProgressManager] 进度保存完成，耗时: {elapsed:.2f}秒")
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[ProgressManager] 进度保存失败，耗时: {elapsed:.2f}秒, 错误: {e}")
            import traceback
            print(f"[ProgressManager] 详细错误信息: {traceback.format_exc()}")
    
    def init_progress(self, file_id, total_items):
        """
        初始化进度记录
        """
        print(f"[ProgressManager] 初始化进度记录: file_id={file_id}, total_items={total_items}")
        start_time = time.time()
        
        try:
            with self.lock:
                if file_id not in self.progress_data:
                    self.progress_data[file_id] = {
                        "total": total_items,
                        "completed": 0,
                        "failed": 0,
                        "items": {}
                    }
                    print("[ProgressManager] 创建新的进度记录")
                else:
                    # 重置现有记录
                    self.progress_data[file_id]["total"] = total_items
                    self.progress_data[file_id]["completed"] = 0
                    self.progress_data[file_id]["failed"] = 0
                    self.progress_data[file_id]["items"] = {}
                    print("[ProgressManager] 重置现有进度记录")
                
                # 尝试保存，但不强制要求成功
                try:
                    save_start_time = time.time()
                    self._save_progress()
                    save_elapsed = time.time() - save_start_time
                    print(f"[ProgressManager] 进度保存耗时: {save_elapsed:.2f}秒")
                except:
                    print("[ProgressManager] 进度保存失败，但继续执行")
            
            elapsed = time.time() - start_time
            print(f"[ProgressManager] 进度初始化完成，耗时: {elapsed:.2f}秒")
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[ProgressManager] 进度初始化失败，耗时: {elapsed:.2f}秒, 错误: {e}")
            import traceback
            print(f"[ProgressManager] 详细错误信息: {traceback.format_exc()}")
            raise  # 重新抛出异常，让调用者知道初始化失败
    
    def update_progress(self, file_id, key, translated_text=None, error=None):
        """
        更新进度
        """
        print(f"[ProgressManager] 更新进度: file_id={file_id}, key={key[:50]}{'...' if len(key) > 50 else ''}")
        start_time = time.time()
        
        try:
            with self.lock:
                if file_id not in self.progress_data:
                    print("[ProgressManager] 文件ID不存在于进度数据中")
                    return
                
                item_key = key
                if item_key not in self.progress_data[file_id]["items"]:
                    # 新条目
                    if error:
                        self.progress_data[file_id]["failed"] += 1
                        print("[ProgressManager] 新增失败条目")
                    else:
                        self.progress_data[file_id]["completed"] += 1
                        print("[ProgressManager] 新增完成条目")
                else:
                    # 更新现有条目
                    old_item = self.progress_data[file_id]["items"][item_key]
                    if old_item.get("error") and not error:
                        # 从失败变为成功
                        self.progress_data[file_id]["failed"] -= 1
                        self.progress_data[file_id]["completed"] += 1
                        print("[ProgressManager] 条目从失败变为成功")
                    elif not old_item.get("error") and error:
                        # 从成功变为失败
                        self.progress_data[file_id]["completed"] -= 1
                        self.progress_data[file_id]["failed"] += 1
                        print("[ProgressManager] 条目从成功变为失败")
                
                # 更新条目信息
                self.progress_data[file_id]["items"][item_key] = {
                    "key": key,
                    "translated_text": translated_text,
                    "error": str(error) if error else None,
                    "timestamp": time.time()
                }
                
                # 尝试保存进度
                try:
                    self._save_progress()
                except:
                    print("[ProgressManager] 进度保存失败，但继续执行")
            
            elapsed = time.time() - start_time
            print(f"[ProgressManager] 进度更新完成，耗时: {elapsed:.2f}秒")
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[ProgressManager] 进度更新失败，耗时: {elapsed:.2f}秒, 错误: {e}")
            import traceback
            print(f"[ProgressManager] 详细错误信息: {traceback.format_exc()}")
    
    def get_progress(self, file_id):
        """
        获取进度信息
        """
        print(f"[ProgressManager] 获取进度信息: file_id={file_id}")
        with self.lock:
            return self.progress_data.get(file_id, {})
    
    def mark_as_completed(self, file_id):
        """
        标记为完成
        """
        print(f"[ProgressManager] 标记为完成: file_id={file_id}")
        start_time = time.time()
        
        try:
            with self.lock:
                if file_id in self.progress_data:
                    # 可以在这里添加完成时间戳等信息
                    self.progress_data[file_id]["completed_at"] = time.time()
                    self._save_progress()  # 完成时保存
                    print("[ProgressManager] 完成标记已保存")
                else:
                    print("[ProgressManager] 文件ID不存在于进度数据中")
            
            elapsed = time.time() - start_time
            print(f"[ProgressManager] 完成标记处理完成，耗时: {elapsed:.2f}秒")
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"[ProgressManager] 完成标记处理失败，耗时: {elapsed:.2f}秒, 错误: {e}")
            import traceback
            print(f"[ProgressManager] 详细错误信息: {traceback.format_exc()}")
    
    def get_failed_items(self, file_id):
        """
        获取失败项列表
        """
        print(f"[ProgressManager] 获取失败项列表: file_id={file_id}")
        failed_items = []
        with self.lock:
            if file_id in self.progress_data:
                for item_key, item_data in self.progress_data[file_id].get("items", {}).items():
                    if item_data.get("error"):
                        failed_items.append(item_data)
        print(f"[ProgressManager] 找到 {len(failed_items)} 个失败项")
        return failed_items
    
    def clear_progress(self, file_id=None):
        """
        清除进度数据
        """
        print(f"[ProgressManager] 清除进度数据: file_id={file_id}")
        with self.lock:
            if file_id:
                if file_id in self.progress_data:
                    del self.progress_data[file_id]
                    print(f"[ProgressManager] 删除文件 {file_id} 的进度数据")
            else:
                self.progress_data = {}
                print("[ProgressManager] 清空所有进度数据")
            self._save_progress()  # 清除时保存
        print("[ProgressManager] 进度数据清除完成")