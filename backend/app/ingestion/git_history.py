from git import Repo
import os
from typing import List, Dict, Any

class GitHistoryExtractor:
    def __init__(self, repo_path: str):
        self.repo_path = repo_path
        self.repo = Repo(repo_path)

    def get_file_history(self, file_path: str) -> List[Dict[str, Any]]:
        """Get the commit history for a specific file."""
        commits = self.repo.iter_commits(paths=file_path)
        history = []
        for commit in commits:
            history.append({
                "hash": commit.hexsha,
                "author": commit.author.name,
                "email": commit.author.email,
                "date": commit.committed_datetime.isoformat(),
                "message": commit.message.strip()
            })
        return history

    def get_last_commit(self, file_path: str) -> Dict[str, Any]:
        """Get the latest commit for a specific file."""
        commit = next(self.repo.iter_commits(paths=file_path, max_count=1), None)
        if commit:
            return {
                "hash": commit.hexsha,
                "author": commit.author.name,
                "date": commit.committed_datetime.isoformat(),
                "message": commit.message.strip()
            }
        return {}

    def get_all_commits(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get the latest commits for the entire repository."""
        commits = self.repo.iter_commits(max_count=limit)
        return [
            {
                "hash": c.hexsha,
                "author": c.author.name,
                "date": c.committed_datetime.isoformat(),
                "message": c.message.strip()
            }
            for c in commits
        ]

if __name__ == "__main__":
    # Quick test using the current directory
    extractor = GitHistoryExtractor(os.getcwd())
    print(extractor.get_all_commits(limit=5))
