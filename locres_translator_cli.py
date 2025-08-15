#!/usr/bin/env python3
"""
UE5 LocRes 命令行翻译工具
该工具可以使用AI大模型翻译UE5的LocRes文件
"""

import argparse
import os
import sys
import time
import threading
from locres_parser import LocResParser
from ai_translator import get_translator
from progress_manager import ProgressManager
from dictionary_manager import DictionaryManager


def translate_locres(input_file, output_file, source_lang, target_lang, 
                     api_key, threads=5, dict_file=None, progress_file=None):
    """
    翻译LocRes文件
    """
    # 初始化管理器
    progress_manager = ProgressManager(progress_file or "translation_progress.json")
    dictionary_manager = DictionaryManager(dict_file or "translation_dictionary.json")
    
    # 初始化翻译器
    translator = get_translator("zhipu", api_key=api_key)
    
    # 解析LocRes文件
    print(f"正在解析LocRes文件: {input_file}")
    locres = LocResParser()
    locres.parse(input_file)
    
    # 生成文件ID
    file_id = os.path.basename(input_file)
    
    # 收集所有需要翻译的文本
    all_strings = []
    string_keys = []
    for namespace in locres:
        for entry in namespace:
            all_strings.append(entry.translation)
            string_keys.append((namespace.name, entry.key))
    
    total_strings = len(all_strings)
    print(f"总共找到 {total_strings} 个字符串需要翻译")
    
    # 初始化进度
    progress_manager.init_progress(file_id, total_strings)
    
    # 首先从字典中获取已有翻译
    translated_dict, untranslated_strings = dictionary_manager.batch_translate(
        all_strings, source_lang, target_lang)
    
    print(f"从字典中找到 {len(translated_dict)} 个已翻译字符串")
    print(f"需要翻译 {len(untranslated_strings)} 个新字符串")
    
    # 更新进度(已翻译的字符串)
    for original_text, translated_text in translated_dict.items():
        # 找到对应的键
        for namespace, key in string_keys:
            if locres.strings[namespace][key] == original_text:
                progress_manager.update_progress(file_id, f"{namespace}::{key}", translated_text)
                # 更新LocRes对象
                namespace[key].translation = translated_text
                break
    
    # 翻译剩余的字符串
    if untranslated_strings:
        print(f"开始使用AI翻译剩余的 {len(untranslated_strings)} 个字符串...")
        
        # 批量翻译
        results, errors = translator.batch_translate(untranslated_strings, source_lang, target_lang, threads)
        
        # 处理翻译结果
        for i, (original_text, translated_text, error) in enumerate(zip(untranslated_strings, results, errors)):
            # 找到对应的键
            key_found = False
            for namespace, key in string_keys:
                if locres.strings[namespace][key] == original_text:
                    key_found = True
                    if error:
                        print(f"翻译失败 [{namespace}::{key}]: {error}")
                        progress_manager.update_progress(file_id, f"{namespace}::{key}", error=error)
                    else:
                        # 更新LocRes对象
                        namespace[key].translation = translated_text
                        # 添加到字典
                        dictionary_manager.add_translation(original_text, translated_text, source_lang, target_lang)
                        # 更新进度
                        progress_manager.update_progress(file_id, f"{namespace}::{key}", translated_text)
                    break
            
            if not key_found:
                print(f"警告: 未找到字符串 '{original_text}' 的键")
    
    # 更新语言代码
    locres.locale = target_lang
    
    # 创建新的LocRes文件
    print(f"正在创建翻译后的LocRes文件: {output_file}")
    locres.create_locres(output_file)
    
    # 标记为完成
    progress_manager.mark_as_completed(file_id)
    
    # 显示统计信息
    progress = progress_manager.get_progress(file_id)
    print(f"\n翻译完成!")
    print(f"总计: {progress.get('total', 0)} 个字符串")
    print(f"成功: {progress.get('completed', 0)} 个字符串")
    print(f"失败: {progress.get('failed', 0)} 个字符串")
    print(f"输出文件: {output_file}")


def retry_failed(input_file, output_file, source_lang, target_lang, 
                 api_key, threads=5, dict_file=None, progress_file=None):
    """
    重试失败的翻译项
    """
    # 初始化管理器
    progress_manager = ProgressManager(progress_file or "translation_progress.json")
    dictionary_manager = DictionaryManager(dict_file or "translation_dictionary.json")
    
    # 初始化翻译器
    translator = get_translator("zhipu", api_key=api_key)
    
    # 生成文件ID
    file_id = os.path.basename(input_file)
    
    # 获取失败项
    failed_items = progress_manager.get_failed_items(file_id)
    if not failed_items:
        print("没有失败的翻译项需要重试")
        return
    
    print(f"找到 {len(failed_items)} 个失败项,开始重试...")
    
    # 重新翻译失败项
    for item in failed_items:
        key = item["key"]
        # 解析命名空间和键名
        if "::" in key:
            namespace_name, key_name = key.split("::", 1)
        else:
            namespace_name, key_name = "", key
        
        try:
            # 这里需要重新加载原始文件以获取原始文本
            locres = LocResParser()
            locres.parse(input_file)
            
            original_text = locres.strings.get(namespace, {}).get(key_name, "")
            if not original_text:
                print(f"警告: 无法找到原始文本 [{key}]")
                continue
            
            # 翻译
            translated_text = translator.translate(original_text, source_lang, target_lang)
            
            # 更新字典
            dictionary_manager.add_translation(original_text, translated_text, source_lang, target_lang)
            
            # 更新进度
            progress_manager.update_progress(file_id, key, translated_text)
            
            print(f"重试成功: [{key}]")
        except Exception as e:
            print(f"重试失败 [{key}]: {e}")
            progress_manager.update_progress(file_id, key, error=e)


def main():
    parser = argparse.ArgumentParser(description='UE5 LocRes 文件AI翻译工具')
    parser.add_argument('input', help='输入的LocRes文件路径')
    parser.add_argument('output', help='输出的LocRes文件路径')
    parser.add_argument('--source-lang', default='en', help='源语言代码 (默认: en)')
    parser.add_argument('--target-lang', required=True, help='目标语言代码')
    parser.add_argument('--api-key', required=True, help='智谱AI API密钥')
    parser.add_argument('--threads', type=int, default=5, help='翻译线程数 (默认: 5)')
    parser.add_argument('--dict-file', help='字典文件路径')
    parser.add_argument('--progress-file', help='进度文件路径')
    parser.add_argument('--retry-failed', action='store_true', help='重试失败的翻译项')
    
    args = parser.parse_args()
    
    # 检查输入文件是否存在
    if not os.path.exists(args.input):
        print(f"错误: 输入文件 {args.input} 不存在")
        sys.exit(1)
    
    try:
        if args.retry_failed:
            retry_failed(
                args.input, args.output, args.source_lang, args.target_lang,
                args.api_key, args.threads, args.dict_file, args.progress_file
            )
        else:
            translate_locres(
                args.input, args.output, args.source_lang, args.target_lang,
                args.api_key, args.threads, args.dict_file, args.progress_file
            )
    except Exception as e:
        print(f"翻译过程中发生错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()