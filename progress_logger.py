"""
进度日志记录器
用于记录处理进度到logs目录
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path

class ProgressLogger:
    def __init__(self, log_dir="logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # 日志文件路径
        self.progress_log = self.log_dir / "progress.log"
        self.detailed_log = self.log_dir / "detailed.log"
        self.status_file = self.log_dir / "status.json"
        
    def log_progress(self, current_count, total_files, processed_files, failed_files):
        """记录进度信息"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 计算进度
        progress_pct = (processed_files / total_files * 100) if total_files > 0 else 0
        
        # 写入进度日志
        log_entry = f"[{timestamp}] 问答对: {current_count} | " \
                   f"已处理: {processed_files}/{total_files} ({progress_pct:.1f}%) | " \
                   f"失败: {failed_files} | " \
                   f"平均: {current_count/processed_files:.1f} 个/文件\n" if processed_files > 0 else \
                   f"[{timestamp}] 问答对: {current_count} | " \
                   f"已处理: {processed_files}/{total_files} ({progress_pct:.1f}%) | " \
                   f"失败: {failed_files}\n"
        
        with open(self.progress_log, 'a', encoding='utf-8') as f:
            f.write(log_entry)
        
        # 更新状态文件
        status = {
            "timestamp": timestamp,
            "current_qa_count": current_count,
            "total_files": total_files,
            "processed_files": processed_files,
            "failed_files": failed_files,
            "progress_percentage": progress_pct,
            "average_qa_per_file": current_count / processed_files if processed_files > 0 else 0
        }
        
        with open(self.status_file, 'w', encoding='utf-8') as f:
            json.dump(status, f, ensure_ascii=False, indent=2)
    
    def log_file_processing(self, filename, status, qa_count=0, error=None):
        """记录单个文件的处理状态"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        log_entry = f"[{timestamp}] {status}: {filename}"
        if qa_count > 0:
            log_entry += f" | 生成 {qa_count} 个问答对"
        if error:
            log_entry += f" | 错误: {error}"
        log_entry += "\n"
        
        with open(self.detailed_log, 'a', encoding='utf-8') as f:
            f.write(log_entry)
    
    def get_latest_status(self):
        """获取最新状态"""
        if self.status_file.exists():
            try:
                with open(self.status_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return None
        return None
    
    def get_progress_summary(self):
        """获取进度摘要"""
        status = self.get_latest_status()
        if not status:
            return "无进度信息"
        
        return f"""
进度摘要:
  时间: {status['timestamp']}
  问答对总数: {status['current_qa_count']}
  文件处理: {status['processed_files']}/{status['total_files']} ({status['progress_percentage']:.1f}%)
  失败文件: {status['failed_files']}
  平均问答对/文件: {status['average_qa_per_file']:.1f}
"""

if __name__ == "__main__":
    # 测试
    logger = ProgressLogger()
    logger.log_progress(100, 183, 20, 2)
    logger.log_file_processing("test.pdf", "成功", 5)
    print(logger.get_progress_summary())

