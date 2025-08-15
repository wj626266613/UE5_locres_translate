# UE5 LocRes 可视化翻译工具

这是一款专门用于翻译 Unreal Engine 5 (UE5) LocRes 文件的可视化工具.它能够解析 LocRes 二进制文件,使用 AI 大模型进行多线程翻译,并提供图形化界面方便用户操作.

## 功能特点

- **可视化界面**:基于 CustomTkinter 的现代图形界面
- **AI大模型翻译**:集成智谱AI的GLM大模型进行高质量翻译
- **多线程处理**:支持多线程并发翻译,提高处理效率
- **字典功能**:使用 SQLite 数据库保存翻译字典,避免重复翻译
- **断点续传**:自动记录翻译进度(在完整版中支持)

## 核心组件

1. **LocRes解析器** (`locres_parser.py`):解析和创建UE5的LocRes二进制文件
2. **AI翻译模块** (`ai_translator.py`):集成智谱AI大模型进行文本翻译
3. **SQLite字典管理器** (`sqlite_dictionary_manager.py`):使用SQLite数据库保存和查询翻译字典
4. **图形界面** (`simple_gui_translator.py`):提供用户友好的操作界面

## 安装和配置

1. 安装依赖:
   ```bash
   pip install -r requirements.txt
   ```

2. 获取智谱AI API密钥:
   - 访问 [智谱AI开放平台](https://open.bigmodel.cn/)
   - 注册并登录账户
   - 在API Keys管理页面创建API Key

## 使用方法

### 图形界面使用
```bash
python simple_gui_translator.py
```

在图形界面中:
1. 选择要翻译的LocRes输入文件
2. 指定翻译后的LocRes输出文件
3. 设置源语言和目标语言(默认为英文到中文)
4. 输入您的智谱AI API密钥
5. 设置翻译线程数(默认为5)
6. 指定字典数据库文件(可选)
7. 点击"开始翻译"按钮启动翻译过程

## 技术说明

### LocRes文件解析
工具使用改进的LocRes解析器,支持所有已知的LocRes文件格式版本(Legacy、Compact、Optimized、CityHash),能够正确处理UE5 LocRes文件的复杂结构.

### AI翻译
集成智谱AI的GLM大模型,提供高质量的翻译服务.支持多线程并发翻译,显著提高翻译效率.

### 字典管理
使用SQLite数据库存储翻译字典,相比JSON文件具有更好的性能和并发处理能力,避免了文件I/O操作可能导致的卡顿问题.

## 项目文件说明

- `simple_gui_translator.py`:主要的图形界面程序(最终版本)
- `locres_parser.py`:LocRes文件解析器
- `ai_translator.py`:AI翻译模块
- `sqlite_dictionary_manager.py`:SQLite字典管理器
- `requirements.txt`:项目依赖列表

## 历史版本

项目早期版本包含更复杂的功能,如进度管理器和基于JSON文件的字典管理器,但因为文件I/O操作存在卡顿问题,所以简化为当前版本.

## 注意事项

1. 确保有足够的API调用额度
2. 大量文本翻译可能需要较长时间
3. 建议先备份原始LocRes文件
4. 某些游戏特定术语可能需要人工校对