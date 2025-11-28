"""
带日志的进度监控脚本
定期检查进度并记录到logs目录
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path
from progress_logger import ProgressLogger

def monitor_with_logging(interval=30):
    """监控进度并记录日志"""
    json_file = "目录1_问答对.json"
    pdf_dir = Path("1")
    
    logger = ProgressLogger()
    
    print("=" * 60)
    print("进度监控（带日志记录）")
    print("=" * 60)
    print(f"日志目录: {logger.log_dir}")
    print(f"检查间隔: {interval} 秒")
    print("按 Ctrl+C 停止监控\n")
    
    pdf_count = len(list(pdf_dir.glob("*.pdf"))) if pdf_dir.exists() else 0
    
    last_count = 0
    last_time = time.time()
    processed_files = 0
    failed_files = 0
    
    try:
        while True:
            current_time = time.time()
            
            if os.path.exists(json_file):
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    current_count = len(data)
                    
                    # 估算已处理文件数（假设平均每个文件生成8个问答对）
                    estimated_processed = current_count / 8 if current_count > 0 else 0
                    processed_files = int(estimated_processed)
                    
                    # 计算速度
                    if last_count > 0:
                        count_diff = current_count - last_count
                        time_diff = current_time - last_time
                        if time_diff > 0:
                            speed = count_diff / time_diff
                            estimated_remaining = (pdf_count * 8 - current_count) / speed if speed > 0 else 0
                        else:
                            speed = 0
                            estimated_remaining = 0
                    else:
                        speed = 0
                        estimated_remaining = 0
                    
                    # 记录进度
                    logger.log_progress(current_count, pdf_count, processed_files, failed_files)
                    
                    # 显示进度
                    progress_pct = (processed_files / pdf_count * 100) if pdf_count > 0 else 0
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    
                    print(f"[{timestamp}] 问答对: {current_count:4d} | "
                          f"进度: {progress_pct:5.1f}% ({processed_files:3d}/{pdf_count}) | "
                          f"速度: {speed:5.2f} 个/秒 | "
                          f"预计剩余: {int(estimated_remaining/60):3d} 分钟")
                    
                    last_count = current_count
                    last_time = current_time
                    
                except json.JSONDecodeError:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] JSON文件格式错误，等待修复...")
                except Exception as e:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] 读取文件时出错: {e}")
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 等待输出文件生成...")
            
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print("\n\n监控已停止")
        print("\n" + logger.get_progress_summary())
        print(f"\n日志文件位置:")
        print(f"  - 进度日志: {logger.progress_log}")
        print(f"  - 详细日志: {logger.detailed_log}")
        print(f"  - 状态文件: {logger.status_file}")

if __name__ == "__main__":
    import sys
    interval = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    monitor_with_logging(interval)

