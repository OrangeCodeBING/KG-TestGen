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
from tqdm import tqdm
from bug_improving.types.bug import Bugs
from bug_improving.utils.file_util import FileUtil
from bug_improving.utils.path_util import PathUtil
from config import DATA_DIR

def get_s2r_result_by_bug_id(bug_id, step_results):
    for step_result in step_results:
        if step_result["bug_id"] == bug_id:
            return step_result
    return None

if __name__ == "__main__":
    filtered_bugs_filepath = PathUtil.get_filtered_bugs_filepath()
    step_dir = Path(DATA_DIR, "step")
    bugs = FileUtil.load_pickle(filtered_bugs_filepath)

    step_results = []
    # 遍历 step 目录下的所有 JSON 文件
    for file in step_dir.glob("bug_id_ans_pairs_*.json"):
        try:
            data = FileUtil.load_json(file)
            step_results.extend(data)
        except Exception as e:
            print(f"Error reading {file}: {e}")

    for bug in tqdm(bugs, ascii=True):
        step_result = get_s2r_result_by_bug_id(bug.id, step_results)
        if step_result:
            bug.description.get_steps_to_reproduce_from_dict(step_result["ans"])
        else:
            bug.description.steps_to_reproduce = []

    FileUtil.dump_pickle(filtered_bugs_filepath, bugs)