import json
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer, util

class SkillMatcher:
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize the sentence transformer model.
        all-MiniLM-L6-v2 is fast, lightweight, and great for semantic similarity matching.
        No heavy training or external vector DB is required.
        """
        print(f"Loading {model_name}...")
        self.model = SentenceTransformer(model_name)
    
    def match_skills(self, job_requirements: List[str], candidate_skills: List[str], threshold: float = 0.45) -> Dict[str, Any]:
        """
        Match extracted candidate skills against the job requirements using semantic embeddings.
        
        Args:
            job_requirements: List of skills/technologies required for the job.
            candidate_skills: List of skills extracted from the GitHub profile.
            threshold: Minimum cosine similarity score (0.0 to 1.0) to consider a match.
            
        Returns:
            Dictionary containing match score, matched skills, missing skills, and detailed breakdown.
        """
        if not job_requirements or not candidate_skills:
            return {
                "match_score": 0.0,
                "matched_skills": [],
                "missing_skills": job_requirements.copy(),
                "skill_similarity_breakdown": {}
            }

        # 1. Convert candidate skill set into embeddings
        cand_embeddings = self.model.encode(candidate_skills, convert_to_tensor=True)
        
        # 2. Convert job description (requirements) into embeddings
        job_embeddings = self.model.encode(job_requirements, convert_to_tensor=True)
        
        # 3. Compute cosine similarity between all pairs
        cosine_scores = util.cos_sim(job_embeddings, cand_embeddings)
        
        matched_skills = []
        missing_skills = []
        similarity_breakdown = {}
        
        total_similarity = 0.0
        
        # 4. Logic to detect related skills
        for i, req_skill in enumerate(job_requirements):
            best_cand_idx = -1
            best_score = -1.0
            
            # Find the best matching candidate skill for this job requirement
            for j, cand_skill in enumerate(candidate_skills):
                score = cosine_scores[i][j].item()
                if score > best_score:
                    best_score = score
                    best_cand_idx = j
            
            best_match_name = candidate_skills[best_cand_idx] if best_cand_idx != -1 else None
            
            similarity_breakdown[req_skill] = {
                "best_match": best_match_name,
                "similarity_score": round(best_score * 100, 2)
            }
            
            # For the total similarity, keep it bounded
            # A score > threshold implies the skill is matched
            if best_score >= threshold:
                matched_skills.append(req_skill)
                total_similarity += 1.0  # Full point for matching
            else:
                missing_skills.append(req_skill)
                total_similarity += max(0.0, best_score) # Partial point based on semantic proximity
                
        # Calculate overall match score (0-100)
        # Using a weighted formula based on successful matches + partial credits
        match_score = (total_similarity / len(job_requirements)) * 100
        
        return {
            "match_score": round(match_score, 2),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "skill_similarity_breakdown": similarity_breakdown
        }

# --- Example Usage integrating with github_analyzer ---
if __name__ == "__main__":
    from github_analyzer import GithubProfileAnalyzer
    
    # 1. Job Description Requirements
    # Typically extracted from a JD paragraph. We pass it as a list of required skills.
    job_reqs = [
        "Backend Development",
        "Frontend Javascript Framework",
        "Designing Databases",
        "Web UI",
        "Node.js"
    ]
    
    # 2. Extract candidate's skills from Github
    print("Extracting skills for 'octocat'...")
    analyzer = GithubProfileAnalyzer(token = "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") # Pass token="..." for production
    profile_data = analyzer.analyze_profile("octocat")
    extracted_skills = profile_data.get("skills", [])
    
    print(f"\nExtracted Candidate Skills (from GitHub): {extracted_skills}")
    
    # 3. Match candidate skills against job requirements
    print("\nMatching against Job Description...")
    matcher = SkillMatcher()
    
    # We use a threshold of 0.40 - 0.45, since semantic models might score related items like "React" & "Frontend Javascript Framework" ~0.45 apart
    match_results = matcher.match_skills(job_reqs, extracted_skills, threshold=0.40)
    
    print("\n--- Validation Output ---")
    print(json.dumps(match_results, indent=2))
