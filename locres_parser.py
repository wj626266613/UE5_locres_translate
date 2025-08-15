#!/usr/bin/env python3
"""
UE5 LocRes 文件解析器
该模块可以解析和创建UE5的LocRes二进制文件,基于pylocres项目重构
"""

from enum import IntEnum
from typing import Iterator


LOCRES_MAGIC = b'\x0E\x14tugJ\x03\xFCJ\x15\x90\x9D\xC37\x7F\x1B'


class LocresVersion(IntEnum):
    Legacy = 0
    Compact = 1
    Optimized = 2
    CityHash = 3


class Entry:
    def __init__(self, key, translation, value, is_hash=True):
        self.key = key
        self.translation = translation
        self.hash = value if is_hash else self._str_crc32(value)
        
        self._string_index = None
    
    def _str_crc32(self, text):
        """计算字符串的CRC32哈希值"""
        # 简化实现,实际项目中应该使用完整的CRC32算法
        crc = 0xFFFFFFFF
        for char in text.encode('utf-16le'):
            crc ^= char
            for _ in range(8):
                if crc & 1:
                    crc = (crc >> 1) ^ 0xEDB88320
                else:
                    crc >>= 1
        return crc ^ 0xFFFFFFFF


class Namespace:
    def __init__(self, name):
        self.name = name
        self.entries = {}
    
    def __iter__(self) -> Iterator[Entry]:
        return iter(self.entries.values())
    
    def __len__(self) -> int:
        return len(self.entries)
    
    def __getitem__(self, key) -> Entry:
        try:
            return self.entries[key]
        except KeyError:
            return None
    
    def __contains__(self, key) -> bool:
        return key in self.entries
    
    def __repr__(self) -> str:
        return f"Namespace: [{self.name}]"
    
    def add(self, entry: Entry) -> None:
        self.entries[entry.key] = entry
    
    def remove(self, key: str) -> None:
        del self.entries[key]


class Reader:
    def __init__(self, file):
        if isinstance(file, str):
            self.file = open(file, 'rb')
        elif isinstance(file, bytes):
            from io import BytesIO
            self.file = BytesIO(file)
    
    def get_pos(self):
        return self.file.tell()
    
    def set_pos(self, position: int, end=False):
        self.file.seek(-position if end else position)
    
    def read(self, size: int):
        return self.file.read(size)
    
    def uint(self):
        return int.from_bytes(self.file.read(1), byteorder='little')
    
    def uint32(self):
        return int.from_bytes(self.file.read(4), byteorder='little')
    
    def uint64(self):
        return int.from_bytes(self.file.read(8), byteorder='little')
    
    def int(self):
        return int.from_bytes(self.file.read(1), byteorder='little', signed=True)
    
    def int32(self):
        return int.from_bytes(self.file.read(4), byteorder='little', signed=True)
    
    def int64(self):
        return int.from_bytes(self.file.read(8), byteorder='little', signed=True)
    
    def string(self):
        length = self.int32()
        string = ""
        
        if length > 0:
            string = self.file.read(length).decode('ascii', errors='replace')
        elif length < 0:
            string = self.file.read(length * -2).decode('utf-16le', errors='replace')
        elif length == 0:
            string = ""
            
        return string.rstrip('\x00')
    
    def close(self):
        self.file.close()


class Writer:
    def __init__(self, file=None):
        from io import BytesIO
        if isinstance(file, str):
            self.file = open(file, "wb")
        else:
            self.file = BytesIO()
    
    def get_pos(self):
        return self.file.tell()
    
    def set_pos(self, position: int, end=False):
        self.file.seek(-position if end else position)
    
    def write(self, data):
        self.file.write(data)
    
    def uint(self, value: int):
        self.file.write(value.to_bytes(1, 'little'))
    
    def uint32(self, value: int):
        self.file.write(value.to_bytes(4, 'little'))
    
    def uint64(self, value: int):
        self.file.write(value.to_bytes(8, 'little'))
    
    def int(self, value: int):
        self.file.write(value.to_bytes(1, 'little', signed=True))

    def int32(self, value: int):
        self.file.write(value.to_bytes(4, 'little', signed=True))
    
    def int64(self, value: int):
        self.file.write(value.to_bytes(8, 'little', signed=True))
    
    def _is_ascii(self, s):
        return all(ord(c) < 128 for c in s)
    
    def string(self, value: str, use_unicode=False):
        value += '\x00'
        if (not use_unicode) and self._is_ascii(value):
            self.uint32(len(value))
            self.write(value.encode("ascii"))
        else:
            length = int(len(value.encode("utf-16le")) / 2 * -1)
            self.int32(length)
            self.write(value.encode("utf-16le"))
    
    def close(self):
        self.file.close()


class LocResParser:
    """
    UE5 LocRes 文件解析器
    """
    
    def __init__(self):
        self.version = LocresVersion.CityHash
        self.namespaces = {}
        self._offset = None
        self._strings = []
    
    def __iter__(self) -> Iterator[Namespace]:
        return iter(self.namespaces.values())
    
    def __len__(self) -> int:
        return len(self.namespaces)
    
    def __getitem__(self, name) -> Namespace:
        try:
            return self.namespaces[name]
        except KeyError:
            return None
    
    def __contains__(self, name) -> bool:
        return name in self.namespaces
    
    def add(self, namespace: Namespace):
        self.namespaces[namespace.name] = namespace
    
    def remove(self, name: str):
        del self.namespaces[name]
    
    def parse(self, file_path):
        """
        解析LocRes文件
        """
        self.namespaces = {}
        self._offset = None
        self._strings = []
        
        self.reader = Reader(file_path)
        self._read_header()
        
        if self.version >= LocresVersion.Compact:
            self._read_strings()
        
        self._read_keys()
        self.reader.close()
    
    def _read_header(self):
        if self.reader.read(16) == LOCRES_MAGIC:
            self.version = LocresVersion(self.reader.uint())
            self._offset = self.reader.uint64()
        else:
            self.version = LocresVersion.Legacy
    
    def _read_strings(self):
        self.reader.set_pos(self._offset)
        string_count = self.reader.uint32()
        
        for i in range(string_count):
            string = self.reader.string()
            if self.version >= LocresVersion.Optimized:
                string_count = self.reader.uint32()
            self._strings.append(string)
    
    def _read_keys(self):
        if self.version == LocresVersion.Legacy:
            self.reader.set_pos(0)
        
        if self.version >= LocresVersion.Compact:
            self.reader.set_pos(25)
            
        if self.version >= LocresVersion.Optimized:
            entries_count = self.reader.uint32()
        
        namespace_count = self.reader.uint32()
        
        for i in range(namespace_count):
            if self.version >= LocresVersion.Optimized:
                namespace_key_hash = self.reader.uint32()
                
            namespace = Namespace(self.reader.string())
            self.add(namespace)
            key_count = self.reader.uint32()
            
            for j in range(key_count):
                if self.version >= LocresVersion.Optimized:
                    string_key_hash = self.reader.uint32()
                
                string_key = self.reader.string()
                source_string_hash = self.reader.uint32()
                
                if self.version >= LocresVersion.Compact:
                    string_index = self.reader.uint32()
                    entry = Entry(string_key, self._strings[string_index], source_string_hash)
                    namespace.add(entry)
                else:
                    translation = self.reader.string()
                    entry = Entry(string_key, translation, source_string_hash)
                    namespace.add(entry)
    
    def export_to_json(self, output_path):
        """
        将解析结果导出为JSON格式
        """
        import json
        
        data = {
            "version": self.version.value,
            "namespaces": {}
        }
        
        for namespace in self:
            data["namespaces"][namespace.name] = {}
            for entry in namespace:
                data["namespaces"][namespace.name][entry.key] = {
                    "translation": entry.translation,
                    "hash": entry.hash
                }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def import_from_json(self, input_path):
        """
        从JSON文件导入数据
        """
        import json
        
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        self.version = LocresVersion(data.get("version", LocresVersion.CityHash))
        self.namespaces = {}
        
        for name, namespace_data in data.get("namespaces", {}).items():
            namespace = Namespace(name)
            for key, entry_data in namespace_data.items():
                entry = Entry(key, entry_data["translation"], entry_data["hash"])
                namespace.add(entry)
            self.add(namespace)
    
    def create_locres(self, output_path):
        """
        创建新的LocRes文件
        """
        self.writer = Writer(output_path)
        
        self._write_header()
        self._make_string_dict()
        if self.version == LocresVersion.Legacy:
            self._save_legacy()
            self.writer.close()
            return
        self._write_keys()
        self._write_text()
        
        self.writer.close()
    
    def _write_header(self):
        if self.version >= LocresVersion.Compact:
            self.writer.write(LOCRES_MAGIC)
            self.writer.uint(self.version.value)
            self.writer.write(b'\x00' * 8)
    
    def _make_string_dict(self):
        self._strings = {}
        string_count = 0
        
        for namespace in self:
            for entry in namespace:
                string = entry.translation
                
                if entry.translation in self._strings:
                    self._strings[string][0] += 1
                else:
                    self._strings.update({string: [1, string_count]})
                    string_count += 1
        
        for namespace in self:
            for entry in namespace:
                entry._string_index = self._strings[entry.translation][1]
    
    def _write_keys(self):
        keys_count = 0
        for namespace in self:
            keys_count += len(namespace)
        if self.version >= LocresVersion.Optimized:
            self.writer.uint32(keys_count)
        self.writer.uint32(len(self))
        
        for namespace in self:
            # For simplicity, we're using CRC32 instead of CityHash
            if self.version >= LocresVersion.Optimized:
                namespace_hash = namespace.name.encode('utf-16le')
                self.writer.uint32(self._str_crc32(namespace.name))
                
            self.writer.string(namespace.name)
            self.writer.uint32(len(namespace))
            
            for entry in namespace:
                if self.version >= LocresVersion.Optimized:
                    self.writer.uint32(self._str_crc32(entry.key))
                
                self.writer.string(entry.key)
                self.writer.uint32(int(entry.hash))
                self.writer.uint32(entry._string_index)
    
    def _write_text(self):
        temp = self.writer.get_pos()
        self.writer.set_pos(17)
        self.writer.uint64(temp)
        self.writer.set_pos(temp)
        self.writer.uint32(len(self._strings))
        
        if self.version >= LocresVersion.Optimized:
            for string in self._strings:
                self.writer.string(string)
                self.writer.uint32(self._strings[string][0])
        else:
            for string in self._strings:
                self.writer.string(string)
    
    def _save_legacy(self):
        self.writer.uint32(len(self))
        
        for namespace in self:
            self.writer.string(namespace.name, use_unicode=True)
            self.writer.uint32(len(namespace))
            for entry in namespace:
                self.writer.string(entry.key)
                self.writer.uint32(entry.hash)
                self.writer.string(entry.translation)
    
    def _str_crc32(self, text):
        """计算字符串的CRC32哈希值"""
        crc = 0xFFFFFFFF
        for char in text.encode('utf-16le'):
            crc ^= char
            for _ in range(8):
                if crc & 1:
                    crc = (crc >> 1) ^ 0xEDB88320
                else:
                    crc >>= 1
        return crc ^ 0xFFFFFFFF