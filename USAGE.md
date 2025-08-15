# UE5 LocRes 翻译工具使用说明

## 安装

1. 确保已安装 Python 3.8 或更高版本
2. 克隆或下载本项目
3. 安装依赖包：
```bash
pip install -r requirements.txt
```

## 获取API密钥

1. 访问 [智谱AI开放平台](https://open.bigmodel.cn/)
2. 注册并登录账户
3. 在API Keys管理页面创建API Key
4. 复制API Key以供使用

## 使用方法

### 图形化界面

运行图形化界面：
```bash
python gui_translator.py
```

在图形界面中：

1. 点击"浏览"按钮选择输入的LocRes文件
2. 选择或输入输出文件路径
3. 设置源语言和目标语言（默认为en到zh）
4. 输入从智谱AI获取的API密钥
5. 可选设置线程数、字典文件和进度文件路径
6. 点击"开始翻译"按钮

### 命令行界面

基本翻译：
```bash
python locres_translator_cli.py input.locres output.locres --target-lang=zh --api-key=YOUR_API_KEY
```

指定线程数：
```bash
python locres_translator_cli.py input.locres output.locres --target-lang=zh --api-key=YOUR_API_KEY --threads=10
```

使用自定义字典和进度文件：
```bash
python locres_translator_cli.py input.locres output.locres --target-lang=zh --api-key=YOUR_API_KEY --dict-file=my_dict.json --progress-file=my_progress.json
```

重试失败项：
```bash
python locres_translator_cli.py input.locres output.locres --target-lang=zh --api-key=YOUR_API_KEY --retry-failed
```

## 功能说明

### 多线程翻译

工具支持多线程并发翻译，默认使用5个线程，可通过 `--threads` 参数调整。

### 进度记录

自动记录翻译进度到 `translation_progress.json` 文件，支持断点续传。

### 字典功能

自动保存翻译结果到 `translation_dictionary.json` 字典文件，下次翻译相同文本时直接复用，无需重新调用API。

### 失败重试

翻译失败的条目会记录在进度文件中，可使用 `--retry-failed` 参数重新翻译失败项。

## 配置文件

### GUI配置文件

图形界面会自动保存配置到 `gui_config.json` 文件，包括：
- 源语言和目标语言
- 线程数
- API密钥
- 字典文件路径
- 进度文件路径

### 进度文件

进度文件记录翻译状态，包含以下信息：
- 总字符串数
- 已完成数
- 失败数
- 失败项详情
- 已完成项
- 开始和结束时间

### 字典文件

字典文件保存已翻译的文本对，按语言对组织，避免重复翻译。

## 注意事项

1. 确保有足够的API调用额度
2. 大文件翻译可能需要较长时间，请耐心等待
3. 建议先备份原始LocRes文件
4. 某些游戏特定术语可能需要人工校对
5. 翻译质量取决于AI模型的能力，复杂或专业术语可能需要后期调整
6. 请妥善保管API密钥，避免泄露

## 常见问题

### 翻译速度慢

可以适当增加线程数来提高翻译速度，但不要设置过高以免被API限流。

### 翻译质量不佳

某些专业术语或品牌名称可能翻译不准确，建议先导出JSON格式进行人工校对。

### API密钥错误

请确保使用的是有效的智谱AI API密钥，并检查是否有足够的调用额度。

### 进度文件损坏

如果进度文件损坏导致无法继续，可以删除进度文件重新开始翻译。