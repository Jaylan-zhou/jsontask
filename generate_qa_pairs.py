import os
import json
import re
from pathlib import Path
from dotenv import load_dotenv
import requests
from PyPDF2 import PdfReader
import time
from progress_logger import ProgressLogger

# 加载环境变量
load_dotenv()

# 初始化日志记录器
logger = ProgressLogger()

# DeepSeek API配置
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

def extract_text_from_pdf(pdf_path):
    """从PDF文件中提取文本"""
    try:
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        print(f"提取PDF文本时出错 {pdf_path}: {e}")
        return None

def clean_text(text):
    """清理文本，移除多余空白和特殊字符"""
    if not text:
        return ""
    # 移除多余的空白字符
    text = re.sub(r'\s+', ' ', text)
    # 限制文本长度（避免API token限制，保留足够的上下文用于生成问答对）
    # 考虑到需要生成问答对，保留更多上下文
    if len(text) > 12000:  # 增加文本长度以保留更多上下文
        # 优先保留前面的内容（通常是摘要和主要内容）
        text = text[:12000]
    return text.strip()

def generate_qa_pairs_with_deepseek(text, max_retries=3):
    """使用DeepSeek API生成问答对"""
    if not text or len(text) < 100:
        return []
    
    prompt = f"""请根据以下学术文献内容生成问答对。要求：
1. instruction是基于文章内容提出的具体问题，问题应该针对文献中的关键概念、方法、实验结果或结论
2. output是针对instruction这个问题基于文章内容给出的具体回答，回答应该准确引用文献中的内容
3. instruction和output都必须是具体的内容，不需要参考其他东西，只基于提供的文献内容
4. 生成8-12个高质量的问答对，涵盖文献的主要内容和关键点
5. 输出格式为JSON数组，每个元素包含instruction、input（空字符串）和output字段
6. 确保JSON格式正确，可以直接被解析

文献内容：
{text}

请直接输出JSON数组，不要包含任何其他说明文字或markdown格式标记。"""

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
    }
    
    data = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.7,
        "max_tokens": 6000  # 增加token限制以生成更多问答对
    }
    
    for attempt in range(max_retries):
        try:
            response = requests.post(
                f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0]["message"]["content"].strip()
                
                # 尝试提取JSON部分
                json_match = re.search(r'\[.*\]', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                    qa_pairs = json.loads(json_str)
                    
                    # 确保格式正确
                    formatted_pairs = []
                    for pair in qa_pairs:
                        if isinstance(pair, dict):
                            formatted_pair = {
                                "instruction": pair.get("instruction", ""),
                                "input": "",
                                "output": pair.get("output", "")
                            }
                            if formatted_pair["instruction"] and formatted_pair["output"]:
                                formatted_pairs.append(formatted_pair)
                    
                    return formatted_pairs
                else:
                    print(f"无法从响应中提取JSON: {content[:200]}")
                    return []
            else:
                print(f"API响应格式异常: {result}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"API请求失败 (尝试 {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # 指数退避
            else:
                return []
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
            return []
        except Exception as e:
            print(f"生成问答对时出错: {e}")
            return []
    
    return []

def process_pdf_directory(directory_path, output_file):
    """处理目录中的所有PDF文件"""
    pdf_dir = Path(directory_path)
    pdf_files = sorted(list(pdf_dir.glob("*.pdf")), key=lambda x: x.name)
    
    if not pdf_files:
        print(f"在 {directory_path} 中未找到PDF文件")
        return
    
    print(f"找到 {len(pdf_files)} 个PDF文件")
    print(f"日志将保存到: {logger.log_dir}")
    
    # 尝试加载现有数据
    all_qa_pairs = []
    processed_files = set()
    start_index = 0
    
    if os.path.exists(output_file):
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                existing_data = json.load(f)
                all_qa_pairs = existing_data
                print(f"已加载现有数据: {len(all_qa_pairs)} 个问答对")
                
                # 估算已处理文件数（假设平均每个文件生成8个问答对）
                estimated_processed = len(all_qa_pairs) / 8 if len(all_qa_pairs) > 0 else 0
                start_index = int(estimated_processed)
                print(f"估算已处理 {start_index} 个文件，将从第 {start_index + 1} 个文件开始")
        except Exception as e:
            print(f"加载现有数据失败，将从头开始: {e}")
            all_qa_pairs = []
            start_index = 0
    
    processed = 0
    failed = 0
    
    # 从start_index开始处理文件
    remaining_files = pdf_files[start_index:]
    print(f"剩余待处理文件: {len(remaining_files)} 个")
    
    for idx, pdf_file in enumerate(remaining_files, start=start_index + 1):
        try:
            print(f"\n处理文件 {idx}/{len(pdf_files)}: {pdf_file.name}")
            
            # 提取文本
            text = extract_text_from_pdf(pdf_file)
            if not text:
                print(f"  跳过: 无法提取文本")
                logger.log_file_processing(pdf_file.name, "失败", error="无法提取文本")
                failed += 1
                continue
            
            # 清理文本
            text = clean_text(text)
            if len(text) < 100:
                print(f"  跳过: 文本太短")
                logger.log_file_processing(pdf_file.name, "失败", error="文本太短")
                failed += 1
                continue
            
            print(f"  提取文本长度: {len(text)} 字符")
            
            # 生成问答对
            qa_pairs = generate_qa_pairs_with_deepseek(text)
            
            if qa_pairs:
                all_qa_pairs.extend(qa_pairs)
                processed += 1
                print(f"  生成 {len(qa_pairs)} 个问答对")
                logger.log_file_processing(pdf_file.name, "成功", qa_count=len(qa_pairs))
            else:
                failed += 1
                print(f"  生成问答对失败")
                logger.log_file_processing(pdf_file.name, "失败", error="生成问答对失败")
            
            # 每处理5个文件保存一次（防止数据丢失）
            if (idx - start_index) % 5 == 0:
                save_qa_pairs(all_qa_pairs, output_file)
                print(f"\n已保存中间结果: {len(all_qa_pairs)} 个问答对 (进度: {idx}/{len(pdf_files)})")
                # 记录进度
                logger.log_progress(len(all_qa_pairs), len(pdf_files), processed + start_index, failed)
            
            # 避免API限流，根据处理情况调整延迟
            if qa_pairs:
                time.sleep(0.5)  # 成功时短暂延迟
            else:
                time.sleep(2)  # 失败时稍长延迟
                
        except Exception as e:
            print(f"  处理文件时出错: {e}")
            logger.log_file_processing(pdf_file.name, "失败", error=str(e))
            failed += 1
            continue
    
    # 最终保存
    save_qa_pairs(all_qa_pairs, output_file)
    
    # 记录最终进度
    logger.log_progress(len(all_qa_pairs), len(pdf_files), processed, failed)
    
    print(f"\n处理完成!")
    print(f"成功处理: {processed} 个文件")
    print(f"失败: {failed} 个文件")
    print(f"总共生成: {len(all_qa_pairs)} 个问答对")
    print(f"结果已保存到: {output_file}")
    print(f"\n日志文件:")
    print(f"  - 进度日志: {logger.progress_log}")
    print(f"  - 详细日志: {logger.detailed_log}")
    print(f"  - 状态文件: {logger.status_file}")

def save_qa_pairs(qa_pairs, output_file):
    """保存问答对到JSON文件"""
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(qa_pairs, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"保存文件时出错: {e}")

if __name__ == "__main__":
    # 处理目录1
    directory_1 = Path("1")
    output_file_1 = "目录1_问答对.json"
    
    if not directory_1.exists():
        print(f"目录不存在: {directory_1}")
    else:
        process_pdf_directory(directory_1, output_file_1)

