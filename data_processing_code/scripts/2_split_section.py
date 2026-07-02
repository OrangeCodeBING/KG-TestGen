import logging
from pathlib import Path

import nltk
from tqdm import tqdm

import sys
from pathlib import Path

# 获取 BugExploring-main 文件夹的路径
project_root = Path(__file__).resolve().parents[1]
sys.path.append(str(project_root))

from pathlib import Path
import json
from datetime import datetime
import os
from tqdm import tqdm
import time
import requests
from bug_improving.utils.llm_util import LLMUtil  # 使用修改后的LLMUtil

from bug_improving.pipelines.constructor import SecSplitter
from bug_improving.utils.file_util import FileUtil
from bug_improving.utils.path_util import PathUtil
from config import DATA_DIR

# 修改 SecSplitter.split_section 函数以使用 DeepSeek API
def patched_split_section(bug, with_instances=None):
    """
    使用 DeepSeek API 的分割函数
    """
    max_retries = 5
    retry_delay = 3

    # 构建 DeepSeek API 请求
    headers = {
        "Authorization": f"Bearer {LLMUtil.DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }

    # 构建消息内容
    system_prompt = "You are a helpful assistant that splits bug descriptions into sections."
    user_content = f"Bug ID: {bug.id}\nDescription:\n{bug.description.text}"

    payload = {
        "model": LLMUtil.CHAT_MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ],
        "temperature": 0.2,
        "max_tokens": 1000
    }

    for attempt in range(max_retries):
        try:
            response = requests.post(
                f"{LLMUtil.BASE_URL}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()

            data = response.json()
            answer = data['choices'][0]['message']['content'].strip()
            return answer, None

        except requests.exceptions.RequestException as e:
            error_msg = f"Request error (attempt {attempt + 1}): {str(e)}"
            print(error_msg)
            time.sleep(retry_delay)
            retry_delay *= 2

        except Exception as e:
            error_msg = f"Unexpected error (attempt {attempt + 1}): {str(e)}"
            print(error_msg)
            time.sleep(retry_delay)
            retry_delay *= 2

    return None, f"All {max_retries} attempts failed"

# 临时应用补丁
SecSplitter.split_section = patched_split_section

def get_processed_bug_ids(result_filepath):
    """
    从已保存的 JSON 文件中提取已处理的 bug_id
    """
    processed_bug_ids = set()
    for file in result_filepath.glob("bug_id_ans_pairs_*.json"):
        try:
            with open(file, 'r') as f:
                data = json.load(f)
                for item in data:
                    processed_bug_ids.add(item["bug_id"])
        except Exception as e:
            print(f"Error reading {file}: {e}")
    return processed_bug_ids

if __name__ == "__main__":
    # 确保结果目录存在
    result_filepath = Path(DATA_DIR, "section")
    result_filepath.mkdir(parents=True, exist_ok=True)

    # 获取已处理的 bug_id
    processed_bug_ids = get_processed_bug_ids(result_filepath)

    # 加载 bug 数据
    bugs = FileUtil.load_pickle(PathUtil.get_filtered_bugs_filepath())
    with_instances = bugs

    bug_id_answer_pairs = []

    # 处理每个 bug
    for index, bug in tqdm(enumerate(bugs), ascii=True, total=len(bugs)):
        if bug.id in processed_bug_ids:
            print(f"Skipping already processed bug #{index}: {bug.id}")
            continue

        print(f"\nProcessing bug #{index}: {bug.id}")
        answer = None
        error = None

        try:
            # 使用修改后的函数
            answer, error = SecSplitter.split_section(bug, with_instances)

            # 解析结果
            if answer:
                try:
                    ans_json = json.loads(answer)
                except json.JSONDecodeError:
                    try:
                        # 尝试修复常见的JSON格式问题
                        answer = answer.replace('"', "'").replace("\\", "")
                        ans_json = {"raw_response": answer}
                    except:
                        ans_json = {"raw_response": "Invalid JSON format"}

                bug_id_answer_pairs.append({
                    "bug_id": bug.id,
                    "ans": ans_json,
                    "error": error if error else None
                })
                print(f"Successfully processed bug {bug.id}")
            else:
                print(f"No answer for bug {bug.id}")
                if error:
                    print(f"Error: {error}")

        except Exception as e:
            print(f"Error processing bug {bug.id}: {e}")
            if answer:
                print(f"Raw answer: {answer[:300]}...")

        # 定期保存结果
        if index > 0 and (index % 5 == 0 or index == len(bugs) - 1):
            current_datetime = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = Path(result_filepath, f"bug_id_ans_pairs_{current_datetime}.json")
            try:
                FileUtil.dump_json(filename, bug_id_answer_pairs)
                print(f"Saved results to {filename}")
                bug_id_answer_pairs = []
            except Exception as e:
                print(f"Error saving results: {e}")
                try:
                    temp_filename = Path(result_filepath, f"temp_results_{current_datetime}.json")
                    with open(temp_filename, 'w') as f:
                        json.dump(bug_id_answer_pairs, f)
                    print(f"Saved to temp file: {temp_filename}")
                except:
                    print("Failed to save even to temp file")

    print("Processing completed!")