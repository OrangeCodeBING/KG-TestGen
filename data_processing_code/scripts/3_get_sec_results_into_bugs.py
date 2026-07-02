import logging
from pathlib import Path
import nltk
from tqdm import tqdm
import sys
from pathlib import Path
from bug_improving.event_extraction.placeholder import Placeholder
from bug_improving.types.bug import Bugs
from bug_improving.types.description import Description
from bug_improving.utils.file_util import FileUtil
from bug_improving.utils.path_util import PathUtil
from config import DATA_DIR

def get_sec_result_by_bug_id(bug_id, sec_results):
    for sec_result in sec_results:
        if sec_result["bug_id"] == bug_id:
            return sec_result
    return None

if __name__ == "__main__":
    # 调整文件夹名称
    foldername = ""  # 根据实际情况修改，或设为空字符串

    # 加载bug数据
    bugs = FileUtil.load_pickle(PathUtil.get_filtered_bugs_filepath())

    # 构建文件路径并调试
    data_dir = Path(DATA_DIR)
    section_dir = data_dir / "section" / foldername

    print(f"Attempting to load files from directory: {section_dir}")

    # 检查目录是否存在
    if not section_dir.exists():
        print(f"Directory does not exist: {section_dir}")
        print("Available directories in section:")
        if (data_dir / "section").exists():
            for item in (data_dir / "section").iterdir():
                if item.is_dir():
                    pass
        sys.exit(1)

    # 初始化 sec_results 列表
    sec_results = []

    # 遍历 section 目录下的所有 JSON 文件
    for file_path in section_dir.glob("*.json"):
        try:
            # 加载当前 JSON 文件的结果
            current_results = FileUtil.load_json(file_path)
            # 将当前结果添加到 sec_results 列表中
            sec_results.extend(current_results)
            print(f"Successfully loaded results from {file_path}")
        except Exception as e:
            print(f"Error loading results from {file_path}: {e}")

    if not sec_results:
        print("No valid JSON files found in the section directory.")
        sys.exit(1)

    for bug in tqdm(bugs, ascii=True):
        sec_result = get_sec_result_by_bug_id(bug.id, sec_results)
        if sec_result:
            print(f"sec_result['ans'] for bug {bug.id}: {sec_result['ans']}")
            try:
                # 保存原始的 steps_to_reproduce
                original_steps = bug.description.steps_to_reproduce
                
                # 更新其他部分的描述
                bug.description.get_sections_from_dict(sec_result["ans"])
                
                # 如果处理后 steps_to_reproduce 为空，恢复原始值
                if not bug.description.steps_to_reproduce and original_steps:
                    bug.description.steps_to_reproduce = original_steps
            except KeyError as e:
                print(f"KeyError for bug {bug.id}: {e}")
        else:
            # 确保新创建的 Description 对象包含 steps_to_reproduce
            bug.description = Description(
                bug, 
                bug.description.text,
                steps_to_reproduce=bug.description.steps_to_reproduce
            )



    # 在保存之前检查部分 bug 的 steps_to_reproduce
    sample_size = min(10, len(bugs))  # 检查前10个bug
    print("\nDebugging steps_to_reproduce before saving:")
    for i, bug in enumerate(bugs[:sample_size]):
        print(f"Bug {bug.id} steps_to_reproduce: {bug.description.steps_to_reproduce}")
    
    # 保存更新后的bugs
    filtered_bugs_filepath = PathUtil.get_filtered_bugs_filepath()
    FileUtil.dump_pickle(filtered_bugs_filepath, bugs)
    print(f"Successfully updated and saved {len(bugs)} bugs")
