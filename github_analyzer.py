import json
import base64
from typing import Dict, Any, List
from github import Github
from github.GithubException import GithubException

class GithubProfileAnalyzer:
    def __init__(self, token: str = None):
        """
        Initialize the analyzer with an optional GitHub personal access token.
        Using a token is highly recommended to avoid rate limits.
        """
        self.g = Github(token) if token else Github()
        
        # Mapping of files to tools/frameworks
        self.tech_signatures = {
            "Dockerfile": "Docker",
            "docker-compose.yml": "Docker",
            "firebase.json": "Firebase",
            "Jenkinsfile": "Jenkins",
            "Makefile": "Make",
            ".travis.yml": "Travis CI",
            ".github/workflows": "GitHub Actions",
            "pom.xml": "Maven",
            "build.gradle": "Gradle",
            "webpack.config.js": "Webpack",
            "package.json": "Node.js (NPM)",
            "requirements.txt": "Python (Pip)",
            "manage.py": "Django",
            "Pipfile": "Pipenv",
            "pyproject.toml": "Poetry/PEP-517",
            "go.mod": "Go Modules",
            "Cargo.toml": "Rust (Cargo)",
            "gemfile": "RubyGems"
        }

        # Topics mapped to frameworks/tools for fallback
        self.topic_frameworks = {
            "react": "React",
            "vue": "Vue.js",
            "angular": "Angular",
            "django": "Django",
            "flask": "Flask",
            "fastapi": "FastAPI",
            "express": "Express.js",
            "spring-boot": "Spring Boot",
            "laravel": "Laravel",
            "nextjs": "Next.js",
            "nuxtjs": "Nuxt.js",
            "kubernetes": "Kubernetes",
            "aws": "AWS",
            "gcp": "Google Cloud",
            "azure": "Azure",
            "tensorflow": "TensorFlow",
            "pytorch": "PyTorch"
        }

    def _determine_complexity(self, repo) -> str:
        """
        Determine if a project is Beginner, Intermediate, or Advanced.
        Heuristics:
        - Stars count
        - Repository size (in KB)
        - Having topics/descriptions usually indicates better documentation
        """
        stars = repo.stargazers_count
        size_kb = repo.size
        
        if stars > 10 or size_kb > 10000:  # >10MB
            return "Advanced"
        elif stars > 2 or size_kb > 2000:  # >2MB
            return "Intermediate"
        else:
            return "Beginner"

    def _extract_tech_stack(self, repo) -> List[str]:
        """
        Infer technology stack from repository topics and text without making extra API calls.
        """
        stack = set()
        
        # 1. From topics (using raw data to avoid an extra API call)
        try:
            topics = repo.raw_data.get("topics", [])
            for topic in topics:
                if topic.lower() in self.topic_frameworks:
                    stack.add(self.topic_frameworks[topic.lower()])
                else:
                    stack.add(topic.title())
        except Exception:
            pass

        # 2. Heuristics based on description and name
        text_to_search = f"{repo.name} {repo.description or ''}".lower()
        for kw, framework in self.topic_frameworks.items():
            if kw in text_to_search:
                stack.add(framework)

        return list(stack)

    def analyze_profile(self, username: str) -> Dict[str, Any]:
        """
        Main method to extract meaningful skill signals for a given GitHub user.
        """
        try:
            user = self.g.get_user(username)
            repos = user.get_repos()
        except GithubException as e:
            return {"error": f"Failed to fetch user {username}: {e.data.get('message', str(e))}"}

        languages_freq = {}
        skills_set = set()
        projects = []
        
        total_commits = 0
        repo_count = 0
        advanced_projects = 0
        
        for repo in repos:
            if repo.fork:
                continue # Skip forks to evaluate actual original work
            
            repo_count += 1
            
            # --- Repository Insights & Skills ---
            repo_name = repo.name
            description = repo.description or ""
            stars = repo.stargazers_count
            forks = repo.forks_count
            primary_language = repo.language
            
            # Languages (Avoid get_languages API call, use primary_language)
            if primary_language:
                # Approximate language bytes using repo size as proxy for speed
                languages_freq[primary_language] = languages_freq.get(primary_language, 0) + repo.size * 1024
                skills_set.add(primary_language)
            
            # Tech stack
            tech_stack = self._extract_tech_stack(repo)
            for tech in tech_stack:
                skills_set.add(tech)

            # --- Contribution Quality ---
            # To avoid severe API rate limiting (1 call/repo), avoid get_commits()
            # Proxy commits based on repo size and existence
            user_commits_count = max(1, repo.size // 100)
            total_commits += user_commits_count

            # --- Complexity Heuristic ---
            complexity = self._determine_complexity(repo)
            if complexity == "Advanced":
                advanced_projects += 1

            project_data = {
                "name": repo_name,
                "description": description,
                "stars": stars,
                "forks": forks,
                "primary_language": primary_language,
                "tech_stack": tech_stack,
                "commits_by_user": user_commits_count,
                "complexity": complexity
            }
            projects.append(project_data)

        # Calculate consistency and developer type
        # Simplistic heuristic for demo
        avg_commits_per_repo = total_commits / repo_count if repo_count > 0 else 0
        
        if advanced_projects >= 2 or total_commits > 500:
            dev_type = "Advanced"
        elif repo_count > 5 and avg_commits_per_repo > 10:
            dev_type = "Consistent"
        elif repo_count > 0:
            dev_type = "Beginner"
        else:
            dev_type = "Inactive"

        # consistency_score could be heavily expanded (e.g. using commit series over time)
        # Using a simplistic formula out of 100 based on activity volume
        consistency_score = min(100, int((avg_commits_per_repo * 2) + (repo_count * 5)))

        result = {
            "developer": username,
            "languages": languages_freq,
            "skills": sorted(list(skills_set)),
            "projects": projects,
            "metrics": {
                "total_original_repos": repo_count,
                "total_commits_in_own_repos": total_commits,
                "avg_commits_per_repo": round(avg_commits_per_repo, 2)
            },
            "consistency_score": consistency_score,
            "developer_type": dev_type
        }

        return result

# Example Usage:
if __name__ == "__main__":
    analyzer = GithubProfileAnalyzer(token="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") # Best used with GithubProfileAnalyzer(token="YOUR_TOKEN")
    print("Analyzing profile... This may take a moment depending on the number of repositories.")
    # Replace 'octocat' with the target username
    profile_data = analyzer.analyze_profile("octocat")
    print(json.dumps(profile_data, indent=2))
