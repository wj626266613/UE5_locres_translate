#!/usr/bin/env python3
"""
AI翻译模块
该模块集成了智谱AI大模型进行文本翻译
"""

import os
import time
import threading
from zai import ZhipuAiClient
import zai


class ZhipuAITranslator:
    """
    智谱AI翻译器
    """
    
    def __init__(self, api_key=None):
        """
        初始化翻译器
        """
        self.api_key = api_key or os.getenv("d9562c32edb04be5ac9b1371d072aa46.RiTx8FV95M0CiJNN")
        if not self.api_key:
            raise ValueError("未提供API密钥,请设置ZAI_API_KEY环境变量或在初始化时传入api_key参数")
        
        self.client = ZhipuAiClient(api_key=self.api_key)
        self.lock = threading.Lock()
    
    def translate(self, text, source_lang, target_lang):
        """
        使用智谱AI翻译文本
        """
        if not text.strip():
            return text
        
        # 构造翻译提示
        prompt = f"""你是一位专业的虚幻引擎本地化翻译专家,特别擅长Unreal Engine 5引擎的本地化翻译工作.请按照以下要求将{source_lang}文本翻译为{target_lang}:

1. 准确传达原文的含义和语境,保持原文的语气和风格
2. 保留所有格式标记、占位符和特殊符号(如{{0}}, {{1}}, [DS_ViewDistQuality], </>, <br>, <br/> 等)
3. 对于引擎特定术语,请保持一致性
4. 确保翻译后的文本在引擎中读起来自然流畅
5. 不要添加原文中没有的标点符号或字符
6. 保持文本长度适中,避免因翻译过长导致界面显示问题

需要翻译的文本:
{text}"""
        
        try:
            with self.lock:
                response = self.client.chat.completions.create(
                    model="glm-4-flash",
                    messages=[
                        {"role": "system", "content": f"""你是一个专业的虚幻5引擎本地化翻译专家,精通{source_lang}和{target_lang}.
你特别擅长Unreal Engine 5引擎的本地化工作,能够准确处理引擎文本中的各种占位符、格式标记和特殊符号.
你的任务是提供准确、自然且符合开发者语境的翻译,同时保持原文格式和术语的一致性."""},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=4096
                )
            
            translated_text = response.choices[0].message.content
            return translated_text
        except zai.core.APIStatusError as err:
            raise Exception(f"API状态错误: {err}")
        except zai.core.APITimeoutError as err:
            raise Exception(f"请求超时: {err}")
        except Exception as err:
            raise Exception(f"翻译出错: {err}")
    
    def batch_translate(self, texts, source_lang, target_lang, max_workers=5):
        """
        批量翻译文本列表
        """
        results = [None] * len(texts)
        errors = [None] * len(texts)
        
        def translate_single(index, text):
            try:
                results[index] = self.translate(text, source_lang, target_lang)
            except Exception as e:
                errors[index] = str(e)
        
        # 创建并启动线程
        threads = []
        for i, text in enumerate(texts):
            if len(threads) >= max_workers:
                # 等待一些线程完成
                for t in threads[:max_workers//2]:
                    t.join()
                threads = threads[max_workers//2:]
            
            thread = threading.Thread(target=translate_single, args=(i, text))
            thread.start()
            threads.append(thread)
            time.sleep(0.1)  # 短暂延迟避免请求过于频繁
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        return results, errors


def get_translator(translator_type="zhipu", **kwargs):
    """
    获取翻译器实例
    """
    if translator_type == "zhipu":
        return ZhipuAITranslator(**kwargs)
    else:
        raise ValueError(f"不支持的翻译器类型: {translator_type}")