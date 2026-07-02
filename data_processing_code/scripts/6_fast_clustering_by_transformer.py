"""
This is a simple application for sentence embeddings: clustering
Sentences are mapped to sentence embeddings and then agglomerative clustering with a threshold is applied.
"""
import logging
from pathlib import Path

import nltk
from tqdm import tqdm

import sys
from pathlib import Path

# 获取 BugExploring-main 文件夹的路径
project_root = Path(__file__).resolve().parents[1]
sys.path.append(str(project_root))

from sentence_transformers import SentenceTransformer

from bug_improving.utils.file_util import FileUtil
from bug_improving.utils.path_util import PathUtil

if __name__ == "__main__":
    # https://www.sbert.net/examples/applications/clustering/README.html#agglomerative-clustering
    # https://scikit-learn.org/stable/modules/clustering.html#hierarchical-clustering

    # embedder = SentenceTransformer('all-MiniLM-L6-v2')
    embedder = SentenceTransformer('paraphrase-MiniLM-L6-v2')  # maybe this model is better
    bugs_filepath = PathUtil.get_filtered_bugs_filepath()
    bugs = FileUtil.load_pickle(bugs_filepath)

    bugs.merge_steps_by_fast_clustering(embedder)
    FileUtil.dump_pickle(bugs_filepath, bugs)

