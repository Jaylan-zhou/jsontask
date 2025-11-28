# JSON问答对生成工具

基于文献PDF文件生成问答对的自动化工具。

## 功能特性

- 从PDF文件提取文本
- 使用DeepSeek API生成问答对
- 自动记录处理进度到logs目录
- 支持断点续传（从上次停止的地方继续）

## 文件说明

- `generate_qa_pairs.py` - 主处理脚本，用于处理PDF文件并生成问答对
- `monitor_with_logs.py` - 实时监控脚本，定期检查进度并记录日志
- `progress_logger.py` - 日志记录器，提供进度记录功能
- `输出样例.json` - 输出格式样例

## 使用方法

### 1. 环境配置

创建 `.env` 文件，配置DeepSeek API密钥：

```
DEEPSEEK_API_KEY=your_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

### 2. 安装依赖

```bash
pip install PyPDF2 requests python-dotenv
```

### 3. 运行处理脚本

```bash
python generate_qa_pairs.py
```

### 4. 监控进度（可选）

在另一个终端运行：

```bash
python monitor_with_logs.py
```

## 输出格式

生成的JSON文件格式：

```json
[
    {
        "instruction": "问题内容",
        "input": "",
        "output": "回答内容"
    }
]
```

## 日志文件

处理过程中的日志保存在 `logs/` 目录：

- `progress.log` - 进度日志
- `detailed.log` - 详细处理记录
- `status.json` - 当前状态（JSON格式）

## 注意事项

- 确保PDF文件放在对应的目录中（如 `1/` 目录）
- 脚本会自动跳过已处理的文件（基于问答对数量估算）
- 每处理5个文件会自动保存一次，防止数据丢失

