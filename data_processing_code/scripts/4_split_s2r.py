import logging
from pathlib import Path
import re  # 添加正则表达式模块用于提取JSON

import nltk
from tqdm import tqdm

import sys
from pathlib import Path

# 获取 BugExploring-main 文件夹的路径
project_root = Path(__file__).resolve().parents[1]
sys.path.append(str(project_root))

import json
from datetime import datetime
from pathlib import Path
from tqdm import tqdm
from bug_improving.types.description import Description
from bug_improving.pipelines.constructor import StepSplitter
from bug_improving.utils.file_util import FileUtil
from bug_improving.utils.llm_util import LLMUtil
from bug_improving.utils.path_util import PathUtil
from bug_improving.types.bug import Bugs
from config import DATA_DIR

def get_sec_result_by_bug_id(bug_id, sec_results):
    for sec_result in sec_results:
        if sec_result["bug_id"] == bug_id:
            return sec_result
    return None

def get_processed_bug_ids(step_result_filepath):
    """获取所有已处理的bug_id集合"""
    processed_bug_ids = set()
    # 查找所有已保存的JSON结果文件
    result_files = Path(step_result_filepath).glob("bug_id_ans_pairs_*.json")
    
    for file in result_files:
        try:
            with open(file, 'r') as f:
                data = json.load(f)
                # 从每个文件中提取bug_id
                for item in data:
                    processed_bug_ids.add(item["bug_id"])
        except Exception as e:
            print(f"Error reading {file}: {e}")
    
    return processed_bug_ids

def extract_json_from_response(response):
    """从API响应中提取有效的JSON内容"""
    if not response:
        return []
    
    # 尝试匹配 ```json 或 ``` 包裹的JSON块
    json_match = re.search(r'```json?\n*(.*?)\n*```', response, re.DOTALL)
    if json_match:
        json_str = json_match.group(1).strip()
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            print(f"JSON解析错误: {json_str}")
    
    # 尝试匹配独立的JSON数组
    json_match = re.search(r'\[.*?\]', response, re.DOTALL)
    if json_match:
        json_str = json_match.group(0).strip()
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            print(f"JSON解析错误: {json_str}")
    
    # 尝试匹配独立的JSON对象
    json_match = re.search(r'\{.*?\}', response, re.DOTALL)
    if json_match:
        json_str = json_match.group(0).strip()
        try:
            return [json.loads(json_str)]  # 转换为数组
        except json.JSONDecodeError:
            print(f"JSON解析错误: {json_str}")
    
    # 如果没有找到有效JSON，返回空数组
    return []

if __name__ == "__main__":
    bugs = FileUtil.load_pickle(PathUtil.get_filtered_bugs_filepath())
    
    step_result_filepath = Path(DATA_DIR, "step")
    step_result_filepath.mkdir(parents=True, exist_ok=True)  # 确保目录存在
    
    with_instances = bugs
    with_step_type = True
    
    bug_id_answer_pairs = []
    processed_bug_ids = get_processed_bug_ids(step_result_filepath)
    print(f"已发现 {len(processed_bug_ids)} 个已处理的bug_id")    
    
    for index, bug in tqdm(enumerate(bugs), ascii=True):
        if bug.id in processed_bug_ids:
            print(f"Bug ID {bug.id} 已处理，跳过...")
            continue        
        
        print(f"处理索引: {index}, Bug ID: {bug.id}")

        answer = None
        try:
            if bug.description.steps_to_reproduce:
                print("开始调用 StepSplitter.split_s2r...")
                answer, _ = StepSplitter.split_s2r(bug, with_instances, with_step_type)
                print("调用 StepSplitter.split_s2r 完成")
                
                # 从响应中提取JSON
                ans_json = extract_json_from_response(answer)
                
                bug_id_answer_pairs.append({"bug_id": bug.id, "ans": ans_json})
                print(f"成功提取 {len(ans_json)} 个步骤")
            else:
                bug_id_answer_pairs.append({"bug_id": bug.id, "ans": []})
        except Exception as e:
            print(f"处理 Bug ID {bug.id} 时出错: {e}")
            print(f"原始响应: {answer}")
            pass
        print("************************************************")

        if index % 20 == 0 or index == len(bugs) - 1:
            current_datetime = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = Path(step_result_filepath, f"bug_id_ans_pairs_{current_datetime}.json")
            FileUtil.dump_json(output_file, bug_id_answer_pairs)
            print(f"已保存 {len(bug_id_answer_pairs)} 条记录到 {output_file}")
            bug_id_answer_pairs = []  # 清空缓冲区